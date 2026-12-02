"""Pruebas TDD para correcciones de flujo V-06 (multi-monetización), V-02 (tope ciudad/ciudad única) y PDF."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from app.services.analytics.pricing_econometrics import PricingEconometricsEngine
from app.services.demographic_sampler import DemographicSampler
from app.services.report_exporters import export_pdf
from app.services.survey_engine import SurveyEngine
from app.services.validators import ReportValidator


def test_multi_city_cap_35_single_city_and_custom_cap():
    """V-02: con >=3 ciudades Bogotá queda acotada a <=35%; con 1 ciudad es 100%; respeta tope personalizado."""
    sampler = DemographicSampler("co")
    cities_6 = ["Bogotá", "Medellín", "Cali", "Barranquilla", "Cartagena", "Bucaramanga"]

    # 1. Estándar multi-ciudad: ninguna ciudad supera 35%
    allocs_6 = sampler.sample_allocations(
        count=300,
        country_code="co",
        target_cities=cities_6,
        target_strata=["E2", "E3", "E4", "E5"],
        seed=42,
        max_city_share=0.35,
    )
    counts_6 = Counter(a.city_name for a in allocs_6)
    max_share_6 = max(counts_6.values()) / len(allocs_6)
    assert max_share_6 <= 0.35 + 1e-9, f"Ciudad excedió 35%: {counts_6}"

    # 2. Estudio de ciudad única: 100% en Bogotá (no se recorta) y V-02 pasa
    allocs_1 = sampler.sample_allocations(
        count=100,
        country_code="co",
        target_cities=["Bogotá"],
        target_strata=["E2", "E3", "E4"],
        seed=42,
        max_city_share=0.35,
    )
    assert all("Bogot" in a.city_name for a in allocs_1)

    # 3. Tope personalizado 0.50: se permite hasta 50% y V-02 lo respeta
    allocs_custom = sampler.sample_allocations(
        count=200,
        country_code="co",
        target_cities=cities_6,
        seed=42,
        max_city_share=0.50,
    )
    counts_c = Counter(a.city_name for a in allocs_custom)
    assert max(counts_c.values()) / len(allocs_custom) <= 0.50 + 1e-9

    res_v2_custom = ReportValidator().validate(
        {
            "study_context": {"confirmed": True, "city_cap": 0.50, "business_model_template": {"revenue_mechanism": "tarifa_fija"}},
            "weighting_and_stats": {"crosstabs": {"city_name": {"Bogotá, D.C.": {"n": 92}, "Medellín": {"n": 60}, "Cali": {"n": 48}}}},
            "pricing_econometrics": {"mechanism_evaluated": "tarifa_fija", "gabor_granger": {"points": []}, "van_westendorp": {}},
            "funnel_finance": {"monthly_cashflow": [{"month": i} for i in range(1, 25)], "monte_carlo": {"runs": 5000, "p10_npv": 1, "p50_npv": 2, "p90_npv": 3}},
            "funnel_and_cdj": {"funnel_stages": [], "channels": []},
            "secondary_research": {"verified_sources_count": 12, "evidence_ledger": [{"verified": True} for _ in range(12)]},
            "calibration_result": {"executed": True, "verified_anchors_count": 16, "sector_geo_anchors": 5, "all_dated": True, "all_verified": True, "mean_absolute_gap_pp": 8.0, "gate": "APROBADO"},
            "qualitative_coding": {"channel_diversity": {"unique_channels": 10}, "verbatim_count": 20},
            "data_audit": {"surveys_analyzed": 200},
            "analyst_signature": {"name": "Analista Prueba"},
        },
        report_markdown="Texto sin promesas absolutas.",
    )
    v02 = next(r for r in res_v2_custom["rules"] if r["rule_id"] == "V-02")
    assert v02["passed"] is True, f"V-02 debería pasar con city_cap=0.50: {v02}"


def test_v06_supports_comision_pct_and_multiple_monetization_options(tmp_path: Path):
    """V-06: evalúa comision_pct cuando corresponde y acepta múltiples mecanismos confirmados."""
    sctx_cofre = {
        "project_id": "proj_test_cofre",
        "project_name": "COFRE",
        "confirmed": True,
        "price_ladder_cop": [5000, 12000, 25000, 45000, 80000],
        "business_model_template": {
            "revenue_mechanism": "comision_pct",
            "revenue_mechanisms": ["comision_pct", "suscripcion"],
            "commission_ladder_pct": [1.5, 2.5, 3.5, 5.0, 7.0],
            "avg_gmv_ticket_cop": 60000,
        },
    }
    engine = SurveyEngine("co")
    res = engine.run_survey(
        simulation_id="sim_test_cofre",
        sim_dir=str(tmp_path),
        sample_size=12,
        target_cities=["Bogotá", "Medellín", "Cali", "Barranquilla"],
        study_topic="COFRE comercio social",
        study_context=sctx_cofre,
        mode="rules_domain",
        seed=77,
    )
    assert res["completed_n"] == 12
    assert max(res["evaluated_ladder"]) <= 100.0, f"Debe usar commission_ladder_pct y no price_ladder_cop: {res['evaluated_ladder']}"
    assert res["pricing_mode"] == "comision_pct"

    # Suscripción explícita con COP también debe reportarse como 'suscripcion' si study_context lo define
    pricing_sub = PricingEconometricsEngine().analyze(
        [
            {
                "status": "completed",
                "stratum_code": "E3",
                "gg_grid_json": json.dumps({"25000": 0.7, "50000": 0.4}),
                "vw_too_cheap": 12000,
                "vw_cheap": 20000,
                "vw_expensive": 45000,
                "vw_too_expensive": 75000,
                "nms_cheap_1_5": 4,
                "nms_exp_1_5": 2,
                "willingness_to_pay_band": "Medio",
            }
            for _ in range(5)
        ],
        study_context={"business_model_template": {"revenue_mechanism": "suscripcion"}},
    )
    assert pricing_sub["mechanism_evaluated"] == "suscripcion"

    # V-06 pasa si mechanism_evaluated coincide con cualquiera de revenue_mechanisms
    val = ReportValidator().validate(
        {
            "study_context": sctx_cofre,
            "weighting_and_stats": {"crosstabs": {"city_name": {"Bogotá, D.C.": {"n": 40}, "Medellín": {"n": 40}, "Cali": {"n": 40}}}},
            "pricing_econometrics": {"mechanism_evaluated": "suscripcion", "gabor_granger": {"points": []}, "van_westendorp": {}},
            "funnel_finance": {"monthly_cashflow": [{"month": i} for i in range(1, 25)], "monte_carlo": {"runs": 5000, "p10_npv": 1, "p50_npv": 2, "p90_npv": 3}},
            "funnel_and_cdj": {"funnel_stages": [], "channels": []},
            "secondary_research": {"verified_sources_count": 12, "evidence_ledger": [{"verified": True} for _ in range(12)]},
            "calibration_result": {"executed": True, "verified_anchors_count": 16, "sector_geo_anchors": 5, "all_dated": True, "all_verified": True, "mean_absolute_gap_pp": 8.0, "gate": "APROBADO"},
            "qualitative_coding": {"channel_diversity": {"unique_channels": 10}, "verbatim_count": 20},
            "data_audit": {"surveys_analyzed": 120},
            "analyst_signature": {"name": "Analista Prueba"},
        },
        report_markdown="Texto de prueba.",
    )
    v06 = next(r for r in val["rules"] if r["rule_id"] == "V-06")
    assert v06["passed"] is True, f"V-06 debería aceptar segundo mecanismo confirmado: {v06}"


def test_pdf_download_endpoint_returns_real_pdf_and_project_filename(monkeypatch, tmp_path: Path):
    """El endpoint /download?format=pdf entrega PDF real (>500 bytes, %PDF) con Content-Disposition expuesto en CORS."""
    from types import SimpleNamespace
    from app import create_app
    from app.config import Config
    from app.services.report_agent import ReportManager

    report_id = "report_pdf_ux_01"
    report_dir = tmp_path / report_id
    report_dir.mkdir(parents=True, exist_ok=True)
    md_path = report_dir / "full_report.md"
    md_path.write_text("# COFRE\n\n## Capítulo 01\nContenido de prueba real.\n", encoding="utf-8")
    (report_dir / "report_manifest.json").write_text(
        json.dumps({"report_id": report_id, "project_slug": "cofre", "project_name": "COFRE", "title": "Estudio COFRE"}),
        encoding="utf-8",
    )

    fake_report = SimpleNamespace(
        report_id=report_id,
        simulation_id="sim_fake",
        markdown_content=md_path.read_text(encoding="utf-8"),
        outline=None,
    )
    monkeypatch.setattr(ReportManager, "get_report", staticmethod(lambda rid: fake_report if rid == report_id else None))
    monkeypatch.setattr(ReportManager, "_get_report_markdown_path", staticmethod(lambda rid: str(md_path)))
    monkeypatch.setattr(ReportManager, "_get_report_folder", staticmethod(lambda rid: str(report_dir)))

    app = create_app()
    client = app.test_client()
    resp = client.get(
        f"/api/report/{report_id}/download?format=pdf",
        headers={"X-API-Key": Config.API_KEY, "Origin": "http://localhost:3000"},
    )
    assert resp.status_code == 200
    assert resp.data.startswith(b"%PDF")
    assert len(resp.data) > 500
    disp = resp.headers.get("Content-Disposition", "")
    assert f"cofre_{report_id}.pdf" in disp
    assert "Content-Disposition" in (resp.headers.get("Access-Control-Expose-Headers") or "")


def test_survey_reports_agent_by_agent_progress(tmp_path: Path):
    """El motor de encuesta emite progreso agente a agente (done = 1..N) para actualizar la barra en vivo."""
    events = []
    engine = SurveyEngine("co")
    res = engine.run_survey(
        simulation_id="sim_progress_live",
        sim_dir=str(tmp_path),
        sample_size=5,
        target_cities=["Bogotá", "Medellín", "Cali"],
        study_topic="Validación progreso en vivo",
        study_context={"project_name": "ProgresoTest", "confirmed": True},
        mode="rules_domain",
        seed=55,
        progress_callback=lambda done, total, msg: events.append((done, total, msg)),
    )
    assert res["completed_n"] == 5
    done_seq = [e[0] for e in events]
    assert done_seq == [1, 2, 3, 4, 5], f"Se esperaba progreso por cada agente 1..5, obtenido: {done_seq}"
    assert all(e[1] == 5 for e in events)
