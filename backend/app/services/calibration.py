"""Calibración Empírica Colombia (anchors.yaml, AnchorProbe sobre población, Gate cerrado y Recalibración Bayesiana)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from .analytics.weighting_and_stats import wilson_ci_95

DEFAULT_MIN_CITY_SAMPLE: int = 5
CALIBRATION_SCOPE_ID: str = "calibracion_atributos_sinteticos"
CALIBRATION_SCOPE_LABEL: str = (
    "Calibración de atributos sintéticos (demográficos, laborales y digitales). "
    "NO equivale a validación comercial ni observa demanda real de mercado."
)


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


HOLDOUT_ANCHOR_IDS: frozenset[str] = frozenset(
    {"ANC-002", "ANC-008", "ANC-022", "ANC-023", "ANC-026", "ANC-028"}
)


def design_stratified_calibration_sample(
    anchors: List[Dict[str, Any]],
    *,
    precision_pp: float = 15.0,
    confidence_z: float = 1.96,
    min_per_city: Optional[int] = None,
) -> Dict[str, Any]:
    """Calcula antes de correr el tamaño muestral estratificado por ciudad según precisión objetivo (IC 95%)."""
    clean_prec = max(2.0, min(25.0, float(precision_pp)))
    margin_ratio = clean_prec / 100.0
    formula_n = int(math.ceil((float(confidence_z) ** 2) * 0.25 / (margin_ratio ** 2)))
    req_city = max(DEFAULT_MIN_CITY_SAMPLE, formula_n)
    if min_per_city is not None:
        req_city = max(req_city, int(min_per_city))

    cities: List[str] = []
    seen_low: set[str] = set()
    for anc in anchors:
        geo_raw = str(anc.get("geo") or "Nacional").strip()
        geo_low = geo_raw.lower()
        if geo_low in ("nacional", "colombia", "") or geo_low in seen_low:
            continue
        seen_low.add(geo_low)
        cities.append(geo_raw)

    planned_by_city = {city: req_city for city in cities}
    national_complement = max(req_city, 120)
    total_planned = sum(planned_by_city.values()) + national_complement
    return {
        "target_precision_pp": round(clean_prec, 2),
        "confidence_z": round(float(confidence_z), 3),
        "required_per_city": req_city,
        "national_complement": national_complement,
        "planned_by_city": planned_by_city,
        "total_planned": total_planned,
    }


def generate_stratified_calibration_cohort(
    anchors: List[Dict[str, Any]],
    *,
    precision_pp: float = 15.0,
    seed: int = 2026,
    study_context: Optional[Dict[str, Any]] = None,
    min_per_city: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Genera una cohorte estratificada garantizando la cuota requerida por cada ciudad con ancla."""
    from .persona_engine_v2 import PersonaEngineV2

    plan = design_stratified_calibration_sample(
        anchors,
        precision_pp=precision_pp,
        min_per_city=min_per_city,
    )
    engine = PersonaEngineV2("co")
    sctx = study_context or {}
    personas: List[Dict[str, Any]] = []
    for idx, (city, qty) in enumerate(plan["planned_by_city"].items()):
        sub = engine.generate_cohort(
            count=qty,
            study_context=sctx,
            target_cities=[city],
            seed=seed + (idx + 1) * 101,
        )["personas"]
        personas.extend(sub)

    nat = engine.generate_cohort(
        count=plan["national_complement"],
        study_context=sctx,
        seed=seed,
    )["personas"]
    personas.extend(nat)
    return personas


class AnchorProbe:
    """Interroga atributos reales de una población sintética con fallo cerrado por ciudad y Wilson 95%."""

    @staticmethod
    def measure_with_uncertainty(
        anchor: Dict[str, Any],
        population: List[Dict[str, Any]],
        min_city_sample: int = DEFAULT_MIN_CITY_SAMPLE,
    ) -> Dict[str, Any]:
        if not population:
            return {
                "measured": False,
                "value_pct": None,
                "n": 0,
                "ci_95_low_pct": None,
                "ci_95_high_pct": None,
                "half_width_pp": None,
                "unmeasured_reason": "Población vacía; sin individuos para medir ancla.",
            }

        metric = str(anchor.get("metric") or "").lower()
        geo_raw = str(anchor.get("geo") or "Nacional").strip()
        geo = geo_raw.lower()

        # Fallo cerrado por ciudad: si requiere ciudad específica y no alcanza el umbral, nunca caer a Nacional
        cohort = population
        if geo not in ("nacional", "colombia", ""):
            city_subset = [
                p for p in population
                if geo in str((p.get("layer_1_demographics") or {}).get("city_name") or p.get("city_name") or "").lower()
            ]
            if len(city_subset) < min_city_sample:
                return {
                    "measured": False,
                    "value_pct": None,
                    "n": len(city_subset),
                    "ci_95_low_pct": None,
                    "ci_95_high_pct": None,
                    "half_width_pp": None,
                    "unmeasured_reason": (
                        f"Muestra local insuficiente para {geo_raw} "
                        f"(n={len(city_subset)} < umbral={min_city_sample}); sin fallback al promedio nacional."
                    ),
                }
            cohort = city_subset

        # Subcohortes estructurales según unidad de medida del ancla
        if "herramientas_digitales" in metric or "facturacion_electronica" in metric:
            biz_formal = [
                p for p in cohort
                if (p.get("layer_2_socioeconomic") or {}).get("operates_business") is True
                and (p.get("layer_2_socioeconomic") or {}).get("is_formal_business") is True
            ]
            if biz_formal:
                cohort = biz_formal
            else:
                biz_any = [p for p in cohort if (p.get("layer_2_socioeconomic") or {}).get("operates_business") is True]
                if biz_any:
                    cohort = biz_any
        elif "microempresas" in metric:
            biz_any = [p for p in cohort if (p.get("layer_2_socioeconomic") or {}).get("operates_business") is True]
            if biz_any:
                cohort = biz_any
        elif "motocicleta" in metric or "soat" in metric or "seguro_todo_riesgo" in metric:
            owners = [
                p for p in cohort
                if (p.get("layer_2_socioeconomic") or {}).get("vehicle_type") in ("motocicleta", "automovil")
            ]
            if owners:
                cohort = owners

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
            elif "herramientas_digitales" in metric or "facturacion_electronica" in metric:
                if "uses_business_digital_tools" in l2:
                    hits += 1.0 if l2.get("uses_business_digital_tools") else 0.0
                else:
                    hits += 1.0 if (l5.get("has_smartphone", True) and openness >= 0.42) else 0.0
            elif "microempresas" in metric:
                if "business_size" in l2:
                    hits += 1.0 if l2.get("business_size") == "microempresa" else 0.0
                else:
                    hits += 1.0 if tier <= 4 else 0.0
            elif "motocicleta" in metric:
                hits += 1.0 if l2.get("vehicle_type") == "motocicleta" else 0.0
            elif "soat" in metric:
                hits += 1.0 if l2.get("has_soat") else 0.0
            elif "seguro_todo_riesgo" in metric:
                hits += 1.0 if (l2.get("has_soat") and l2.get("vehicle_type") == "automovil" and tier >= 3) else 0.0
            elif "arriendo" in metric:
                hits += 1.0 if l2.get("housing_tenure") == "arriendo" else 0.0
            elif "efectivo" in metric or "contraentrega" in metric or "tiendas_de_barrio" in metric:
                hits += 1.0 if ("Efectivo" in (l2.get("payment_methods") or []) and tier <= 3) else 0.0
            elif "confianza_interpersonal" in metric:
                hits += 1.0 if inter_trust >= 0.30 else 0.0
            elif "confianza_bancos" in metric:
                hits += 1.0 if inst_trust >= 0.48 else 0.0
            elif "desconfianza" in metric or "rechazo" in metric or "abandono" in metric or "desconocimiento" in metric:
                hits += 1.0 if (attitude in ("esceptico", "critico_hate") or inst_trust < 0.48) else 0.0
            elif "sensibilidad" in metric:
                hits += 1.0 if price_sens >= 0.52 else 0.0
            elif "estafa" in metric or "victimiz" in metric:
                if "reported_digital_scam_12m" in l3:
                    hits += 1.0 if l3.get("reported_digital_scam_12m") else 0.0
                else:
                    hits += 1.0 if scam_exp >= 0.58 else 0.0
            elif "whatsapp" in metric:
                chans = (p.get("layer_4_behavioral") or {}).get("preferred_channels") or []
                is_wa = (chans[0] == "whatsapp_1on1") if chans else False
                hits += 1.0 if (is_wa and l5.get("has_smartphone", True) and price_sens <= 0.88) else 0.0
            elif any(
                k in metric
                for k in (
                    "disposicion_prueba",
                    "reserva_digital",
                    "tasa_finalizacion",
                    "telemedicina",
                    "juridica",
                    "voz_a_voz",
                    "domicilio",
                    "microcredenciales",
                    "gasto_bolsillo",
                )
            ):
                hits += 1.0 if (openness >= 0.48 and l5.get("has_smartphone", True)) else 0.0
            else:
                return {
                    "measured": False,
                    "value_pct": None,
                    "n": n,
                    "ci_95_low_pct": None,
                    "ci_95_high_pct": None,
                    "half_width_pp": None,
                    "unmeasured_reason": f"Sin sonda explícita para métrica '{metric}'.",
                }

        k_hits = max(0, min(n, int(round(hits))))
        val_pct = round(100.0 * k_hits / max(1, n), 2)
        lo, hi = wilson_ci_95(k_hits, n)
        ci_lo = round(lo * 100.0, 2)
        ci_hi = round(hi * 100.0, 2)
        return {
            "measured": True,
            "value_pct": val_pct,
            "n": n,
            "ci_95_low_pct": ci_lo,
            "ci_95_high_pct": ci_hi,
            "half_width_pp": round((ci_hi - ci_lo) / 2.0, 2),
            "unmeasured_reason": "",
        }

    @staticmethod
    def measure(
        anchor: Dict[str, Any],
        population: List[Dict[str, Any]],
        min_city_sample: int = DEFAULT_MIN_CITY_SAMPLE,
    ) -> Optional[float]:
        res = AnchorProbe.measure_with_uncertainty(anchor, population, min_city_sample=min_city_sample)
        return res["value_pct"]


class CalibrationEngine:
    """Ejecuta el Gate de Calibración cerrado contra anclas verificadas medidas sobre población real/sintética."""

    def evaluate_gate(
        self,
        bundle: Dict[str, Any],
        study_context: Optional[Dict[str, Any]] = None,
        anchors_override: Optional[List[Dict[str, Any]]] = None,
        population: Optional[List[Dict[str, Any]]] = None,
        min_city_sample: Optional[int] = None,
        precision_pp: float = 15.0,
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
                "calibration_scope": CALIBRATION_SCOPE_ID,
                "calibration_scope_label": CALIBRATION_SCOPE_LABEL,
                "commercial_validation_proven": False,
                "is_real_market_observation": False,
                "reason": "anclas verificadas insuficientes (requiere >=15 verificadas y >=5 sector/geo)",
                "anchors_count": len(all_anchors),
                "verified_anchors_count": len(verified_anchors),
                "sector_geo_anchors": len(pertinent_verified),
                "all_dated": False,
                "all_verified": False,
                "unmeasured_count": 0,
                "mean_absolute_gap_pp": None,
                "sample_plan": None,
                "checks": [],
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }

        sample_plan = design_stratified_calibration_sample(
            verified_anchors,
            precision_pp=precision_pp,
            min_per_city=min_city_sample,
        )
        effective_min_city = (
            int(min_city_sample)
            if min_city_sample is not None
            else (sample_plan["required_per_city"] if population is None else DEFAULT_MIN_CITY_SAMPLE)
        )

        # Diseñar y generar cohorte estratificada por ciudad cuando no se suministra población externa
        pop = population
        if not pop:
            pop = generate_stratified_calibration_cohort(
                verified_anchors,
                precision_pp=precision_pp,
                seed=2026,
                study_context=sctx,
                min_per_city=min_city_sample,
            )

        probe = AnchorProbe()
        checks: List[Dict[str, Any]] = []
        within_tol = 0
        severe_failures = 0
        unmeasured_count = 0
        measured_gaps: List[float] = []
        for anc in verified_anchors:
            anc_id = str(anc.get("anchor_id") or anc.get("id") or "")
            split = "holdout" if anc_id in HOLDOUT_ANCHOR_IDS else "train"
            target_v = float(anc["value"])
            tol_pp = float(anc.get("tolerance_pp") or 12.0)
            meas = probe.measure_with_uncertainty(anc, pop, min_city_sample=effective_min_city)
            sim_v = meas["value_pct"]
            if not meas["measured"] or sim_v is None:
                unmeasured_count += 1
                severe_failures += 1
                checks.append(
                    {
                        "anchor_id": anc_id,
                        "split": split,
                        "geo": anc.get("geo") or "Nacional",
                        "metric": anc.get("metric"),
                        "anchor_value": target_v,
                        "simulated_value": None,
                        "n": meas["n"],
                        "ci_95_low_pct": None,
                        "ci_95_high_pct": None,
                        "half_width_pp": None,
                        "gap_pp": None,
                        "tolerance_pp": tol_pp,
                        "within_tolerance": False,
                        "unmeasured": True,
                        "unmeasured_reason": meas["unmeasured_reason"],
                        "source": anc.get("source_name") or anc.get("source"),
                        "source_url": anc.get("source_url"),
                        "retrieved_at": anc.get("retrieved_at"),
                        "date": anc.get("period") or anc.get("date"),
                    }
                )
                continue

            gap = round(abs(sim_v - target_v), 2)
            measured_gaps.append(gap)
            passed_tol = gap <= tol_pp
            if passed_tol:
                within_tol += 1
            if gap > max(20.0, tol_pp * 1.5):
                severe_failures += 1
            checks.append(
                {
                    "anchor_id": anc_id,
                    "split": split,
                    "geo": anc.get("geo") or "Nacional",
                    "metric": anc.get("metric"),
                    "anchor_value": target_v,
                    "simulated_value": sim_v,
                    "n": meas["n"],
                    "ci_95_low_pct": meas["ci_95_low_pct"],
                    "ci_95_high_pct": meas["ci_95_high_pct"],
                    "half_width_pp": meas["half_width_pp"],
                    "gap_pp": gap,
                    "tolerance_pp": tol_pp,
                    "within_tolerance": passed_tol,
                    "unmeasured": False,
                    "unmeasured_reason": "",
                    "source": anc.get("source_name") or anc.get("source"),
                    "source_url": anc.get("source_url"),
                    "retrieved_at": anc.get("retrieved_at"),
                    "date": anc.get("period") or anc.get("date"),
                }
            )

        mean_gap = round(sum(measured_gaps) / len(measured_gaps), 2) if measured_gaps else None
        pass_ratio = within_tol / max(1, len(checks))
        if severe_failures >= 3 or mean_gap is None or mean_gap > 22.0 or pass_ratio < 0.50:
            gate = "NO APROBADO"
        elif unmeasured_count == 0 and mean_gap <= 12.0 and severe_failures == 0 and pass_ratio >= 0.80:
            gate = "APROBADO"
        else:
            gate = "PARCIAL"

        def _summarize_split(split_name: str) -> Dict[str, Any]:
            subset = [c for c in checks if c["split"] == split_name]
            gaps = [float(c["gap_pp"]) for c in subset if c["gap_pp"] is not None]
            ok_cnt = sum(1 for c in subset if c["within_tolerance"])
            unm_cnt = sum(1 for c in subset if c["unmeasured"])
            return {
                "count": len(subset),
                "within_tolerance_count": ok_cnt,
                "unmeasured_count": unm_cnt,
                "pass_ratio": round(ok_cnt / max(1, len(subset)), 4) if subset else 0.0,
                "mean_absolute_gap_pp": round(sum(gaps) / len(gaps), 2) if gaps else None,
                "max_gap_pp": round(max(gaps), 2) if gaps else None,
            }

        return {
            "executed": True,
            "status": gate,
            "gate": gate,
            "calibration_scope": CALIBRATION_SCOPE_ID,
            "calibration_scope_label": CALIBRATION_SCOPE_LABEL,
            "commercial_validation_proven": False,
            "is_real_market_observation": False,
            "anchors_count": len(all_anchors),
            "verified_anchors_count": len(verified_anchors),
            "sector_geo_anchors": len(pertinent_verified),
            "all_dated": True,
            "all_verified": True,
            "unmeasured_count": unmeasured_count,
            "mean_absolute_gap_pp": mean_gap,
            "sample_plan": sample_plan,
            "train_summary": _summarize_split("train"),
            "holdout_summary": _summarize_split("holdout"),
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
        calibration_gate_passed: bool = False,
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
            "tag": (
                "[REAL]"
                if n_real >= 30
                else ("[SINTÉTICO·CALIBRADO]" if calibration_gate_passed else "[SINTÉTICO·NO CALIBRADO]")
            ),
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

    @classmethod
    def compare_and_recalibrate(
        cls,
        project_dir: Optional[Path],
        sector: str,
        city: str,
        synthetic_summary: Dict[str, Any],
        real_data_batch: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Compara lote real anonimizado y consentido contra resultados sintéticos y recalibra parámetros por sector/ciudad."""
        if real_data_batch.get("consent_verified") is not True or real_data_batch.get("anonymized") is not True:
            raise ValueError("El lote real requiere consent_verified=True y anonymized=True (fail-closed).")

        syn_conv = float(synthetic_summary.get("conversion_rate") or 0.08)
        n_real = max(1, int(real_data_batch.get("real_trials") or 0))
        k_real = max(0, min(n_real, int(real_data_batch.get("real_conversions") or 0)))

        upd = cls.update_with_real_data(
            prior_conversion_rate=syn_conv,
            real_trials=n_real,
            real_conversions=k_real,
            prior_strength=float(real_data_batch.get("prior_strength") or 20.0),
            project_dir=None,
            notes=str(real_data_batch.get("notes") or f"Comparación {sector} ({city})"),
            calibration_gate_passed=bool(real_data_batch.get("calibration_gate_passed", False)),
        )
        obs_conv = float(upd["observed_real_rate"] if upd["observed_real_rate"] is not None else syn_conv)

        syn_prices = dict(synthetic_summary.get("price_acceptance_by_tier") or {})
        obs_prices = dict(real_data_batch.get("observed_price_acceptance") or {})
        price_diffs: List[Dict[str, Any]] = []
        gaps_price: List[float] = []
        for tier in sorted(set(syn_prices.keys()) | set(obs_prices.keys()), key=lambda x: str(x)):
            s_val = float(syn_prices.get(tier, 0.0))
            r_val = float(obs_prices.get(tier, s_val))
            gap = round((r_val - s_val) * 100.0, 2)
            gaps_price.append(r_val - s_val)
            price_diffs.append({
                "tier": str(tier),
                "synthetic_acceptance": round(s_val, 4),
                "observed_acceptance": round(r_val, 4),
                "gap_pp": gap,
            })

        syn_obj = [str(x) for x in (synthetic_summary.get("top_objections") or [])]
        obs_obj = [str(x) for x in (real_data_batch.get("observed_top_objections") or [])]
        overlap = [o for o in obs_obj if o in syn_obj]

        params = dict(synthetic_summary.get("parameters") or {})
        b_discount = float(params.get("hypothetical_bias_discount", 0.50))
        b_price = float(params.get("price_sensitivity", 0.55))
        b_acq = float(params.get("acquiescence", 0.12))

        ratio_conv = obs_conv / max(0.01, syn_conv)
        raw_new_discount = max(0.20, min(0.90, round(b_discount * (0.5 + 0.5 * ratio_conv), 4)))
        if raw_new_discount == b_discount and abs(obs_conv - syn_conv) > 1e-4:
            raw_new_discount = round(max(0.20, min(0.90, b_discount + (0.02 if obs_conv > syn_conv else -0.02))), 4)

        mean_price_gap = sum(gaps_price) / len(gaps_price) if gaps_price else (obs_conv - syn_conv)
        raw_new_price = max(0.15, min(0.95, round(b_price - 0.5 * mean_price_gap, 4)))
        if raw_new_price == b_price and abs(mean_price_gap) > 1e-4:
            raw_new_price = round(max(0.15, min(0.95, b_price + (0.03 if mean_price_gap < 0 else -0.03))), 4)

        raw_new_acq = max(0.02, min(0.45, round(b_acq + 0.25 * (syn_conv - obs_conv), 4)))
        if raw_new_acq == b_acq and abs(syn_conv - obs_conv) > 1e-4:
            raw_new_acq = round(max(0.02, min(0.45, b_acq + (0.01 if syn_conv > obs_conv else -0.01))), 4)

        now_iso = datetime.now(timezone.utc).isoformat()
        parameter_updates = [
            {
                "parameter": "hypothetical_bias_discount",
                "sector": sector,
                "city": city,
                "before": round(b_discount, 4),
                "after": raw_new_discount,
                "delta": round(raw_new_discount - b_discount, 4),
                "evidence": f"Conversión sintética {syn_conv:.3f} vs real {obs_conv:.3f} (N={n_real})",
                "updated_at": now_iso,
            },
            {
                "parameter": "price_sensitivity",
                "sector": sector,
                "city": city,
                "before": round(b_price, 4),
                "after": raw_new_price,
                "delta": round(raw_new_price - b_price, 4),
                "evidence": f"Brecha media aceptación precio: {mean_price_gap*100:+.1f} pp",
                "updated_at": now_iso,
            },
            {
                "parameter": "acquiescence",
                "sector": sector,
                "city": city,
                "before": round(b_acq, 4),
                "after": raw_new_acq,
                "delta": round(raw_new_acq - b_acq, 4),
                "evidence": f"Sobreestimación sintética: {(syn_conv - obs_conv)*100:+.1f} pp",
                "updated_at": now_iso,
            },
        ]

        result = {
            **upd,
            "sector": sector,
            "city": city,
            "channel": str(real_data_batch.get("channel") or ""),
            "consent_verified": True,
            "anonymized": True,
            "side_by_side_comparison": {
                "conversion_rate": {
                    "synthetic": round(syn_conv, 4),
                    "observed_real": round(obs_conv, 4),
                    "posterior": upd["posterior_rate"],
                    "gap_pp": round((obs_conv - syn_conv) * 100.0, 2),
                },
                "price_acceptance_by_tier": price_diffs,
                "objections": {
                    "synthetic_top": syn_obj,
                    "observed_top": obs_obj,
                    "overlap": overlap,
                },
            },
            "parameter_updates": parameter_updates,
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


class LLMCalibrationHoldoutRunner:
    """Ejecuta un hold-out trazable en modo real llm_agent y evalúa sus respuestas contra anclas verificadas."""

    def __init__(self, llm_client: Optional[Any] = None):
        if llm_client is None:
            from ..utils.llm_client import LLMClient

            llm_client = LLMClient()
        self.llm_client = llm_client

    @staticmethod
    def _select_stratified_sample(population: List[Dict[str, Any]], sample_size: int) -> List[Dict[str, Any]]:
        if sample_size <= 0 or not population:
            return []
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for p in population:
            city = str((p.get("layer_1_demographics") or {}).get("city_name") or "Otra")
            buckets.setdefault(city, []).append(p)
        selected: List[Dict[str, Any]] = []
        city_keys = list(buckets.keys())
        idx = 0
        while len(selected) < sample_size and any(buckets.values()):
            ckey = city_keys[idx % len(city_keys)]
            if buckets[ckey]:
                selected.append(buckets[ckey].pop(0))
            idx += 1
        return selected

    def run(
        self,
        *,
        population: Optional[List[Dict[str, Any]]] = None,
        sample_size: Optional[int] = None,
        seed: int = 2026,
        study_context: Optional[Dict[str, Any]] = None,
        min_city_sample: Optional[int] = None,
        precision_pp: float = 20.0,
    ) -> Dict[str, Any]:
        sctx = study_context or {"sector": "fintech_escrow", "geographic_scope": "Colombia"}
        all_anchors = [a for a in _load_anchors_yaml() if a.get("verified") is True]
        sample_plan = design_stratified_calibration_sample(
            all_anchors,
            precision_pp=precision_pp,
            min_per_city=min_city_sample,
        )
        effective_min_city = (
            int(min_city_sample)
            if min_city_sample is not None
            else sample_plan["required_per_city"]
        )
        if population is None:
            population = generate_stratified_calibration_cohort(
                all_anchors,
                precision_pp=precision_pp,
                seed=seed,
                study_context=sctx,
                min_per_city=effective_min_city,
            )

        target_n = len(population) if sample_size is None else int(sample_size)
        sample = self._select_stratified_sample(list(population), target_n)
        records: List[Dict[str, Any]] = []
        llm_personas: List[Dict[str, Any]] = []
        requested_models: set[str] = set()
        resolved_models: set[str] = set()

        for offset, p in enumerate(sample):
            l1 = p.get("layer_1_demographics") or {}
            l2 = p.get("layer_2_socioeconomic") or {}
            l3 = p.get("layer_3_psychographics") or {}
            persona_summary = {
                "persona_id": p.get("persona_id"),
                "city_name": l1.get("city_name"),
                "region_macro": l1.get("region_macro"),
                "stratum_code": l1.get("stratum_code"),
                "age": l1.get("age"),
                "education_level": l1.get("education_level"),
                "occupation": l1.get("occupation"),
                "monthly_income_cop": l2.get("monthly_income_cop"),
                "operates_business": l2.get("operates_business"),
                "has_bank_account": l2.get("has_bank_account"),
                "attitude_segment": l3.get("attitude_segment"),
            }
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Responde únicamente con un objeto JSON válido (sin markdown ni texto adicional) "
                        "representando con realismo estadístico en Colombia (DANE / Superfinanciera / RUNT) "
                        "los hábitos reales de este perfil ciudadano."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        "Evalúa este perfil colombiano y responde JSON con estas claves exactas:\n"
                        "- uses_digital_wallets (bool)\n"
                        "- has_smartphone (bool)\n"
                        "- is_informal (bool)\n"
                        "- vehicle_type ('motocicleta' | 'automovil' | 'ninguno')\n"
                        "- uses_business_digital_tools (bool, false si no opera negocio)\n"
                        "- confidence_note (string breve)\n\n"
                        f"Perfil: {json.dumps(persona_summary, ensure_ascii=False)}"
                    ),
                },
            ]
            req_model = str(getattr(self.llm_client, "model", None) or "unknown")
            requested_models.add(req_model)

            try:
                raw_resp = self.llm_client.chat_json(messages, temperature=0.2, max_tokens=300, max_attempts=2)
                audit = dict(getattr(self.llm_client, "last_audit_metadata", {}) or {})
                prompt_hash = str(audit.get("prompt_hash") or "")
                res_model = str(audit.get("resolved_model") or audit.get("model") or req_model)
                if not isinstance(raw_resp, dict) or not prompt_hash:
                    raise ValueError("Respuesta LLM inválida o sin prompt_hash")
                for req_key in ("uses_digital_wallets", "has_smartphone", "is_informal"):
                    if req_key not in raw_resp:
                        raise ValueError(f"Falta campo requerido '{req_key}' en respuesta LLM")

                veh_val = str(raw_resp.get("vehicle_type") or l2.get("vehicle_type") or "ninguno").strip().lower()
                if veh_val not in ("motocicleta", "automovil", "ninguno"):
                    veh_val = str(l2.get("vehicle_type") or "ninguno")

                resolved_models.add(res_model)
                updated_p = json.loads(json.dumps(p, ensure_ascii=False))
                updated_p["layer_2_socioeconomic"]["uses_digital_wallets"] = bool(raw_resp["uses_digital_wallets"])
                updated_p["layer_2_socioeconomic"]["is_informal"] = bool(raw_resp["is_informal"])
                updated_p["layer_2_socioeconomic"]["vehicle_type"] = veh_val
                if "uses_business_digital_tools" in raw_resp:
                    updated_p["layer_2_socioeconomic"]["uses_business_digital_tools"] = bool(
                        raw_resp["uses_business_digital_tools"]
                    )
                updated_p["layer_5_digital_access"]["has_smartphone"] = bool(raw_resp["has_smartphone"])
                llm_personas.append(updated_p)

                records.append(
                    {
                        "persona_id": p.get("persona_id"),
                        "city_name": l1.get("city_name"),
                        "stratum_code": l1.get("stratum_code"),
                        "generation_mode": "llm_agent",
                        "requested_model": req_model,
                        "resolved_model": res_model,
                        "prompt_hash": prompt_hash,
                        "seed_used": seed + offset,
                        "response": raw_resp,
                    }
                )
            except Exception as exc:
                audit = dict(getattr(self.llm_client, "last_audit_metadata", {}) or {})
                records.append(
                    {
                        "persona_id": p.get("persona_id"),
                        "city_name": l1.get("city_name"),
                        "stratum_code": l1.get("stratum_code"),
                        "generation_mode": "llm_error",
                        "requested_model": req_model,
                        "resolved_model": None,
                        "prompt_hash": str(audit.get("prompt_hash") or ""),
                        "seed_used": seed + offset,
                        "error": str(exc)[:300],
                    }
                )

        valid_cnt = sum(1 for r in records if r["generation_mode"] == "llm_agent")
        err_cnt = len(records) - valid_cnt
        if valid_cnt == 0:
            return {
                "status": "failed",
                "calibration_scope": CALIBRATION_SCOPE_ID,
                "calibration_scope_label": CALIBRATION_SCOPE_LABEL,
                "commercial_validation_proven": False,
                "is_real_market_observation": False,
                "sample_size": len(records),
                "llm_valid_count": 0,
                "llm_error_count": err_cnt,
                "requested_models": sorted(requested_models),
                "resolved_models": [],
                "sample_plan": sample_plan,
                "holdout_gate": {"executed": False, "status": "NO_EJECUTADO"},
                "records": records,
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }

        full_gate = CalibrationEngine().evaluate_gate(
            bundle={},
            study_context=sctx,
            population=llm_personas,
            min_city_sample=effective_min_city,
            precision_pp=precision_pp,
        )
        holdout_checks = [c for c in full_gate.get("checks", []) if c.get("split") == "holdout"]
        return {
            "status": "ok" if err_cnt == 0 else "partial",
            "calibration_scope": CALIBRATION_SCOPE_ID,
            "calibration_scope_label": CALIBRATION_SCOPE_LABEL,
            "commercial_validation_proven": False,
            "is_real_market_observation": False,
            "sample_size": len(records),
            "llm_valid_count": valid_cnt,
            "llm_error_count": err_cnt,
            "requested_models": sorted(requested_models),
            "resolved_models": sorted(resolved_models),
            "sample_plan": sample_plan,
            "holdout_gate": {
                "executed": full_gate.get("executed"),
                "status": full_gate.get("gate"),
                "unmeasured_count": full_gate.get("unmeasured_count", 0),
                "holdout_summary": full_gate.get("holdout_summary"),
                "checks": holdout_checks,
            },
            "records": records,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
