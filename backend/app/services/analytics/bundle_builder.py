"""Ensamblador del artefacto único inmutable `analytics_bundle.json` (capítulos 01..12 + ECharts)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from .cx_and_polarization import CXAndPolarizationEngine
from .data_loader import DataLoader
from .funnel_and_cdj import FunnelAndCDJEngine
from .funnel_finance import FunnelFinanceEngine
from .pricing_econometrics import PricingEconometricsEngine
from .qualitative_coder import QualitativeCoder
from .weighting_and_stats import WeightingAndStatsEngine


_VOLATILE_HASH_KEYS = frozenset({"generated_at", "sha256_hash", "retrieved_at"})


def _strip_volatile_fields(obj: Any) -> Any:
    """Elimina marcas de tiempo efímeras para que el hash SHA-256 sea reproducible."""
    if isinstance(obj, dict):
        return {k: _strip_volatile_fields(v) for k, v in obj.items() if k not in _VOLATILE_HASH_KEYS}
    if isinstance(obj, list):
        return [_strip_volatile_fields(item) for item in obj]
    return obj


class AnalyticsBundleBuilder:
    """Ejecuta todos los motores determinísticos y escribe `analytics_bundle.json`."""

    def build(
        self,
        simulation_id: str,
        sim_dir: Path,
        project_dir: Optional[Path] = None,
        country_code: str = "co",
        write_file: bool = True,
        study_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        sim_dir = Path(sim_dir)
        data = DataLoader().load(simulation_id=simulation_id, sim_dir=sim_dir, project_dir=project_dir)

        from ..study_context_builder import load_study_context
        from ..secondary_research import SecondaryResearchEngine
        loaded_ctx = load_study_context("", project_dir=project_dir) if project_dir else None
        study_ctx = study_context or loaded_ctx

        stats_out = WeightingAndStatsEngine(country_code=country_code).analyze(data.survey_responses)
        cx_out = CXAndPolarizationEngine().analyze(data.survey_responses, data.channel_events)
        pricing_out = PricingEconometricsEngine().analyze(data.survey_responses, study_context=study_ctx)
        funnel_out = FunnelAndCDJEngine().analyze(data)

        secondary_out = SecondaryResearchEngine().run(
            study_context=study_ctx or {"project_name": simulation_id, "sector": "general", "geographic_scope": "Colombia"},
            quant_indicators=data.quant_indicators,
            project_dir=project_dir,
        )

        qual_out = QualitativeCoder().analyze(data)

        vw_opt = (pricing_out.get("van_westendorp") or {}).get("nms", {}).get("optimal_revenue_price")
        gg_opt = (pricing_out.get("gabor_granger") or {}).get("optimal_price")
        ref_p = (study_ctx or {}).get("reference_price_cop") or 50_000.0
        raw_opt = gg_opt or vw_opt or ref_p
        if pricing_out.get("mechanism_evaluated") == "comision_pct" and raw_opt and float(raw_opt) <= 100.0:
            bm_ctx = (study_ctx or {}).get("business_model_template") or {}
            avg_gmv = float(bm_ctx.get("avg_gmv_ticket_cop") or ref_p or 60_000.0)
            opt_price = round(avg_gmv * (float(raw_opt) / 100.0), 2)
        else:
            opt_price = raw_opt
        conv_raw = funnel_out.get("overall_awareness_to_adoption")
        conv_prob = max(0.04, conv_raw or 0.08)
        price_src = "observed_simulation" if (gg_opt or vw_opt) else (
            "user_input" if (study_ctx or {}).get("reference_price_cop") else "model_default"
        )
        conv_src = "observed_simulation" if conv_raw else "model_default"
        finance_out = FunnelFinanceEngine().analyze(
            country_code=country_code,
            optimal_price_a=opt_price,
            conversion_rate_probable=min(0.25, conv_prob),
            fixed_monthly_opex_cop=float((study_ctx or {}).get("monthly_opex_cop") or 4_200_000.0),
            unit_label=str((study_ctx or {}).get("unit_label") or "transacciones/mes"),
            unit_var_cost_cop=(study_ctx or {}).get("unit_var_cost_cop"),
            upsell_offer=(study_ctx or {}).get("upsell_offer"),
            study_context=study_ctx,
            price_source=price_src,
            conversion_source=conv_src,
        )

        warnings = []
        if cx_out.get("sycophancy_warning"):
            warnings.append("ALERTA_SYCOPHANCY: >85% respuestas positivas o baja polarización (<0.15).")
        if (cx_out.get("bimodality") or {}).get("bimodal_alert"):
            warnings.append("ALERTA_BIMODALIDAD: Coeficiente de bimodalidad BC > 0.555.")
        if data.is_legacy:
            warnings.append("MODO_LEGADO: Simulación sin encuesta estructurada ni tablas multicanal v2.")
        for gap in data.data_gaps:
            warnings.append(f"VACIO_DATOS_OFICIAL: {gap.get('metric_key')} - {gap.get('reason')}")

        charts_spec = self._build_echarts_specs(pricing_out, funnel_out, finance_out, qual_out, study_ctx=study_ctx, cx=cx_out)

        chapter_slices = {
            "01": {"data_audit": data.audit.to_dict(), "warnings": warnings, "finance_summary": finance_out["unit_economics_ranges"]},
            "02": {"data_audit": data.audit.to_dict(), "weights_summary": stats_out.get("weights_summary"), "quant_indicators": data.quant_indicators[:12]},
            "03": {"quant_indicators": data.quant_indicators, "data_gaps": data.data_gaps},
            "04": {"crosstabs": stats_out.get("crosstabs"), "hypothesis_tests": stats_out.get("hypothesis_tests")},
            "05": {"cx": cx_out, "qualitative_top_codes": qual_out.get("codebook", [])[:4]},
            "06": {"pricing": pricing_out},
            "07": {"funnel_and_cdj": funnel_out, "wilson_high_nps": stats_out.get("wilson_high_nps_rate")},
            "08": {
                "codebook": qual_out.get("codebook"),
                "total_texts_indexed": qual_out.get("total_texts_indexed"),
                "reference_total_records": qual_out.get("reference_total_records"),
                "corpus_coverage_pct": qual_out.get("corpus_coverage_pct"),
                "reconciliation_by_table": qual_out.get("reconciliation_by_table"),
            },
            "09": {"finance": finance_out},
            "10": {"regulatory_and_legal_warnings": finance_out["regulatory_and_legal_warnings"], "sensitivity": finance_out["sensitivity_analysis"]},
            "11": {"scenarios": finance_out["scenarios"], "optimal_price": opt_price, "warnings": warnings},
            "12": {
                "data_audit": data.audit.to_dict(),
                "corpus_coverage_pct": qual_out.get("corpus_coverage_pct"),
                "qualitative_reconciliation": qual_out.get("reconciliation_by_table"),
                "hypothesis_tests": stats_out.get("hypothesis_tests"),
            },
        }

        has_llm_agent = bool(data.survey_responses) and all(
            s.get("generation_mode") == "llm_agent" for s in data.survey_responses
        )
        has_rules_domain = bool(data.survey_responses) and all(
            s.get("generation_mode") == "rules_domain" for s in data.survey_responses
        )
        gen_mode = "llm_agent" if has_llm_agent else ("rules_domain" if has_rules_domain else "heuristic")
        models_used = sorted({
            str(s.get("resolved_model") or s.get("model_name") or "").strip()
            for s in data.survey_responses
            if str(s.get("resolved_model") or s.get("model_name") or "").strip()
            and str(s.get("resolved_model") or s.get("model_name") or "").strip().lower() != "none"
        })
        llm_verified_records = sum(
            1
            for s in data.survey_responses
            if s.get("generation_mode") == "llm_agent"
            and bool(str(s.get("prompt_hash") or "").strip())
            and bool(str(s.get("resolved_model") or s.get("model_name") or "").strip())
            and str(s.get("resolved_model") or s.get("model_name") or "").strip().lower() != "none"
        )
        prompt_hashes_present = bool(data.survey_responses) and llm_verified_records == len(data.survey_responses)

        total_sr = len(data.survey_responses)
        mode_counts: Dict[str, int] = {}
        city_comp: Dict[str, int] = {}
        stratum_comp: Dict[str, int] = {}
        seeds_used: List[int] = []
        for sr in data.survey_responses:
            m_key = str(sr.get("generation_mode") or "heuristic").strip() or "heuristic"
            mode_counts[m_key] = mode_counts.get(m_key, 0) + 1
            cname = str(sr.get("city_name") or "Desconocida")
            city_comp[cname] = city_comp.get(cname, 0) + 1
            stcode = str(sr.get("stratum_code") or "N/D")
            stratum_comp[stcode] = stratum_comp.get(stcode, 0) + 1
            if sr.get("seed_used") is not None:
                try:
                    seeds_used.append(int(sr["seed_used"]))
                except (TypeError, ValueError):
                    pass

        mode_breakdown = {
            m: {
                "count": cnt,
                "pct": round(100.0 * cnt / total_sr, 2) if total_sr > 0 else 0.0,
            }
            for m, cnt in sorted(mode_counts.items())
        }
        requested_mode = str((study_ctx or {}).get("survey_mode") or "unknown").strip()
        llm_cnt = mode_counts.get("llm_agent", 0)
        if requested_mode == "llm_agent":
            if total_sr == 0 or llm_cnt == 0:
                llm_run_status = "FALLIDO_FALLBACK"
            elif llm_cnt < total_sr:
                llm_run_status = "PARCIAL"
            else:
                llm_run_status = "COMPLETO"
        else:
            llm_run_status = "NO_APLICA"

        run_reproducibility_snapshot = {
            "seed": (study_ctx or {}).get("simulation_seed") or (min(seeds_used) if seeds_used else None),
            "monte_carlo_seed": (finance_out.get("monte_carlo") or {}).get("seed"),
            "requested_mode": requested_mode,
            "llm_run_status": llm_run_status,
            "pinned_provider": (study_ctx or {}).get("pinned_provider"),
            "pinned_model": (study_ctx or {}).get("pinned_model"),
            "resolved_models": models_used or ["none"],
            "price_ladder_cop": (study_ctx or {}).get("price_ladder_cop") or [],
            "unit_var_cost_cop": (study_ctx or {}).get("unit_var_cost_cop"),
            "monthly_opex_cop": (study_ctx or {}).get("monthly_opex_cop"),
            "sample_size": total_sr,
            "city_composition": city_comp,
            "stratum_composition": stratum_comp,
        }

        audit_dict = data.audit.to_dict()
        audit_dict["generation_mode"] = gen_mode
        audit_dict["requested_mode"] = requested_mode
        audit_dict["llm_run_status"] = llm_run_status
        audit_dict["mode_breakdown"] = mode_breakdown
        audit_dict["models_used"] = models_used or ["none"]
        audit_dict["prompt_hashes_present"] = prompt_hashes_present
        audit_dict["llm_verified_records"] = llm_verified_records
        audit_dict["run_reproducibility_snapshot"] = run_reproducibility_snapshot

        core_payload = {
            "simulation_id": simulation_id,
            "country_code": country_code,
            "generation_mode": gen_mode,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "data_audit": audit_dict,
            "weighting_and_stats": stats_out,
            "cx_and_polarization": cx_out,
            "pricing_econometrics": pricing_out,
            "funnel_and_cdj": funnel_out,
            "funnel_finance": finance_out,
            "qualitative_coding": qual_out,
            "secondary_research": secondary_out,
            "study_context": study_ctx or {},
            "charts_spec": charts_spec,
            "tables": {
                "projection_24m_monthly": finance_out["projection_24m"]["monthly_m1_m12"],
                "projection_24m_quarterly": finance_out["projection_24m"]["quarterly_m13_m24"],
                "codebook": qual_out["codebook"],
            },
            "warnings": warnings,
            "chapter_slices": chapter_slices,
        }

        hash_payload = _strip_volatile_fields(core_payload)
        canonical_bytes = json.dumps(hash_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        core_payload["sha256_hash"] = hashlib.sha256(canonical_bytes).hexdigest()

        if write_file:
            out_path = sim_dir / "analytics_bundle.json"
            out_path.write_text(json.dumps(core_payload, ensure_ascii=False, indent=2), encoding="utf-8")

        return core_payload

    @staticmethod
    def _build_echarts_specs(
        pricing: Dict[str, Any],
        funnel: Dict[str, Any],
        finance: Dict[str, Any],
        qual: Dict[str, Any],
        study_ctx: Optional[Dict[str, Any]] = None,
        cx: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        vw = pricing.get("van_westendorp") or {}
        gg = pricing.get("gabor_granger") or {}
        dofa_seed = (study_ctx or {}).get("dofa_seed") or {}
        nps_val = float(((cx or {}).get("nps") or {}).get("nps", 0.0))
        conv_pct = float(funnel.get("overall_awareness_to_adoption") or 0.25) * 100.0
        return {
            "van_westendorp": {
                "title": "Sensibilidad de Precios Van Westendorp (COP)",
                "prices": (vw.get("curves") or {}).get("prices", []),
                "series": vw.get("curves", {}),
                "markers": {"pmc": vw.get("pmc"), "opp": vw.get("opp"), "idp": vw.get("idp"), "pme": vw.get("pme")},
            },
            "gabor_granger": {
                "title": "Curva de Demanda e Ingreso Gabor-Granger (COP)",
                "points": gg.get("points", []),
                "optimal_price": gg.get("optimal_price"),
            },
            "funnel": {
                "title": "Embudo de Conversión 5 Etapas",
                "stages": funnel.get("funnel_stages", []),
            },
            "projection_24m": {
                "title": "Proyección Financiera 24 Meses (Escenario Base)",
                "monthly": finance["projection_24m"]["monthly_m1_m12"],
                "quarterly": finance["projection_24m"]["quarterly_m13_m24"],
            },
            "codebook_distribution": {
                "title": f"Frecuencia de Objeciones y Drivers ({qual.get('corpus_coverage_pct', 0.0)}% del Corpus)",
                "items": [{"name": c["label"], "value": c["mentions"]} for c in qual.get("codebook", [])],
            },
            "dofa_matrix": {
                "title": "Matriz DOFA Cuantificada",
                "scores": {
                    "fortalezas": int(min(95, max(35, 55 + conv_pct * 0.6))),
                    "oportunidades": int(min(95, max(40, 62 + (15 if gg.get("optimal_price") else 0)))),
                    "debilidades": int(min(95, max(25, 50 - nps_val * 0.25))),
                    "amenazas": int(min(95, max(30, 58 - nps_val * 0.15))),
                },
                "items": {
                    "fortalezas": dofa_seed.get("fortalezas") or ["Propuesta de valor diferenciada"],
                    "oportunidades": dofa_seed.get("oportunidades") or ["Adopción digital en Colombia"],
                    "debilidades": dofa_seed.get("debilidades") or ["Fricción inicial de confianza"],
                    "amenazas": dofa_seed.get("amenazas") or ["Alternativas tradicionales sin costo"],
                },
            },
        }
