"""Pruebas TDD de Fase 2: coherencia Monte Carlo, escenarios, probabilidad de caja negativa, bloques financieros y procedencia."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.report_builder_v3 import ReportBuilderV3


def test_scenarios_derived_from_exact_monte_carlo_run_no_parallel_drift() -> None:
    res1 = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=45_000.0,
        conversion_rate_probable=0.04,
        fixed_monthly_opex_cop=5_400_000.0,
        monte_carlo_seed=42,
    )
    res2 = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=45_000.0,
        conversion_rate_probable=0.04,
        fixed_monthly_opex_cop=5_400_000.0,
        monte_carlo_seed=42,
    )

    mc = res1["monte_carlo"]
    cash_pct = mc["ending_cash_percentiles"]
    rev_pct = mc["revenue_24m_percentiles"]
    assert cash_pct["p10"] <= cash_pct["p50"] <= cash_pct["p90"]
    assert rev_pct["p10"] <= rev_pct["p50"] <= rev_pct["p90"]

    scen_map = {s["scenario"]: s for s in res1["scenarios"]}
    assert scen_map["conservador"]["percentile"] == 10
    assert scen_map["base"]["percentile"] == 50
    assert scen_map["optimista"]["percentile"] == 90

    for name in ("conservador", "base", "optimista"):
        idx = scen_map[name]["run_index"]
        assert isinstance(idx, int)
        assert 0 <= idx < mc["runs"]

    assert (
        scen_map["conservador"]["ending_cumulative_cash"]
        <= scen_map["base"]["ending_cumulative_cash"]
        <= scen_map["optimista"]["ending_cumulative_cash"]
    )

    m24 = res1["projection_24m"]["monthly_m1_m24"]
    assert len(m24) == 24
    # Cero deriva entre la proyección mensual M1..M24 y el escenario base de Monte Carlo
    assert m24[-1]["cumulative_cash"] == pytest.approx(scen_map["base"]["ending_cumulative_cash"], abs=0.01)
    assert res1["projection_24m"]["base_ending_cumulative_cash"] == pytest.approx(
        scen_map["base"]["ending_cumulative_cash"], abs=0.01
    )
    assert sum(r["revenue"] for r in m24) == pytest.approx(scen_map["base"]["total_revenue_24m"], abs=1.0)
    assert sum(r["cases_a"] for r in m24) == scen_map["base"]["total_cases_a_24m"]

    # Reproducibilidad exacta por semilla
    scen_map2 = {s["scenario"]: s for s in res2["scenarios"]}
    assert scen_map2["base"]["run_index"] == scen_map["base"]["run_index"]
    assert scen_map2["base"]["ending_cumulative_cash"] == scen_map["base"]["ending_cumulative_cash"]
    assert scen_map2["base"]["total_revenue_24m"] == scen_map["base"]["total_revenue_24m"]


def test_prob_negative_cash_matches_percentiles_and_report(tmp_path: Path) -> None:
    # Caso deficitario (P90 < 0 -> prob_negative == 1.0)
    neg_fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=15_000.0,
        conversion_rate_probable=0.03,
        fixed_monthly_opex_cop=12_000_000.0,
        monte_carlo_seed=42,
    )
    neg_mc = neg_fin["monte_carlo"]
    assert neg_mc["ending_cash_percentiles"]["p90"] < 0
    assert neg_mc["prob_negative_ending_cash"] == 1.0
    assert neg_mc["prob_negative_cash"] == 1.0

    # Caso rentable (P10 > 0 -> prob_negative == 0.0)
    pos_fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=180_000.0,
        conversion_rate_probable=0.22,
        fixed_monthly_opex_cop=1_000_000.0,
        monte_carlo_seed=42,
    )
    pos_mc = pos_fin["monte_carlo"]
    assert pos_mc["ending_cash_percentiles"]["p10"] > 0
    assert pos_mc["prob_negative_ending_cash"] == 0.0
    assert pos_mc["prob_negative_cash"] == 0.0

    # Reporte debe reflejar 100.0% y nunca 0.0% cuando prob_negative_ending_cash == 1.0
    bundle = {
        "simulation_id": "sim_neg",
        "country_code": "co",
        "generation_mode": "rules_domain",
        "data_audit": {"surveys_analyzed": 30, "events_analyzed": 50, "db_coverage_pct": 100.0},
        "weighting_and_stats": {"n_completed": 30, "wilson_high_nps_rate": {"n": 30, "rate": 0.2, "ci_95_low": 0.09, "ci_95_high": 0.37}},
        "cx_and_polarization": {"nps": {"nps": -10.0, "promoters_pct": 20.0, "passives_pct": 50.0, "detractors_pct": 30.0}},
        "pricing_econometrics": {"van_westendorp": {"pmc": 10000, "pme": 25000}, "gabor_granger": {"optimal_price": 15000}},
        "funnel_and_cdj": {"overall_awareness_to_adoption": 0.03, "funnel_stages": []},
        "funnel_finance": neg_fin,
        "qualitative_coding": {"total_texts_indexed": 50, "corpus_coverage_pct": 100.0, "codebook": []},
        "secondary_research": {"verified_sources_count": 0},
        "study_context": {"project_name": "NegTest", "sector": "servicios", "geographic_scope": "Colombia"},
    }
    rep = ReportBuilderV3().build_report(
        report_id="rep_neg",
        simulation_id="sim_neg",
        bundle=bundle,
        output_dir=tmp_path / "rep_neg",
    )
    md = rep["markdown_content"]
    assert "déficit `100.0%`" in md
    assert "déficit `0.0%`" not in md


def test_financial_blocks_separated_and_clear_definitions() -> None:
    fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=45_000.0,
        conversion_rate_probable=0.04,
        fixed_monthly_opex_cop=5_400_000.0,
    )
    cac_m = fin["cac_and_margin"]
    assert cac_m["first_order_contribution_margin_cop"] is not None
    assert cac_m["blended_contribution_margin_cop"] > 0
    assert cac_m["cac_cop"] > 0
    assert cac_m["cac_payback_months"] > 0
    assert "meses" in cac_m["payback_unit"].lower()
    assert cac_m["payback_definition"]

    op_flow = fin["monthly_operating_flow_summary"]
    assert "m1_ebitda_cop" in op_flow and "m12_ebitda_cop" in op_flow and "m24_ebitda_cop" in op_flow
    assert op_flow["unit"] == "COP/mes"

    cum_sum = fin["cumulative_cash_summary"]
    assert "m1_cash_cop" in cum_sum and "m12_cash_cop" in cum_sum and "m24_cash_cop" in cum_sum
    assert cum_sum["min_cash_month"] >= 1
    assert cum_sum["unit"] == "COP"

    be = fin["break_even_summary"]
    assert be["monthly_operating_units"] > 0
    assert be["monthly_operating_units_unit"]
    assert "monthly_operating_break_even_month" in be
    assert "cumulative_cash_break_even_month" in be
    assert be["monthly_definition"] and be["cumulative_definition"]


def test_assumptions_provenance_distinguishes_user_observed_and_default() -> None:
    fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=45_000.0,
        conversion_rate_probable=0.05,
        fixed_monthly_opex_cop=5_400_000.0,
        unit_var_cost_cop=6_000.0,
        upsell_offer={"name": "Premium", "estimated_price_cop": 55_000.0},
        price_source="observed_simulation",
        conversion_source="observed_simulation",
        study_context={
            "monthly_opex_cop": 5_400_000.0,
            "unit_var_cost_cop": 6_000.0,
            "upsell_offer": {"name": "Premium", "estimated_price_cop": 55_000.0},
        },
    )
    # Respetar estimated_price_cop de upsell_offer
    assert fin["reconciliation_table"]["upsell_price_cop"] == 55_000.0

    prov = fin["assumptions_provenance"]
    by_param = {p["parameter"]: p for p in prov}
    assert by_param["precio_principal_cop"]["source_type"] == "observed_simulation"
    assert by_param["conversion_embudo"]["source_type"] == "observed_simulation"
    assert by_param["opex_fijo_mensual_cop"]["source_type"] == "user_input"
    assert by_param["costo_variable_unitario_cop"]["source_type"] == "user_input"
    assert by_param["upsell_precio_cop"]["source_type"] == "user_input"
    assert by_param["cpl_referencia_cop"]["source_type"] == "model_default"
    assert by_param["churn_mensual"]["source_type"] == "model_default"
    assert by_param["crecimiento_leads_mensual"]["source_type"] == "model_default"


def test_cofre_frozen_regression_finance_coherence(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    freeze_dir = repo_root / "frozen_runs" / "FREEZE-COFRE-20261201-sim_3aa3263fbedd"
    if not freeze_dir.exists():
        pytest.skip("Paquete congelado de COFRE no presente")

    sim_dir = tmp_path / "sim_3aa3263fbedd"
    proj_dir = tmp_path / "proj_8a3bfc69db31"
    sim_dir.mkdir(parents=True)
    proj_dir.mkdir(parents=True)

    shutil.copy2(freeze_dir / "sqlite" / "simulation_channels.db", sim_dir / "simulation_channels.db")
    shutil.copy2(freeze_dir / "sqlite" / "quant_store.sqlite", proj_dir / "quant_store.sqlite")
    shutil.copy2(freeze_dir / "json" / "study_context.json", proj_dir / "study_context.json")
    (sim_dir / "profiles_enriched.json").write_text(
        json.dumps({"profiles": [{"agent_id": i} for i in range(49)]}),
        encoding="utf-8",
    )

    bundle = AnalyticsBundleBuilder().build(
        simulation_id="sim_3aa3263fbedd",
        sim_dir=sim_dir,
        project_dir=proj_dir,
        write_file=False,
    )
    fin = bundle["funnel_finance"]
    mc = fin["monte_carlo"]
    assert mc["ending_cash_percentiles"]["p10"] <= mc["ending_cash_percentiles"]["p50"] <= mc["ending_cash_percentiles"]["p90"]
    assert mc["revenue_24m_percentiles"]["p10"] <= mc["revenue_24m_percentiles"]["p50"] <= mc["revenue_24m_percentiles"]["p90"]
    assert mc["prob_negative_ending_cash"] == 1.0
    scen_map = {s["scenario"]: s for s in fin["scenarios"]}
    assert fin["projection_24m"]["monthly_m1_m24"][-1]["cumulative_cash"] == pytest.approx(
        scen_map["base"]["ending_cumulative_cash"], abs=0.01
    )

    rep = ReportBuilderV3().build_report(
        report_id="rep_cofre_phase2",
        simulation_id="sim_3aa3263fbedd",
        bundle=bundle,
        study_context=bundle.get("study_context"),
        output_dir=tmp_path / "rep_cofre_phase2",
    )
    md = rep["markdown_content"]
    assert "déficit `100.0%`" in md
    assert "déficit `0.0%`" not in md
    assert "Procedencia de Supuestos Financieros" in md
    assert "Equilibrio Operativo Mensual" in md
    assert "Equilibrio de Caja Acumulada" in md
