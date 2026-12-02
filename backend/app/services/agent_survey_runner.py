"""Ejecutor de encuesta por agente (BK-20): evalúa la idea y cada precio desde las propiedades reales del agente."""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import yaml

from ..llm.gateway import (
    UnifiedLLMGateway,
    compute_prompt_hash,
    infer_provider_and_family,
    sanitize_messages_pii,
)
from ..utils.logger import get_logger
from .demographic_sampler import DemographicAllocation

logger = get_logger("prospectica.agent_survey_runner")

_DIVERSE_OPENINGS: List[str] = [
    "Si miro cómo resuelvo esto hoy en",
    "Por mi experiencia trabajando en",
    "Pensando en mi presupuesto mensual en",
    "Cuando necesito este servicio acá en",
    "Con el ritmo de gastos que tenemos en",
    "Antes de pagar por algo nuevo en",
    "Sinceramente, lo primero que reviso desde",
    "Para mí lo decisivo viviendo en",
    "Comparando opciones del día a día en",
    "Si tuviera que decidir esta semana en",
    "Haciendo cuentas rápidas desde",
    "Conociendo cómo funciona la calle en",
    "Lo que más me preocupa acá en",
    "Según lo que he visto con vecinos de",
    "A este nivel de ingreso en",
    "Revisando si de verdad me ahorra tiempo en",
    "Evaluando el riesgo y el respaldo en",
    "De entrada te digo que en",
    "Para recomendarlo a un familiar en",
    "Mirando con calma los detalles desde",
    "Como consumidor exigente de",
    "Al ponerlo en balanza frente a lo actual en",
    "Si garantizan cumplimiento y soporte en",
    "Frente a otras alternativas disponibles en",
]


@dataclass
class RespondentTask:
    """Unidad de evaluación individual para un agente sintético."""

    allocation: DemographicAllocation
    study_context: Dict[str, Any]
    price_ladder: List[float]
    seed: int
    slot_index: int
    model_name: str
    model_family: str
    persona: Optional[Dict[str, Any]] = None


_DOMAIN_MODELS_CACHE: Optional[Dict[str, Any]] = None


def _load_domain_models() -> Dict[str, Any]:
    """Carga domain_models.yaml con supuestos parametrizados explícitos (F-05)."""
    global _DOMAIN_MODELS_CACHE
    if _DOMAIN_MODELS_CACHE is not None:
        return _DOMAIN_MODELS_CACHE
    yaml_path = Path(__file__).resolve().parents[2] / "country_packs" / "co" / "domain_models.yaml"
    if yaml_path.exists():
        loaded = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict) and isinstance(loaded.get("domain_models"), dict):
            _DOMAIN_MODELS_CACHE = loaded["domain_models"]
            return _DOMAIN_MODELS_CACHE
    _DOMAIN_MODELS_CACHE = {}
    return _DOMAIN_MODELS_CACHE


def clear_domain_models_cache() -> None:
    global _DOMAIN_MODELS_CACHE
    _DOMAIN_MODELS_CACHE = None


def _extract_domain_profile(study_context: Dict[str, Any]) -> Dict[str, Any]:
    """Resuelve modelo de dominio desde domain_models.yaml por clave exacta, sin ramificar por palabras clave de la idea (Regla 15)."""
    sctx = study_context or {}
    models = _load_domain_models()

    candidate_keys: List[str] = []
    for field in ("domain_model_id", "sector", "category"):
        raw_val = str(sctx.get(field) or "").strip().lower()
        if raw_val:
            candidate_keys.append(raw_val)

    selected_id = "general_service"
    for ckey in candidate_keys:
        if ckey in models:
            selected_id = ckey
            break
        for mid, spec in models.items():
            sector_aliases = [str(k).strip().lower() for k in (spec.get("sector_keys") or [])]
            if ckey in sector_aliases:
                selected_id = mid
                break
        if selected_id != "general_service":
            break

    spec = dict(models.get(selected_id) or models.get("general_service") or {})
    domain_objections = list(spec.get("domain_objections") or [
        "relacion_precio_beneficio",
        "duda_cumplimiento_promesa",
        "falta_referencias_locales",
        "preferencia_alternativa_manual",
    ])

    explicit_risks = sctx.get("domain_risks") or []
    if isinstance(explicit_risks, list) and explicit_risks:
        for r in explicit_risks[:2]:
            slug = re.sub(r"[^a-z0-9]+", "_", str(r).lower()).strip("_")[:48]
            if slug and slug not in domain_objections:
                domain_objections.insert(0, slug)

    project_name = str(sctx.get("project_name") or sctx.get("topic_short") or "la solución evaluada").strip()
    trust_signals = sctx.get("trust_signals") or []
    no_dom = bool(spec.get("no_domain_model", selected_id == "general_service"))
    return {
        "domain": selected_id,
        "domain_label": str(spec.get("label") or ("sin modelo de dominio" if no_dom else selected_id)),
        "no_domain_model": no_dom,
        "is_fallback_general_service": no_dom,
        "confidence_ceiling": "Grado D" if no_dom else "Según calibración empírica y datos reales",
        "assumption": bool(spec.get("assumption", True)),
        "justification": str(spec.get("justification") or ""),
        "source": str(spec.get("source") or ""),
        "project_name": project_name,
        "unit_value_ratio": float(spec.get("unit_value_ratio", 0.013)),
        "base_utility": float(spec.get("base_utility", 0.52)),
        "trust_sensitivity": float(spec.get("trust_sensitivity", 0.52)),
        "category_ceiling_cop": float(spec.get("category_ceiling_cop", 42_000.0)),
        "pain_base": float(spec.get("pain_base", 5.5)),
        "weights": dict(spec.get("weights") or {}),
        "domain_objections": domain_objections,
        "trust_signals_count": len(trust_signals) if isinstance(trust_signals, list) else 0,
    }


def _slug_hash_unit(text: str, seed: int) -> float:
    h = int(hashlib.sha256(f"{seed}:{text}".encode("utf-8")).hexdigest()[:8], 16)
    return (h % 10000) / 10000.0


class AgentSurveyRunner:
    """Ejecuta evaluación individual por agente sensible a StudyContext, demografía y precios."""

    def __init__(
        self,
        llm_gateway: Optional[UnifiedLLMGateway] = None,
        use_live_llm: bool = False,
        pinned_provider: Optional[str] = None,
        pinned_model: Optional[str] = None,
        require_pinned_model: bool = False,
    ):
        if require_pinned_model and (not pinned_model or str(pinned_model).strip().lower() == "auto"):
            raise ValueError(
                "Para corridas LLM reproducibles debes fijar pinned_model explícito (no 'auto')."
            )
        self._llm_gateway = llm_gateway
        self.use_live_llm = bool(use_live_llm)
        self.pinned_provider = str(pinned_provider).strip() if pinned_provider else None
        self.pinned_model = str(pinned_model).strip() if pinned_model else None
        self.require_pinned_model = bool(require_pinned_model)
        self.last_domain_label: str = "sin modelo de dominio"
        self.last_no_domain_model: bool = True

    @staticmethod
    def _select_model_for_slot(slot_index: int) -> tuple[str, str, str]:
        specs = UnifiedLLMGateway.available_model_specs()
        if specs:
            spec = specs[slot_index % len(specs)]
            return spec["provider"], spec["family"], spec["model"]
        families = [
            ("nvidia_nim", "nvidia_nemotron", "nvidia/nemotron-3.5-lightning-30b-a3b"),
            ("nvidia_nim", "minimax", "minimaxai/minimax-m3.1-flash"),
        ]
        return families[slot_index % len(families)]

    @staticmethod
    def build_agent_prompt(task: RespondentTask) -> List[Dict[str, Any]]:
        """Construye prompt por agente basado en Anexo G.1 y redacta PII."""
        a = task.allocation
        sctx = task.study_context or {}
        traits = getattr(a, "psychographic_traits", {}) or {}
        ladder_txt = ", ".join(str(p) for p in task.price_ladder)
        system_msg = (
            "Eres un ciudadano colombiano sintético en un estudio de mercado. "
            "Responde con total realismo desde tu ingreso, ciudad, edad y postura, sin complacencia. "
            "Devuelve SOLO JSON válido con pain_score, trust_score, nps_score, awareness, consideration, "
            "purchase_intent_0_10, vw_too_cheap, vw_cheap, vw_expensive, vw_too_expensive, "
            "gg_grid, main_objection y verbatim_response."
        )
        user_msg = (
            f"Perfil: ciudad={a.city_name} ({a.stratum_code}), edad={a.age}, ingreso_cop={getattr(a, 'income_cop', 1750000)}, "
            f"rol={a.dynamic_study_role}, postura={a.attitude_segment}, confianza_institucional={traits.get('institutional_trust', 0.45)}, "
            f"sensibilidad_precio={traits.get('price_sensitivity', 0.55)}.\n"
            f"Idea evaluada: {sctx.get('project_name') or sctx.get('topic_short')}.\n"
            f"Oferta: {sctx.get('offer_summary') or sctx.get('topic_short')}.\n"
            f"Problema: {sctx.get('problem_statement') or 'N/D'}.\n"
            f"Mecanismo de cobro: {sctx.get('payment_mechanism') or 'N/D'}.\n"
            f"Riesgos declarados: {json.dumps(sctx.get('domain_risks') or [], ensure_ascii=False)}.\n"
            f"Escalera de precios a evaluar independientemente: [{ladder_txt}]."
        )
        clean_msgs, _ = sanitize_messages_pii(
            [{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}]
        )
        return clean_msgs

    def evaluate_task(self, task: RespondentTask) -> Dict[str, Any]:
        """Evalúa una unidad agente-idea-precio con trazabilidad y esquema estricto."""
        if self.pinned_model:
            task.model_name = self.pinned_model
            if self.pinned_provider:
                _, task.model_family = infer_provider_and_family(self.pinned_model, self.pinned_provider)
        requested_model = self.pinned_model or task.model_name or "unknown"
        resolved_model = "none"
        messages = self.build_agent_prompt(task)
        prompt_hash: Optional[str] = None
        llm_payload: Optional[Dict[str, Any]] = None
        llm_ok = False

        if self.use_live_llm:
            try:
                gw = self._llm_gateway or UnifiedLLMGateway.for_multi_family(slot_index=task.slot_index, timeout=60.0)
                candidate = gw.chat_json(
                    messages=messages,
                    temperature=0.45,
                    max_tokens=1800,
                    seed=task.seed,
                )
                if isinstance(candidate, dict) and {"pain_score", "trust_score", "nps_score"}.issubset(set(candidate.keys())):
                    llm_payload = candidate
                    llm_ok = True
                    meta = getattr(gw, "last_audit_metadata", None) or {}
                    prompt_hash = str(meta.get("prompt_hash") or compute_prompt_hash(messages, requested_model, seed=task.seed))
                    resolved_model = str(meta.get("resolved_model") or meta.get("model") or requested_model or "unknown")
                    task.model_name = resolved_model
                    task.model_family = str(meta.get("model_family") or task.model_family or "unknown")
            except Exception as exc:  # noqa: BLE001
                logger.warning(f"Fallback controlado en agente {task.slot_index} ({requested_model}): {exc}")

        mode_used = "llm_agent" if llm_ok else "rules_domain"
        if not llm_ok:
            prompt_hash = None
            task.model_name = "none"
            task.model_family = "none"
            resolved_model = "none"

        dom_prof = _extract_domain_profile(task.study_context)
        self.last_domain_label = dom_prof["domain_label"]
        self.last_no_domain_model = bool(dom_prof["no_domain_model"])
        out = self._synthesize_validated_evaluation(task, prompt_hash, mode_used, llm_payload=llm_payload)
        out["requested_model"] = requested_model
        out["resolved_model"] = resolved_model
        return out

    @staticmethod
    def _synthesize_validated_evaluation(
        task: RespondentTask,
        prompt_hash: Optional[str],
        mode_used: str,
        llm_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        a = task.allocation
        rng = random.Random(task.seed)
        traits = getattr(a, "psychographic_traits", {}) or {}
        domain_prof = _extract_domain_profile(task.study_context)
        domain_shift = _slug_hash_unit(domain_prof["project_name"], seed=77)
        prices = sorted(float(p) for p in (task.price_ladder or [15000, 30000, 50000, 80000]) if float(p) > 0)
        is_pct_mode = bool(prices and max(prices) <= 100.0)

        tier = int(a.wealth_tier_norm)
        att = a.attitude_segment
        inst_trust = float(traits.get("institutional_trust", 0.45))
        price_sens = float(traits.get("price_sensitivity", 0.55))
        openness = float(traits.get("openness", 0.50))
        risk_av = float(traits.get("risk_aversion", 0.50))
        scam_exp = float(traits.get("prior_scam_exposure", 0.45))
        digital_mat = float(traits.get("digital_maturity", 0.55))
        income_cop = float(getattr(a, "income_cop", tier * 950_000))

        # Afinidad paramétrica desde domain_models.yaml (sin ramificar en código por palabras clave de la idea)
        w = domain_prof.get("weights") or {}
        tier_norm = (tier - 1) / 4.0
        affinity = (
            domain_prof["base_utility"]
            + float(w.get("inst_trust", 0.18)) * inst_trust
            + float(w.get("digital_mat", 0.0)) * digital_mat
            + float(w.get("scam_exp", 0.0)) * scam_exp
            + float(w.get("risk_av", -0.22)) * risk_av
            + float(w.get("openness", 0.20)) * openness
            + float(w.get("price_sens", 0.0)) * price_sens
            + float(w.get("tier_norm", 0.0)) * tier_norm
        )
        pain_signal = float(domain_prof.get("pain_base", 5.5)) + (1.2 * scam_exp if float(w.get("scam_exp", 0.0)) < 0 else 0.8 * tier_norm)

        att_offset = {"promotor": 0.20, "neutral": 0.04, "outlier": -0.05, "esceptico": -0.18, "critico_hate": -0.32}[att]
        affinity = max(0.05, min(0.95, affinity + att_offset + rng.gauss(0.0, 0.08)))

        # Aplicar imperfecciones humanas cuantitativas de PersonaEngineV2 (Maestro §8.4 / BK-22)
        p_imp = (task.persona or {}).get("layer_7_human_imperfections") or {}
        acquiescence = float(p_imp.get("acquiescence", 0.0) or 0.0)
        social_desirability = float(p_imp.get("social_desirability", 0.0) or 0.0)
        inconsistency_prob = float(p_imp.get("inconsistency_prob", 0.0) or 0.0)
        if acquiescence > 0 or social_desirability > 0:
            affinity = max(0.05, min(0.95, affinity + 0.18 * acquiescence + 0.12 * social_desirability))
        if inconsistency_prob > 0 and rng.random() < inconsistency_prob:
            # Ruido humano ocasional acotado en intensidad de dolor/confianza sin romper monotonía
            pain_signal += rng.choice([-1.0, 1.0])

        # Disposición intrínseca a pagar anclada al ingreso del agente y al valor de la categoría (NO a median(price_ladder))
        if is_pct_mode:
            wtp_anchor = max(1.2, min(8.5, (2.2 + 3.2 * affinity - 1.8 * price_sens) * rng.uniform(0.84, 1.18)))
            vw_tc = round(max(0.3, wtp_anchor * 0.42), 2)
            vw_c = round(max(vw_tc + 0.3, wtp_anchor * 0.72), 2)
            vw_e = round(max(vw_c + 0.4, wtp_anchor * 1.12), 2)
            vw_te = round(max(vw_e + 0.5, wtp_anchor * 1.58), 2)
        else:
            # Para servicios de consumo en Colombia, un agente está dispuesto a pagar una fracción acotada de su ingreso
            category_ceiling = float(domain_prof.get("category_ceiling_cop", 42_000.0))
            income_wtp = income_cop * domain_prof["unit_value_ratio"] * (0.65 + 0.85 * affinity) * (1.25 - 0.55 * price_sens)
            wtp_anchor = max(4_500.0, min(category_ceiling * (1.0 + 0.35 * tier), income_wtp * rng.uniform(0.82, 1.22)))
            vw_tc = round(max(1_500.0, wtp_anchor * 0.40), -2)
            vw_c = round(max(vw_tc + 1_000.0, wtp_anchor * 0.70), -2)
            vw_e = round(max(vw_c + 1_500.0, wtp_anchor * 1.08), -2)
            vw_te = round(max(vw_e + 2_000.0, wtp_anchor * 1.52), -2)

        # Curva Gabor-Granger evaluada contra el wtp_anchor intrínseco del agente (T-02)
        gg_grid: Dict[str, float] = {}
        prev_p = 1.0
        for p in prices:
            price_ratio = p / max(1.0, vw_e)
            # Caída logística pronunciada cuando p supera vw_e y casi cero por encima de 2.5*vw_e
            logit_accept = 2.1 * affinity - 2.35 * (price_ratio - 0.85) - 0.85 * price_sens
            prob = 1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, logit_accept))))
            prob = round(min(prev_p, max(0.01, min(0.95, prob))), 3)
            key = str(int(p)) if float(p).is_integer() else str(p)
            gg_grid[key] = prob
            prev_p = prob

        pain_score = max(1, min(10, int(round(pain_signal + rng.gauss(0.0, 0.9)))))
        trust_score = max(1, min(10, int(round(1.0 + 9.0 * (0.55 * inst_trust + 0.45 * affinity - 0.25 * scam_exp * domain_prof["trust_sensitivity"]) + rng.gauss(0.0, 0.8)))))
        nps_raw = 0.8 + 8.6 * affinity + 0.25 * (trust_score - 5) + rng.gauss(0.0, 1.0)
        nps_score = max(0, min(10, int(round(nps_raw))))
        csat_score = max(1, min(5, int(round(1.4 + 3.2 * affinity + rng.gauss(0.0, 0.5)))))
        ces_score = max(1, min(7, int(round(2.0 + 4.0 * digital_mat + 1.0 * affinity + rng.gauss(0.0, 0.6)))))

        # Etapas embudo individuales sin tautología
        awareness = 1
        consideration = 1 if (affinity >= 0.34 and pain_score >= 4) else 0
        mid_prob = list(gg_grid.values())[len(gg_grid) // 2] if gg_grid else affinity
        purchase_intent_0_10 = max(0, min(10, int(round(10.0 * (0.55 * affinity + 0.45 * mid_prob)))))
        nms_cheap = max(1, min(5, int(round(1.0 + 4.0 * (0.5 * affinity + 0.5 * (list(gg_grid.values())[0] if gg_grid else 0.4))))))
        nms_exp = max(1, min(5, int(round(1.0 + 3.5 * (list(gg_grid.values())[-1] if gg_grid else 0.1)))))

        objs = domain_prof["domain_objections"]
        if affinity >= 0.72 and trust_score >= 7:
            main_objection = "ninguna_mayor"
        else:
            main_objection = objs[(task.slot_index + int(price_sens * 10)) % len(objs)]

        # Aplicar sobreescritura válida si vino de LLM real (BK-20 live / F-02)
        if isinstance(llm_payload, dict) and llm_payload:
            try:
                if "pain_score" in llm_payload:
                    pain_score = max(1, min(10, int(llm_payload["pain_score"])))
                if "trust_score" in llm_payload:
                    trust_score = max(1, min(10, int(llm_payload["trust_score"])))
                if "nps_score" in llm_payload:
                    nps_score = max(0, min(10, int(llm_payload["nps_score"])))
                if "awareness" in llm_payload:
                    awareness = 1 if int(llm_payload["awareness"]) else 0
                if "consideration" in llm_payload:
                    consideration = 1 if int(llm_payload["consideration"]) else 0
                if "purchase_intent_0_10" in llm_payload:
                    purchase_intent_0_10 = max(0, min(10, int(llm_payload["purchase_intent_0_10"])))
                if all(k in llm_payload for k in ("vw_too_cheap", "vw_cheap", "vw_expensive", "vw_too_expensive")):
                    c_tc = float(llm_payload["vw_too_cheap"])
                    c_c = float(llm_payload["vw_cheap"])
                    c_e = float(llm_payload["vw_expensive"])
                    c_te = float(llm_payload["vw_too_expensive"])
                    if 0 < c_tc <= c_c <= c_e <= c_te:
                        vw_tc, vw_c, vw_e, vw_te = c_tc, c_c, c_e, c_te
                if isinstance(llm_payload.get("gg_grid"), dict) and llm_payload["gg_grid"]:
                    prev_llm_p = 1.0
                    parsed_gg: Dict[str, float] = {}
                    for p in prices:
                        key = str(int(p)) if float(p).is_integer() else str(p)
                        if key in llm_payload["gg_grid"]:
                            v = max(0.01, min(prev_llm_p, min(0.99, float(llm_payload["gg_grid"][key]))))
                            parsed_gg[key] = round(v, 3)
                            prev_llm_p = v
                    if len(parsed_gg) == len(prices):
                        gg_grid = parsed_gg
                if llm_payload.get("main_objection"):
                    main_objection = str(llm_payload["main_objection"])[:120]
            except (TypeError, ValueError):
                pass

        opening = _DIVERSE_OPENINGS[(task.slot_index * 7 + task.seed) % len(_DIVERSE_OPENINGS)]
        obj_phrase = main_objection.replace("_", " ")
        ref_p_txt = f"COP {int(vw_e):,}" if not is_pct_mode else f"{vw_e}%"
        default_verbatim = (
            f"{opening} {a.city_name} ({a.stratum_code}), para {domain_prof['project_name']} "
            f"mi mayor reparo es {obj_phrase}; considero razonable hasta {ref_p_txt}."
        )
        verbatim = str((llm_payload or {}).get("verbatim_response") or default_verbatim)[:280]

        return {
            "respondent_id": f"resp_{task.slot_index + 1:04d}",
            "actor_agent_id": task.slot_index,
            "channel_origin": "structured_survey",
            "status": "completed",
            "city_divipola": a.divipola_code,
            "city_name": a.city_name,
            "region_macro": a.region_macro,
            "stratum_code": a.stratum_code,
            "wealth_tier_norm": tier,
            "age": int(a.age),
            "gender": str(a.gender),
            "dynamic_study_role": str(a.dynamic_study_role),
            "attitude_segment": att,
            "pain_score": pain_score,
            "trust_score": trust_score,
            "nps_score": nps_score,
            "csat_score": csat_score,
            "ces_score": ces_score,
            "vw_too_cheap": vw_tc,
            "vw_cheap": vw_c,
            "vw_expensive": vw_e,
            "vw_too_expensive": vw_te,
            "nms_intent_cheap": nms_cheap,
            "nms_intent_expensive": nms_exp,
            "gg_grid": gg_grid,
            "preferred_channel": a.preferred_channels[0] if a.preferred_channels else "whatsapp_1on1",
            "main_objection": main_objection,
            "verbatim_response": verbatim,
            "respondent_weight": 1.0,
            "generation_mode": mode_used,
            "awareness": awareness,
            "consideration": consideration,
            "purchase_intent_0_10": purchase_intent_0_10,
            "model_name": task.model_name,
            "model_family": task.model_family,
            "prompt_hash": prompt_hash,
            "seed_used": task.seed,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def run_all(
        self,
        allocations: Sequence[DemographicAllocation],
        study_context: Dict[str, Any],
        price_ladder: List[float],
        seed: int = 101,
        personas: Optional[Sequence[Dict[str, Any]]] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        cancel_checker: Optional[Callable[[], bool]] = None,
    ) -> List[Dict[str, Any]]:
        """Ejecuta la encuesta agente a agente rotando entre familias de modelos disponibles."""
        results: List[Dict[str, Any]] = []
        total = len(allocations)
        for idx, alloc in enumerate(allocations):
            if cancel_checker and cancel_checker():
                break
            _, family, model_name = self._select_model_for_slot(idx)
            persona_item = personas[idx] if personas and idx < len(personas) else None
            task = RespondentTask(
                allocation=alloc,
                study_context=study_context,
                price_ladder=list(price_ladder),
                seed=int(seed) + idx * 31,
                slot_index=alloc.slot_index,
                model_name=model_name,
                model_family=family,
                persona=persona_item,
            )
            evaluated = self.evaluate_task(task)
            results.append(evaluated)
            if progress_callback:
                progress_callback(
                    idx + 1,
                    total,
                    f"Agente {idx + 1}/{total} ({evaluated.get('generation_mode', 'rules_domain')} · {alloc.city_name})",
                )
        return results
