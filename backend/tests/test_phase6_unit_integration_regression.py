"""Fase 6 — Pruebas unitarias (finanzas y estadística), integración E2E SQLite->PDF y regresión hermética COFRE."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import fitz
import numpy as np
import pytest

from app.channels.adapters._helpers import build_event
from app.channels.persistence import ChannelSQLiteStore
from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.data_loader import DataLoader
from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.analytics.weighting_and_stats import (
    anova_or_kruskal,
    chi2_or_fisher,
    compute_raking_weights,
    welch_t_and_cohen_d,
    wilson_ci_95,
)
from app.services.report_builder_v3 import ReportBuilderV3, _resolve_git_commit
from app.services.report_exporters import export_pdf
from app.services.validators import ReportValidator


# ===========================================================================
# 1. Pruebas unitarias estadísticas (weighting_and_stats)
# ===========================================================================


def test_unit_wilson_ci_95_boundaries_and_monotonicity() -> None:
    assert wilson_ci_95(0, 0) == (0.0, 0.0)
    lo0, hi0 = wilson_ci_95(0, 50)
    assert lo0 == pytest.approx(0.0, abs=1e-12)
    assert 0.0 < hi0 < 0.15

    lo_full, hi_full = wilson_ci_95(50, 50)
    assert 0.85 < lo_full < 1.0
    assert hi_full == 1.0

    lo_mid, hi_mid = wilson_ci_95(25, 50)
    assert 0.0 <= lo_mid < 0.5 < hi_mid <= 1.0

    # Mayor tamaño muestral estrecha el intervalo
    lo_n200, hi_n200 = wilson_ci_95(100, 200)
    assert (hi_n200 - lo_n200) < (hi_mid - lo_mid)


def test_unit_raking_weights_bounded_and_normalized() -> None:
    empty = compute_raking_weights([], {"E2": 0.4, "E3": 0.4})
    assert len(empty) == 0

    strata = ["E2"] * 8 + ["E3"] * 10 + ["E4"] * 2
    targets = {"E2": 0.30, "E3": 0.50, "E4": 0.20}
    weights = compute_raking_weights(strata, targets, lower_bound=0.3, upper_bound=3.0)
    assert len(weights) == len(strata)
    assert float(np.min(weights)) >= 0.3
    assert float(np.max(weights)) <= 3.0
    assert float(np.mean(weights)) == pytest.approx(1.0, abs=0.15)


def test_unit_hypothesis_tests_chi2_fisher_welch_and_anova() -> None:
    # Tabla vacía -> insufficient_data
    empty_res = chi2_or_fisher([])
    assert empty_res["test_used"] == "insufficient_data"

    # Celdas esperadas < 5 -> Fisher exact
    small_table = [[1, 4], [5, 1]]
    fisher_res = chi2_or_fisher(small_table)
    assert fisher_res["test_used"] == "fisher_exact"
    assert 0.0 <= fisher_res["p_value"] <= 1.0

    # Tabla grande -> Chi2
    large_table = [[40, 10], [15, 35]]
    chi_res = chi2_or_fisher(large_table)
    assert chi_res["test_used"] == "chi2"
    assert chi_res["p_value"] < 0.01
    assert chi_res["cramers_v"] > 0.3

    # Welch t-test bloquea n < 15 y calcula en n >= 15
    blocked_t = welch_t_and_cohen_d([1.0, 2.0, 3.0], [4.0, 5.0, 6.0])
    assert blocked_t["parametric_blocked"] is True
    assert blocked_t["t_statistic"] is None

    rng = np.random.default_rng(7)
    ga = rng.normal(3.0, 0.5, size=20).tolist()
    gb = rng.normal(6.5, 0.5, size=20).tolist()
    ok_t = welch_t_and_cohen_d(ga, gb)
    assert ok_t["parametric_blocked"] is False
    assert ok_t["p_value"] < 0.001
    assert ok_t["cohens_d"] < -1.0

    # ANOVA bloquea subgrupos pequeños y corre cuando n >= 15
    blocked_anova = anova_or_kruskal({"E2": [1.0] * 10, "E3": [2.0] * 20})
    assert blocked_anova["parametric_blocked"] is True

    gc = rng.normal(8.0, 0.5, size=20).tolist()
    ok_anova = anova_or_kruskal({"E2": ga, "E3": gb, "E4": gc})
    assert ok_anova["parametric_blocked"] is False
    assert ok_anova["recommended_test"] in ("anova_oneway", "kruskal_wallis")
    assert 0.0 < ok_anova["eta_squared"] <= 1.0


# ===========================================================================
# 2. Pruebas unitarias financieras (FunnelFinanceEngine)
# ===========================================================================


def test_unit_funnel_finance_coherence_percentiles_and_sensitivity() -> None:
    study_context = {
        "project_name": "Servicio Validado SAS",
        "monthly_opex_cop": 3_500_000.0,
        "unit_var_cost_cop": 12_000.0,
        "business_model_template": {
            "fixed_monthly_opex_cop": 3_500_000.0,
            "monthly_churn": 0.06,
            "conversion_rate": 0.14,
            "attach_rate": 0.25,
        },
    }
    res = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=120_000.0,
        conversion_rate_probable=0.14,
        fixed_monthly_opex_cop=3_500_000.0,
        unit_label="suscripciones/mes",
        unit_var_cost_cop=12_000.0,
        upsell_offer={"price_cop": 220_000.0},
        monte_carlo_seed=99,
        study_context=study_context,
        price_source="observed_simulation",
        conversion_source="observed_simulation",
    )

    mc = res["monte_carlo"]
    cash_p = mc["ending_cash_percentiles"]
    rev_p = mc["revenue_24m_percentiles"]
    assert cash_p["p10"] <= cash_p["p50"] <= cash_p["p90"]
    assert rev_p["p10"] <= rev_p["p50"] <= rev_p["p90"]
    assert mc["prob_negative_cash"] == mc["prob_negative_ending_cash"]

    sc_map = {s["scenario"]: s for s in res["scenarios"]}
    assert sc_map["conservador"]["ending_cumulative_cash"] <= sc_map["base"]["ending_cumulative_cash"]
    assert sc_map["base"]["ending_cumulative_cash"] <= sc_map["optimista"]["ending_cumulative_cash"]
    assert sc_map["conservador"]["ending_cumulative_cash"] == pytest.approx(cash_p["p10"], rel=0.02)
    assert sc_map["base"]["ending_cumulative_cash"] == pytest.approx(cash_p["p50"], rel=0.02)
    assert sc_map["optimista"]["ending_cumulative_cash"] == pytest.approx(cash_p["p90"], rel=0.02)

    m24_row = res["projection_24m"]["monthly_m1_m24"][-1]
    assert m24_row["cumulative_cash"] == pytest.approx(sc_map["base"]["ending_cumulative_cash"], abs=0.01)

    # Bloques separados y definiciones explícitas
    assert res["cac_and_margin"]["payback_unit"] == "meses"
    assert res["monthly_operating_flow_summary"]["unit"] == "COP/mes"
    assert res["cumulative_cash_summary"]["m24_cash_cop"] == pytest.approx(sc_map["base"]["ending_cumulative_cash"], abs=0.01)
    be_sum = res["break_even_summary"]
    assert "monthly_operating_break_even_month" in be_sum
    assert "cumulative_cash_break_even_month" in be_sum

    # Procedencia clasificada sin etiquetas faltantes
    prov_by_param = {p["parameter"]: p["source_type"] for p in res["assumptions_provenance"]}
    assert prov_by_param["precio_principal_cop"] == "observed_simulation"
    assert prov_by_param["opex_fijo_mensual_cop"] == "user_input"
    assert prov_by_param["cpl_referencia_cop"] == "model_default"

    # Sensibilidad determinística estrictamente peor que el caso base cuando hay shocks negativos
    base_cash = sc_map["base"]["ending_cumulative_cash"]
    for shock in res["sensitivity_analysis"]:
        assert shock["estimated_24m_cash"] < base_cash


# ===========================================================================
# 3. Prueba de integración E2E: SQLite -> DataLoader -> Bundle -> Report -> PDF
# ===========================================================================


def _build_synthetic_survey_rows(simulation_id: str, n_completed: int = 18) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    cities = [("11001", "Bogotá D.C.", "Andina Centro"), ("05001", "Medellín", "Antioquia"), ("76001", "Santiago de Cali", "Pacífico")]
    strata = [("E2", 2), ("E3", 3), ("E4", 4)]
    openers = [
        "Desde mi experiencia comprando en línea,",
        "En mi caso el mayor freno es la garantía,",
        "Cuando comparo alternativas de pago locales,",
        "Para negocios pequeños en mi barrio,",
        "Si el cobro incluye soporte rápido,",
        "Normalmente prefiero confirmar antes de pagar,",
    ]
    for i in range(n_completed):
        city_div, city_name, region = cities[i % len(cities)]
        stratum, wtier = strata[i % len(strata)]
        rows.append(
            {
                "respondent_id": f"resp_ok_{i:03d}",
                "actor_agent_id": i + 1,
                "channel_origin": "structured_survey",
                "status": "completed",
                "city_divipola": city_div,
                "city_name": city_name,
                "region_macro": region,
                "stratum_code": stratum,
                "wealth_tier_norm": wtier,
                "age": 24 + (i % 25),
                "gender": "female" if i % 2 == 0 else "male",
                "dynamic_study_role": "CompradorFrecuente",
                "attitude_segment": "promotor" if i % 3 == 0 else ("esceptico" if i % 3 == 1 else "neutral"),
                "pain_score": 6 + (i % 4),
                "trust_score": 5 + (i % 5),
                "nps_score": 8 if i % 3 == 0 else (4 if i % 3 == 1 else 6),
                "csat_score": 4,
                "ces_score": 3,
                "vw_too_cheap": 12000.0,
                "vw_cheap": 22000.0,
                "vw_expensive": 48000.0,
                "vw_too_expensive": 72000.0,
                "nms_intent_cheap": 4,
                "nms_intent_expensive": 2,
                "gg_grid": {"15000": 0.85, "30000": 0.60, "50000": 0.30},
                "preferred_channel": "whatsapp_1on1",
                "main_objection": "Ninguna" if i % 4 == 0 else "Confianza en entrega",
                "verbatim_response": f"{openers[i % len(openers)]} evaluaría el servicio #{i + 1} si tiene trazabilidad clara.",
                "respondent_weight": 1.0,
                "generation_mode": "rules_domain",
                "awareness": 1,
                "consideration": 1 if i % 5 != 0 else 0,
                "purchase_intent_0_10": 7 if i % 3 == 0 else 4,
                "model_name": None,
                "model_family": None,
                "prompt_hash": None,
                "seed_used": 1000 + i,
                "created_at": "2026-12-01T10:00:00Z",
            }
        )
    # 2 registros no completados para probar conciliación real recibido vs incluido vs excluido
    for j in range(2):
        rows.append(
            {
                "respondent_id": f"resp_ref_{j:03d}",
                "actor_agent_id": 100 + j,
                "channel_origin": "structured_survey",
                "status": "refused",
                "city_divipola": "11001",
                "city_name": "Bogotá D.C.",
                "region_macro": "Andina Centro",
                "stratum_code": "E3",
                "wealth_tier_norm": 3,
                "age": 35,
                "gender": "male",
                "dynamic_study_role": "CompradorFrecuente",
                "attitude_segment": "esceptico",
                "verbatim_response": "",
                "generation_mode": "rules_domain",
                "seed_used": 2000 + j,
                "created_at": "2026-12-01T10:05:00Z",
            }
        )
    return rows


def test_integration_sqlite_to_pdf_reconciliation_and_traceability(tmp_path: Path) -> None:
    sim_id = "sim_phase6_e2e"
    sim_dir = tmp_path / "sim"
    proj_dir = tmp_path / "proj"
    rep_dir = tmp_path / "rep"
    sim_dir.mkdir(parents=True)
    proj_dir.mkdir(parents=True)
    rep_dir.mkdir(parents=True)

    store = ChannelSQLiteStore(sim_dir)
    store.record_survey_responses_bulk(sim_id, _build_synthetic_survey_rows(sim_id, n_completed=18))

    # Eventos en distintos canales y fricciones heterogéneas
    channels = ["whatsapp_1on1", "instagram", "tiktok", "colombian_web", "facebook_groups"]
    for idx in range(15):
        ch = channels[idx % len(channels)]
        actor = {
            "user_id": idx + 1,
            "name": f"Agente_{idx + 1}",
            "city_divipola": "11001",
            "city_name": "Bogotá D.C.",
            "stratum_code": "E3",
            "region_macro": "Andina Centro",
            "attitude_segment": "promotor" if idx % 2 == 0 else "esceptico",
        }
        ev = build_event(
            actor,
            ch,
            round_num=1,
            simulated_hour=10 + (idx % 6),
            action_type="COMMENT",
            content_text=f"Comentario del agente {idx + 1} por canal {ch} sobre precio y servicio.",
            sentiment_override=0.4 if idx % 2 == 0 else -0.3,
            objection_override="Precio" if idx % 3 == 0 else None,
            is_friction_override=(idx % (2 + (idx % 3)) == 0),
        )
        store.record_channel_event(sim_id, ev, write_jsonl=False)

    store.record_whatsapp_session(
        sim_id,
        {
            "session_key": "wa_1",
            "actor_agent_id": 1,
            "actor_name": "Agente_1",
            "city_divipola": "11001",
            "city_name": "Bogotá D.C.",
            "stratum_code": "E3",
            "region_macro": "Andina Centro",
            "round_num": 1,
            "message_role": "user",
            "message_type": "text",
            "content_text": "Necesito confirmar tiempos de entrega antes de pagar.",
            "created_at": "2026-12-01T11:00:00Z",
        },
    )

    (sim_dir / "profiles_enriched.json").write_text(
        json.dumps({"profiles": [{"agent_id": i + 1} for i in range(18)]}),
        encoding="utf-8",
    )
    (proj_dir / "study_context.json").write_text(
        json.dumps(
            {
                "project_id": "proj_phase6_e2e",
                "project_name": "Logística Segura Prueba",
                "project_slug": "logistica_segura_prueba",
                "sector": "logistica_urbana",
                "business_model": "B2C",
                "confirmed": False,
                "geographic_scope": "Colombia",
                "survey_mode": "rules_domain",
                "price_ladder_cop": [15000, 30000, 50000],
                "reference_price_cop": 30000,
                "monthly_opex_cop": 3000000,
                "unit_var_cost_cop": 9000,
                "unit_label": "envíos/mes",
                "value_proposition": "Entregas urbanas aseguradas contra entrega para comercios independientes.",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    loaded = DataLoader().load(sim_id, sim_dir, project_dir=proj_dir)
    assert loaded.audit is not None
    assert loaded.audit.total_surveys_db == 20
    assert loaded.audit.surveys_analyzed == 18
    assert loaded.audit.reconciliation["survey_responses"]["excluded"] == 2

    bundle = AnalyticsBundleBuilder().build(
        simulation_id=sim_id,
        sim_dir=sim_dir,
        project_dir=proj_dir,
        write_file=True,
    )
    qc = bundle["qualitative_coding"]
    assert qc["total_texts_indexed"] + qc["excluded_records"] == qc["reference_total_records"]
    assert 0.0 < qc["corpus_coverage_pct"] < 100.0  # hay 2 encuestas rechazadas excluidas

    out = ReportBuilderV3().build_report(
        report_id="report_phase6_e2e",
        simulation_id=sim_id,
        bundle=bundle,
        study_context=bundle["study_context"],
        output_dir=rep_dir,
    )
    manifest = out["manifest"]
    expected_commit = _resolve_git_commit()
    assert expected_commit and expected_commit != "unknown"
    assert manifest["provenance_metadata"]["git_commit"] == expected_commit
    assert manifest["validation_report"]["can_publish"] is False

    pdf_path = export_pdf(rep_dir, manifest, out["markdown_content"])
    assert pdf_path.name.endswith("_BORRADOR_BLOQUEADO.pdf")
    doc = fitz.open(str(pdf_path))
    try:
        pdf_text = "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()

    assert "BORRADOR BLOQUEADO" in pdf_text
    assert expected_commit in pdf_text
    assert "surveys=18/20" in pdf_text
    assert f"n={bundle['weighting_and_stats']['wilson_high_nps_rate']['n']}" in pdf_text


# ===========================================================================
# 4. Prueba de regresión hermética COFRE (ejecutable en CI sin frozen_runs/)
# ===========================================================================


def test_cofre_hermetic_regression_detects_original_contradictions() -> None:
    fixture_path = Path(__file__).resolve().parent / "fixtures" / "cofre_regression_snapshot.json"
    assert fixture_path.exists(), f"Falta fixture hermético COFRE en {fixture_path}"
    snap = json.loads(fixture_path.read_text(encoding="utf-8"))

    bundle = snap["bundle"]
    sctx = snap["study_context"]
    frozen_excerpt = snap["frozen_pdf_contradiction_excerpt"]

    # Confirmar las contradicciones reales congeladas del paquete original de COFRE
    scen_map = {s["scenario"]: s for s in bundle["funnel_finance"]["scenarios"]}
    assert scen_map["conservador"]["total_revenue_24m"] > scen_map["base"]["total_revenue_24m"], (
        "El fixture COFRE debe conservar evidencia de la ruta paralela contradictoria original en ingresos"
    )
    assert "n=0" in frozen_excerpt

    val = ReportValidator().validate(
        bundle,
        study_context=sctx,
        report_markdown=frozen_excerpt,
    )
    assert val["status"] == "BLOCKED"
    assert val["can_publish"] is False
    failed_rules = {b["rule_id"]: b for b in val["blocking_errors"]}

    # El validador debe bloquear explícitamente todas las contradicciones clave del caso COFRE
    for expected_rule in ("V-06", "V-12", "V-33", "V-35", "V-45", "V-49", "V-51", "V-52"):
        assert expected_rule in failed_rules, f"Faltó regla bloqueante {expected_rule} en regresión COFRE"
        err = failed_rules[expected_rule]
        assert err.get("field") and err.get("expected") and err.get("cause")


def test_api_version_endpoint_resolves_real_git_commit() -> None:
    from app import create_app

    app = create_app()
    client = app.test_client()
    resp = client.get("/api/version")
    assert resp.status_code == 200
    payload = resp.get_json()
    expected_commit = _resolve_git_commit()
    assert expected_commit and expected_commit != "unknown"
    assert payload["git_commit"] == expected_commit
    assert expected_commit in payload["engine_version"] or payload["engine_version"].startswith("v")
