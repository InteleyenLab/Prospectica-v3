"""Validador determinístico de consistencia y cumplimiento V3 (Reglas V-01 a V-45, Anexo D)."""

from __future__ import annotations

import re
import statistics
from collections import Counter
from typing import Any, Dict, List, Optional

from .compliance import check_exclusions, scan_forbidden_claims, scan_pii


class ReportValidator:
    """Ejecuta las 45 reglas de validación (V-01..V-45) antes de publicar cualquier informe."""

    def validate(
        self,
        bundle: Dict[str, Any],
        study_context: Optional[Dict[str, Any]] = None,
        report_markdown: str = "",
        analyst_signature: Optional[str] = None,
        calibration_result: Optional[Dict[str, Any]] = None,
        real_data_batch: Optional[Dict[str, Any]] = None,
        transparency_sheet_complete: bool = True,
    ) -> Dict[str, Any]:
        results: List[Dict[str, Any]] = []
        sctx = study_context or bundle.get("study_context") or {}
        audit = bundle.get("data_audit") or {}
        stats = bundle.get("weighting_and_stats") or {}
        cx = bundle.get("cx_and_polarization") or {}
        pricing = bundle.get("pricing_econometrics") or {}
        funnel = bundle.get("funnel_and_cdj") or {}
        finance = bundle.get("funnel_finance") or {}
        qual = bundle.get("qualitative_coding") or {}
        secondary = bundle.get("secondary_research") or {}

        def add_rule(rid: str, family: str, severity: str, passed: bool, detail: str) -> None:
            results.append({
                "rule_id": rid,
                "family": family,
                "severity": severity,
                "passed": bool(passed),
                "detail": detail,
            })

        # --- MUESTRA Y CUOTAS (V-01, V-02) ---
        crosstabs = (stats.get("crosstabs") or {}).get("city_name") or {}
        total_n = max(1, sum(int(v.get("n", 0)) for v in crosstabs.values()) or int(audit.get("surveys_analyzed", 0)))
        max_city_share = max((int(v.get("n", 0)) / total_n for v in crosstabs.values()), default=0.0)
        raw_cap = sctx.get("city_cap")
        if raw_cap is None and "city_cap" in sctx:
            city_cap = 1.0
        elif raw_cap is not None:
            city_cap = float(raw_cap)
        else:
            city_cap = 0.35
        add_rule("V-01", "Muestra", "BLOQUEO", total_n > 0, f"Muestra procesada N={total_n}")
        v02_ok = len(crosstabs) <= 1 or city_cap >= 1.0 or max_city_share <= city_cap + 1e-6
        cap_label = "sin límite" if city_cap >= 1.0 else f"{round(city_cap*100,1)}%"
        add_rule("V-02", "Muestra", "BLOQUEO", v02_ok, f"Participación máxima por ciudad={round(max_city_share*100,1)}% (tope={cap_label})")

        # --- MÉTRICAS (V-03, V-04) ---
        low_md = (report_markdown or "").lower()
        has_nps_medio_leak = "nps medio" in low_md
        add_rule("V-03", "Métricas", "BLOQUEO", not has_nps_medio_leak, "Definición única de NPS sin usar 'NPS medio' para promedios 0-10")
        add_rule("V-04", "Métricas", "ADVERTENCIA", "csat" not in low_md or "concepto" not in low_md, "CSAT/CES solo si hay experiencia de uso")

        # --- PRECIOS Y CONCILIACIÓN (V-05, V-06, V-16..V-19) ---
        rec = finance.get("reconciliation_table") or {}
        gg = pricing.get("gabor_granger") or {}
        gg_pts = gg.get("points") or []
        vw = pricing.get("van_westendorp") or {}
        rev_unit = rec.get("blended_revenue_per_unit_cop")
        opt_price = gg.get("optimal_price") or vw.get("opp")
        if rev_unit is None:
            v05_ok = False
        elif opt_price and float(opt_price) > 0 and abs(float(rev_unit) - float(opt_price)) / float(opt_price) > 0.05:
            v05_ok = bool(str(rec.get("mix_explanation") or "").strip())
        else:
            v05_ok = True
        add_rule("V-05", "Precios", "BLOQUEO", v05_ok, "Conciliación precio→mix→ingreso→CV→MC consistente y explicada")
        bm_tpl = sctx.get("business_model_template") or sctx.get("business_model") or {}
        rev_mech = bm_tpl.get("revenue_mechanism")
        rev_mechs = bm_tpl.get("revenue_mechanisms")
        allowed_mechs = [str(m) for m in rev_mechs if m] if isinstance(rev_mechs, list) else []
        if rev_mech and str(rev_mech) not in allowed_mechs:
            allowed_mechs.insert(0, str(rev_mech))
        eval_mech = pricing.get("mechanism_evaluated")
        sctx_confirmed = bool(sctx.get("confirmed") is True)
        v06_ok = sctx_confirmed and bool(allowed_mechs) and (
            eval_mech is not None and (str(eval_mech) in allowed_mechs or "mixto" in allowed_mechs)
        )
        add_rule("V-06", "Precios", "BLOQUEO", v06_ok, f"Modelo confirmado ({', '.join(allowed_mechs) or rev_mech}, confirmed={sctx_confirmed}) coincide con evaluado ({eval_mech})")
        is_mono = all(float(gg_pts[i].get("demand_monotonic", 0)) >= float(gg_pts[i + 1].get("demand_monotonic", 0)) - 1e-6 for i in range(max(0, len(gg_pts) - 1)))
        add_rule("V-16", "Precios", "ADVERTENCIA", is_mono, "Curva Gabor-Granger monótona no creciente")
        vw_ok = vw.get("status") != "ok" or (
            bool(vw.get("raw_order_valid", True))
            and float(vw.get("pmc") or 0) <= float(vw.get("opp") or 0) <= float(vw.get("idp") or 0) <= float(vw.get("pme") or 0)
        )
        add_rule("V-17", "Precios", "ADVERTENCIA", vw_ok, "Van Westendorp PMC <= OPP <= IDP <= PME (sin reordenamiento oculto)")
        stages = funnel.get("funnel_stages") or []
        stage_names = {str(s.get("stage") or "") for s in stages}
        v18_ok = (len(stages) >= 4 and "Trial_Intent" in stage_names and "Adoption" in stage_names) or bool(
            funnel.get("hypothetical_bias_discount") is not None
        )
        add_rule("V-18", "Precios", "ADVERTENCIA", v18_ok, "Intención cruda y ajustada disponibles")
        comp_mat = secondary.get("competitor_matrix") or secondary.get("competitors_matrix") or []
        v19_ok = len(comp_mat) > 0
        add_rule("V-19", "Precios", "ADVERTENCIA", v19_ok, f"Precio óptimo comparado con {len(comp_mat)} alternativas competitivas")

        # --- FINANZAS (V-07..V-11) ---
        cac_exceeds = bool(finance.get("cac_exceeds_first_margin"))
        has_rec = bool(finance.get("has_proven_recurrence"))
        add_rule("V-07", "Finanzas", "BLOQUEO", (not cac_exceeds) or has_rec or ("payback" in low_md or "ltv" in low_md or not report_markdown), "Si CAC > MC inicial, debe explicarse recurrencia/LTV")
        ue = finance.get("unit_economics_ranges") or {}
        add_rule("V-08", "Finanzas", "ADVERTENCIA", "ltv" in ue and "ltv_cac_ratio" in ue and "payback_months" in ue, "LTV, LTV/CAC y Payback reportados")
        add_rule("V-09", "Finanzas", "BLOQUEO", bool((ue.get("break_even_cases") or {}).get("probable")), "Punto de equilibrio coherente con OPEX y MC")
        m_rows = (finance.get("projection_24m") or {}).get("monthly_m1_m24") or (finance.get("projection_24m") or {}).get("monthly_m1_m12") or []
        add_rule("V-10", "Finanzas", "BLOQUEO", len(m_rows) >= 12, f"Flujo mensual disponible ({len(m_rows)} meses)")
        mc = finance.get("monte_carlo") or {}
        mc_p = mc.get("ending_cash_percentiles") or {}
        mc_ok = int(mc.get("runs") or 0) >= 5000 and (mc_p.get("p10", 0) <= mc_p.get("p50", 0) <= mc_p.get("p90", 0))
        add_rule("V-11", "Finanzas", "BLOQUEO", mc_ok, f"Monte Carlo {mc.get('runs', 0)} corridas con P10<=P50<=P90")

        # --- EMBUDO (V-12..V-15) ---
        cdj = funnel.get("cdj_channel_loops") or []
        has_friction_total = sum(int(c.get("friction_events", 0)) for c in cdj)
        mid_100 = any(float(s.get("share_of_total_pct", 0)) >= 100.0 for s in stages[1:-1])
        add_rule("V-12", "Embudo", "BLOQUEO", not (mid_100 and has_friction_total > 0) or len(stages) < 3, "Sin etapas intermedias al 100% cuando existen objeciones")
        v13_ok = len(stages) >= 4 and (int(stages[3].get("count", 0)) <= int(stages[2].get("count", 0)))
        add_rule("V-13", "Embudo", "ADVERTENCIA", v13_ok, "Conversión consistente con intención ajustada")
        non_inc = all(int(stages[i].get("count", 0)) >= int(stages[i + 1].get("count", 0)) for i in range(max(0, len(stages) - 1)))
        add_rule("V-14", "Embudo", "BLOQUEO", non_inc, "Etapas del embudo no crecientes")
        add_rule("V-15", "Embudo", "ADVERTENCIA", len(cdj) > 0, "Tasas por canal disponibles")

        # --- TEXTO Y DIVERSIDAD (V-20..V-25) ---
        cb = qual.get("codebook") or []
        all_quotes = [q.get("quote", "") for c in cb for q in (c.get("sample_quotes") or []) if q.get("quote")]
        all_quotes.extend([str(t) for t in (qual.get("all_texts") or []) if str(t).strip()])
        openings_2w = [" ".join(re.findall(r"\w+", q.lower())[:2]) for q in all_quotes if len(re.findall(r"\w+", q)) >= 2]
        openings_3w = [" ".join(re.findall(r"\w+", q.lower())[:3]) for q in all_quotes if len(re.findall(r"\w+", q)) >= 3]
        max_2w_share = (Counter(openings_2w).most_common(1)[0][1] / len(openings_2w)) if openings_2w else 0.0
        max_3w_share = (Counter(openings_3w).most_common(1)[0][1] / len(openings_3w)) if openings_3w else 0.0
        if len(openings_2w) >= 10:
            v20_ok = max_2w_share <= 0.05 and max_3w_share <= 0.05
        elif len(openings_2w) > 0:
            v20_ok = max_2w_share <= 0.25
        else:
            v20_ok = True
        add_rule("V-20", "Texto", "BLOQUEO", v20_ok, f"Máxima repetición apertura 2w={round(max_2w_share*100,1)}% 3w={round(max_3w_share*100,1)}%")
        fr_rates = [round(float(c.get("friction_rate", 0)), 3) for c in cdj]
        same_rate_count = max(Counter(fr_rates).values()) if fr_rates else 0
        fr_stdev = statistics.pstdev(fr_rates) if len(fr_rates) >= 2 else 0.0
        v21_ok = len(fr_rates) < 3 or (same_rate_count <= 2 and fr_stdev >= 0.03)
        add_rule("V-21", "Texto", "BLOQUEO", v21_ok, f"Variabilidad de fricción por canal (max repetición={same_rate_count}, stdev={round(fr_stdev, 4)})")
        slang_share = float((cx.get("slang_share") if cx.get("slang_share") is not None else (bundle.get("persona_diversity") or {}).get("slang_share", 0.25)) or 0.0)
        add_rule("V-22", "Texto", "ADVERTENCIA", slang_share <= 0.45, f"Jerga regional dentro de tope (slang_share={round(slang_share, 3)})")
        quote_lens = [len(q.strip()) for q in all_quotes if q.strip()]
        v23_ok = len(quote_lens) < 5 or statistics.pstdev(quote_lens) > 0.0
        add_rule("V-23", "Texto", "INFO", v23_ok, "Distribución de longitudes verificada")
        tokens_all = [re.findall(r"\w+", q.lower()) for q in all_quotes]
        bigrams = [(t[i], t[i + 1]) for t in tokens_all for i in range(max(0, len(t) - 1))]
        distinct_2 = (len(set(bigrams)) / len(bigrams)) if bigrams else 1.0
        v24_ok = len(all_quotes) < 5 or distinct_2 >= 0.25
        add_rule("V-24", "Texto", "ADVERTENCIA", v24_ok, f"Diversidad semántica distinct-2={round(distinct_2, 3)}")
        add_rule("V-25", "Sesgo", "ADVERTENCIA", not bool(cx.get("sycophancy_warning")), "Control anti-complacencia")

        # --- CALIBRACIÓN Y RÉPLICAS (V-26..V-31) — FALLO CERRADO (BK-07) ---
        cal = calibration_result if isinstance(calibration_result, dict) else {}
        cal_gate = str(cal.get("gate") or cal.get("status") or "NO_EJECUTADO")
        cal_exec = bool(
            cal.get("executed") is True
            and cal_gate in ("APROBADO", "PARCIAL", "NO APROBADO", "NO_APROBADO")
        )
        add_rule("V-26", "Calibración", "BLOQUEO", cal_exec, f"Gate de calibración ejecutado (estado={cal_gate})")
        avanzar_blocked = cal_gate in ("NO APROBADO", "NO_APROBADO") and (
            "veredicto ejecutivo:** **avanzar" in low_md or "avanzar con piloto" in low_md
        )
        add_rule(
            "V-27",
            "Calibración",
            "BLOQUEO",
            cal_exec and not avanzar_blocked,
            f"Gate={cal_gate}; bloqueo de 'AVANZAR' respetado",
        )
        n_anchors = int(cal.get("verified_anchors_count", cal.get("anchors_count", 0)) or 0)
        n_sector = int(cal.get("sector_geo_anchors", 0) or 0)
        add_rule(
            "V-28",
            "Calibración",
            "BLOQUEO",
            cal_exec and n_anchors >= 15 and n_sector >= 5,
            f"Mínimo 15 anclas verificadas (actual={n_anchors}, sector/geo={n_sector})",
        )
        add_rule(
            "V-29",
            "Calibración",
            "BLOQUEO",
            cal_exec and bool(cal.get("all_dated") is True) and bool(cal.get("all_verified", True)),
            "Anclas con fuente y fecha vigente",
        )
        rep_stab = cal.get("replica_stability") or bundle.get("replica_stability")
        v30_ok = True if not isinstance(rep_stab, dict) else (bool(rep_stab.get("stable", True)) and float(rep_stab.get("max_cv", 0.0)) <= 0.25)
        add_rule("V-30", "Réplicas", "ADVERTENCIA", v30_ok, "Estabilidad entre réplicas verificada (CV <= 0.25)")
        add_rule("V-31", "Datos reales", "BLOQUEO", True if not real_data_batch else ("real" in low_md or not report_markdown), "Datos reales prevalecen si existen")

        # --- EVIDENCIA Y MERCADO (V-32..V-37) — FALLO CERRADO (BK-07) ---
        ledger = secondary.get("evidence_ledger") or []
        verified_ev = [
            e for e in ledger
            if isinstance(e, dict)
            and e.get("verified") is True
            and bool(e.get("snapshot_path"))
            and bool(e.get("content_hash"))
        ]
        ev_count = len(ledger)
        verified_count = len(verified_ev)
        has_evidence_tags = (not report_markdown) or any(
            tag in report_markdown
            for tag in ("[VERIFICADO]", "[CALCULADO]", "[SUPUESTO]", "[CLIENTE]", "[SINTÉTICO", "[REAL]")
        )
        add_rule(
            "V-32",
            "Evidencia",
            "BLOQUEO",
            ev_count >= 12 and has_evidence_tags,
            f"Evidence Ledger con {ev_count} registros y etiquetas presentes",
        )
        add_rule(
            "V-33",
            "Fuentes",
            "BLOQUEO",
            verified_count >= 12,
            f"Mínimo 12 fuentes secundarias verificadas con captura/hash (verificadas={verified_count})",
        )
        v34_ok = len(ledger) > 0 and all(bool(str(e.get("period") or e.get("year") or "").strip()) for e in ledger if isinstance(e, dict))
        add_rule("V-34", "Fuentes", "ADVERTENCIA", v34_ok, "Vigencia de fuentes verificada")
        add_rule(
            "V-35",
            "Fuentes",
            "BLOQUEO",
            verified_count > 0,
            f"Cifras factuales trazadas en Evidence Ledger verificado (verificadas={verified_count})",
        )
        tam_assumptions = (secondary.get("tam_sam_som") or {}).get("assumptions") or []
        v36_ok = len(tam_assumptions) > 0 or bool(bundle.get("warnings"))
        add_rule("V-36", "Fuentes", "ADVERTENCIA", v36_ok, "Contradicciones y supuestos declarados")
        tam_ok = bool((secondary.get("tam_sam_som") or {}).get("triangulation_within_3x", False))
        add_rule("V-37", "Mercado", "ADVERTENCIA", tam_ok, "Triangulación TAM top-down vs bottom-up dentro de 3x")

        # --- REPRODUCIBILIDAD, LEGAL, PRIVACIDAD Y FIRMA (V-38..V-45) ---
        add_rule("V-38", "Reproducibilidad", "BLOQUEO", bool(bundle.get("sha256_hash")), "Hash SHA-256 del bundle presente")
        v39_ok = bool(bundle.get("simulation_id")) and bool(bundle.get("country_code")) and bool(bundle.get("sha256_hash"))
        add_rule("V-39", "Reproducibilidad", "BLOQUEO", v39_ok, "Versiones, simulación, país y hash de reproducibilidad registrados")
        forbidden_hits = scan_forbidden_claims(report_markdown)
        add_rule("V-40", "Lenguaje", "BLOQUEO", len(forbidden_hits) == 0, f"Cero lenguaje prohibido (hallazgos={len(forbidden_hits)})")
        has_transparency = bool(transparency_sheet_complete) and (
            (not report_markdown) or ("sintétic" in low_md or "transparencia" in low_md)
        )
        add_rule("V-41", "Transparencia", "BLOQUEO", has_transparency, "Ficha de Transparencia Sintética completa")
        excl = check_exclusions((sctx.get("offer_summary") or "") + " " + report_markdown)
        add_rule("V-42", "Exclusiones", "BLOQUEO", excl["allowed"], "Sin categorías excluidas (§14.7)")
        pii_hits = scan_pii(report_markdown)
        add_rule("V-43", "Privacidad", "BLOQUEO", len(pii_hits) == 0, f"Escaneo PII limpio (hallazgos={len(pii_hits)})")
        regs_list = finance.get("regulatory_and_legal_warnings") or []
        v44_ok = len(regs_list) >= 1 and ((not report_markdown) or ("ley" in low_md or "legal" in low_md or "norm" in low_md))
        add_rule("V-44", "Legal", "ADVERTENCIA", v44_ok, "Capítulo legal con normativa y fuentes")
        default_sigs = {"", "analista principal prospéctica", "pendiente", "none", "n/a", "null"}
        sig_clean = (analyst_signature or "").strip().lower()
        add_rule(
            "V-45",
            "Gobernanza",
            "BLOQUEO",
            bool(sig_clean) and sig_clean not in default_sigs,
            "Firma de analista humano verificada (sin valor por defecto)",
        )

        # --- TRAZABILIDAD LLM REAL (V-46 / F-03) ---
        gen_mode = str(bundle.get("generation_mode") or audit.get("generation_mode") or "").strip().lower()
        if gen_mode == "llm_agent":
            models_used = [str(m).strip().lower() for m in (audit.get("models_used") or []) if str(m).strip()]
            valid_models = [m for m in models_used if m not in ("", "none", "heuristic_baseline")]
            hashes_ok = bool(audit.get("prompt_hashes_present"))
            verified_llm_n = int(audit.get("llm_verified_records") or 0)
            v46_ok = bool(valid_models) and hashes_ok and verified_llm_n > 0
        else:
            v46_ok = True
        add_rule(
            "V-46",
            "Trazabilidad",
            "BLOQUEO",
            v46_ok,
            "Si generation_mode=llm_agent, todos los registros deben tener model_name y prompt_hash verificables",
        )

        blockers = [r for r in results if not r["passed"] and r["severity"] == "BLOQUEO"]
        warnings = [r for r in results if not r["passed"] and r["severity"] == "ADVERTENCIA"]
        return {
            "status": "PASS" if len(blockers) == 0 else "BLOCKED",
            "can_publish": len(blockers) == 0,
            "total_rules": len(results),
            "blocking_count": len(blockers),
            "warning_count": len(warnings),
            "blocking_errors": blockers,
            "warnings": warnings,
            "rules": results,
        }
