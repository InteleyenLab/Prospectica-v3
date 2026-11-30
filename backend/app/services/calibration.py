"""Calibración Empírica Colombia (anchors.yaml, AnchorProbe sobre población, Gate cerrado y Recalibración Bayesiana)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml


def _load_anchors_yaml() -> List[Dict[str, Any]]:
    yaml_path = Path(__file__).resolve().parents[2] / "country_packs" / "co" / "anchors.yaml"
    if not yaml_path.exists():
        return []
    try:
        loaded = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or []
        if isinstance(loaded, list):
            return loaded
    except Exception:
        pass
    return []


# Cargado desde country_packs/co/anchors.yaml (todas con verified: false por defecto — BK-24)
COLOMBIA_ANCHORS: List[Dict[str, Any]] = _load_anchors_yaml()


class AnchorProbe:
    """Interroga los atributos reales de una población sintética para medir cada ancla (sin fórmulas sobre NPS)."""

    @staticmethod
    def measure(anchor: Dict[str, Any], population: List[Dict[str, Any]]) -> float:
        if not population:
            return 0.0

        metric = str(anchor.get("metric") or "").lower()
        geo = str(anchor.get("geo") or "Nacional").strip().lower()

        # Filtrar por geografía específica si el ancla es de una ciudad y hay individuos de esa ciudad
        cohort = population
        if geo not in ("nacional", "colombia", ""):
            city_subset = [
                p for p in population
                if geo in str((p.get("layer_1_demographics") or {}).get("city_name") or p.get("city_name") or "").lower()
            ]
            if len(city_subset) >= 5:
                cohort = city_subset

        n = len(cohort)
        hits = 0.0
        for p in cohort:
            l1 = p.get("layer_1_demographics") or {}
            l2 = p.get("layer_2_socioeconomic") or {}
            l3 = p.get("layer_3_psychographics") or {}
            l5 = p.get("layer_5_digital_access") or {}

            tier = int(l2.get("wealth_tier_norm", p.get("wealth_tier_norm", 3)) or 3)
            inst_trust = float(l3.get("institutional_trust", 0.45))
            inter_trust = float(l3.get("interpersonal_trust", 0.25))
            price_sens = float(l2.get("price_sensitivity", 0.55))
            scam_exp = float(l3.get("prior_scam_exposure", 0.45))
            openness = float(l3.get("innovation_openness", 0.50))
            attitude = str(l3.get("attitude_segment") or p.get("attitude_segment") or "neutral")

            if "bancarizacion" in metric:
                hits += 1.0 if l2.get("has_bank_account", tier >= 2) else 0.0
            elif "billetera" in metric or "nequi_daviplata" in metric:
                hits += 1.0 if l2.get("uses_digital_wallets", True) else 0.0
            elif "pse" in metric:
                hits += 1.0 if l2.get("uses_pse", tier >= 3) else 0.0
            elif "internet" in metric:
                hits += 1.0 if l5.get("home_internet", tier >= 3) else 0.0
            elif "smartphone" in metric:
                hits += 1.0 if l5.get("has_smartphone", True) else 0.0
            elif "informalidad" in metric:
                hits += 1.0 if l2.get("is_informal", tier <= 2) else 0.0
            elif "efectivo" in metric or "contraentrega" in metric or "tiendas_de_barrio" in metric:
                hits += 1.0 if ("Efectivo" in (l2.get("payment_methods") or []) and tier <= 3) else 0.0
            elif "confianza_interpersonal" in metric:
                hits += 1.0 if inter_trust >= 0.30 else 0.0
            elif "confianza_bancos" in metric:
                hits += 1.0 if inst_trust >= 0.48 else 0.0
            elif "desconfianza" in metric or "rechazo" in metric or "abandono" in metric:
                hits += 1.0 if (attitude in ("esceptico", "critico_hate") or inst_trust < 0.48) else 0.0
            elif "sensibilidad" in metric:
                hits += 1.0 if price_sens >= 0.52 else 0.0
            elif "estafa" in metric or "victimiz" in metric:
                hits += 1.0 if scam_exp >= 0.58 else 0.0
            elif "whatsapp" in metric:
                chans = (p.get("layer_4_behavioral") or {}).get("preferred_channels") or []
                is_wa = (chans[0] == "whatsapp_1on1") if chans else False
                hits += 1.0 if (is_wa and l5.get("has_smartphone", True) and price_sens <= 0.88) else 0.0
            elif "disposicion_prueba" in metric or "herramientas_digitales" in metric or "reserva_digital" in metric:
                hits += 1.0 if openness >= 0.50 else 0.0
            else:
                hits += 1.0 if (openness >= 0.48 and inst_trust >= 0.40) else 0.0

        return round(100.0 * hits / max(1, n), 2)


class CalibrationEngine:
    """Ejecuta el Gate de Calibración cerrado contra anclas verificadas medidas sobre población real/sintética."""

    def evaluate_gate(
        self,
        bundle: Dict[str, Any],
        study_context: Optional[Dict[str, Any]] = None,
        anchors_override: Optional[List[Dict[str, Any]]] = None,
        population: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        sctx = study_context or bundle.get("study_context") or {}
        sector = str(sctx.get("sector") or "general").lower()
        geo = str(sctx.get("geographic_scope") or "Nacional")

        all_anchors = list(anchors_override) if anchors_override is not None else _load_anchors_yaml()
        verified_anchors = [
            a
            for a in all_anchors
            if isinstance(a, dict)
            and a.get("verified") is True
            and a.get("value") is not None
            and bool(str(a.get("source_url") or "").strip())
            and bool(str(a.get("retrieved_at") or "").strip())
        ]

        pertinent_verified = [
            a
            for a in verified_anchors
            if str(a.get("sector") or "").lower() in (sector, "general")
            or sector in [str(s).lower() for s in (a.get("sectors") or [])]
            or str(a.get("geo") or "").lower() in geo.lower()
        ]

        # Fallo cerrado (R-02 / BK-24): sin >= 15 anclas verificadas y >= 5 sector/geo, el gate NO se ejecuta
        if len(verified_anchors) < 15 or len(pertinent_verified) < 5:
            return {
                "executed": False,
                "status": "NO_EJECUTADO",
                "gate": "NO_EJECUTADO",
                "reason": "anclas verificadas insuficientes (requiere >=15 verificadas y >=5 sector/geo)",
                "anchors_count": len(all_anchors),
                "verified_anchors_count": len(verified_anchors),
                "sector_geo_anchors": len(pertinent_verified),
                "all_dated": False,
                "all_verified": False,
                "mean_absolute_gap_pp": None,
                "checks": [],
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }

        # Usar población real del estudio si se suministra o muestrear cohorte representativa del Country Pack
        pop = population
        if not pop:
            from .persona_engine_v2 import PersonaEngineV2

            pop = PersonaEngineV2("co").generate_cohort(count=80, study_context=sctx, seed=2026)["personas"]

        probe = AnchorProbe()
        checks: List[Dict[str, Any]] = []
        within_tol = 0
        severe_failures = 0
        for anc in verified_anchors[:15]:
            target_v = float(anc["value"])
            tol_pp = float(anc.get("tolerance_pp") or 12.0)
            sim_v = probe.measure(anc, pop)
            gap = round(abs(sim_v - target_v), 2)
            passed_tol = gap <= tol_pp
            if passed_tol:
                within_tol += 1
            if gap > max(20.0, tol_pp * 1.5):
                severe_failures += 1
            checks.append(
                {
                    "anchor_id": anc.get("anchor_id") or anc.get("id"),
                    "metric": anc.get("metric"),
                    "anchor_value": target_v,
                    "simulated_value": sim_v,
                    "gap_pp": gap,
                    "tolerance_pp": tol_pp,
                    "within_tolerance": passed_tol,
                    "source": anc.get("source_name") or anc.get("source"),
                    "source_url": anc.get("source_url"),
                    "retrieved_at": anc.get("retrieved_at"),
                    "date": anc.get("period") or anc.get("date"),
                }
            )

        mean_gap = round(sum(c["gap_pp"] for c in checks) / max(1, len(checks)), 2)
        pass_ratio = within_tol / max(1, len(checks))
        if severe_failures >= 3 or mean_gap > 22.0 or pass_ratio < 0.50:
            gate = "NO APROBADO"
        elif mean_gap <= 12.0 and severe_failures == 0 and pass_ratio >= 0.80:
            gate = "APROBADO"
        else:
            gate = "PARCIAL"

        return {
            "executed": True,
            "status": gate,
            "gate": gate,
            "anchors_count": len(all_anchors),
            "verified_anchors_count": len(verified_anchors),
            "sector_geo_anchors": len(pertinent_verified),
            "all_dated": True,
            "all_verified": True,
            "mean_absolute_gap_pp": mean_gap,
            "checks": checks,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def evaluate_replica_stability(replicas: List[Dict[str, float]]) -> Dict[str, Any]:
        """Calcula CV entre réplicas independientes (ej. semilla A vs B vs C) para V-30."""
        if len(replicas) < 2:
            return {"replicas_count": len(replicas), "cv_by_metric": {}, "stable": True}

        metrics = sorted({k for r in replicas for k in r.keys()})
        cv_map: Dict[str, float] = {}
        for m in metrics:
            vals = [float(r[m]) for r in replicas if m in r]
            if len(vals) < 2:
                continue
            mean_v = sum(vals) / len(vals)
            if abs(mean_v) < 1e-6:
                cv_map[m] = 0.0
                continue
            var = sum((v - mean_v) ** 2 for v in vals) / len(vals)
            cv_map[m] = round(math.sqrt(var) / abs(mean_v), 4)

        max_cv = max(cv_map.values(), default=0.0)
        return {
            "replicas_count": len(replicas),
            "cv_by_metric": cv_map,
            "max_cv": max_cv,
            "stable": max_cv <= 0.25,
        }


class BayesianCalibrator:
    """Recalibración Bayesiana Beta-Binomial cuando ingresan datos reales de piloto/encuesta."""

    @staticmethod
    def update_with_real_data(
        prior_conversion_rate: float,
        real_trials: int,
        real_conversions: int,
        prior_strength: float = 20.0,
        project_dir: Optional[Path] = None,
        notes: str = "",
    ) -> Dict[str, Any]:
        p0 = max(0.01, min(0.95, float(prior_conversion_rate)))
        alpha_prior = p0 * prior_strength
        beta_prior = (1.0 - p0) * prior_strength

        n_real = max(0, int(real_trials))
        k_real = max(0, min(n_real, int(real_conversions)))

        alpha_post = alpha_prior + k_real
        beta_post = beta_prior + (n_real - k_real)
        posterior_mean = round(alpha_post / (alpha_post + beta_post), 4)

        var_post = (alpha_post * beta_post) / (((alpha_post + beta_post) ** 2) * (alpha_post + beta_post + 1.0))
        std_post = math.sqrt(max(0.0, var_post))
        ci_low = round(max(0.0, posterior_mean - 1.96 * std_post), 4)
        ci_high = round(min(1.0, posterior_mean + 1.96 * std_post), 4)

        result = {
            "prior_rate": round(p0, 4),
            "real_trials": n_real,
            "real_conversions": k_real,
            "observed_real_rate": round(k_real / max(1, n_real), 4) if n_real > 0 else None,
            "posterior_rate": posterior_mean,
            "credible_interval_95": [ci_low, ci_high],
            "tag": "[REAL]" if n_real >= 30 else "[SINTÉTICO·CALIBRADO]",
            "notes": notes,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        if project_dir is not None:
            pdir = Path(project_dir)
            pdir.mkdir(parents=True, exist_ok=True)
            (pdir / "real_data_batch.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            hist_path = pdir / "calibration_history.json"
            hist = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else []
            hist.append(result)
            hist_path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")

        return result
