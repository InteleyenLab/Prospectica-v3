"""Pruebas de aceptación de Fase A — 'Detener la hemorragia' (§25 y §26).

Escritas primero (TDD): deben FALLAR antes de implementar los tickets de la Fase A.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from app import create_app
from app.channels.persistence import ChannelSQLiteStore
from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.data_loader import DataLoader
from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.backtesting import DEFAULT_BACKTEST_CASES
from app.services.compliance import SYNTHETIC_DISCLOSURE_NOTICE
from app.services.report_builder_v3 import ReportBuilderV3
from app.services.secondary_research import SecondaryResearchEngine
from app.services.survey_engine import SurveyEngine
from app.services.validators import ReportValidator


def _minimal_bundle() -> tuple[dict, dict]:
    sctx = {
        "project_id": "proj_fase_a_test",
        "project_name": "COFRE",
        "sector": "fintech",
        "geographic_scope": "Colombia",
        "confirmed": True,
        "business_model_template": {"revenue_mechanism": "comision_pct", "who_pays": "Vendedor"},
    }
    sec = SecondaryResearchEngine().run(sctx)
    fin = FunnelFinanceEngine().analyze(country_code="co", optimal_price_a=25000.0, conversion_rate_probable=0.08)
    bundle = {
        "simulation_id": "sim_fase_a_test",
        "country_code": "co",
        "generation_mode": "heuristic",
        "data_audit": {
            "db_coverage_pct": 100.0,
            "surveys_analyzed": 100,
            "events_analyzed": 50,
            "agents_analyzed": 30,
            "generation_mode": "heuristic",
        },
        "pricing_econometrics": {
            "mechanism_evaluated": "comision_pct",
            "van_westendorp": {"status": "ok", "pmc": 12000.0, "opp": 22000.0, "idp": 28000.0, "pme": 45000.0},
            "gabor_granger": {"optimal_price": 25000.0, "points": [{"price": 25000, "demand_monotonic": 0.6}]},
        },
        "cx_and_polarization": {
            "nps": {"nps": -20.0, "promoters_pct": 25.0, "detractors_pct": 45.0},
            "polarization": {"consensus": 0.5, "polarization": 0.5},
        },
        "funnel_and_cdj": {
            "funnel_stages": [
                {"stage": "Awareness", "count": 100, "share_of_total_pct": 100.0},
                {"stage": "Consideration", "count": 70, "share_of_total_pct": 70.0},
                {"stage": "Trial_Intent", "count": 40, "share_of_total_pct": 40.0},
                {"stage": "Adoption", "count": 20, "share_of_total_pct": 20.0},
            ],
            "cdj_channel_loops": [
                {"channel_id": "whatsapp_1on1", "touchpoints": 30, "friction_events": 6, "friction_rate": 0.20},
                {"channel_id": "instagram", "touchpoints": 30, "friction_events": 11, "friction_rate": 0.37},
                {"channel_id": "facebook", "touchpoints": 30, "friction_events": 16, "friction_rate": 0.53},
            ],
        },
        "funnel_finance": fin,
        "secondary_research": sec,
        "qualitative_coding": {"codebook": []},
        "sha256_hash": "a" * 64,
    }
    return bundle, sctx


def test_t06_sensitivity_monotonic():
    """T-06: El choque 'conversión -30%' debe empeorar la caja 24m frente al caso base."""
    fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=25000.0,
        conversion_rate_probable=0.08,
        unit_var_cost_cop=5000.0,
    )
    base_cash = fin["projection_24m"]["base_ending_cumulative_cash"]
    conv_shock = next(
        s for s in fin["sensitivity_analysis"] if "30%" in s["shock_name"] or "convers" in s["shock_name"].lower()
    )
    assert conv_shock["estimated_24m_cash"] < base_cash


def test_t07_base_monthly_matches_base_cash():
    """T-07: monthly_m1_m24 debe corresponder al escenario base (no al optimista)."""
    fin = FunnelFinanceEngine().analyze(country_code="co", optimal_price_a=25000.0)
    proj = fin["projection_24m"]
    m24 = proj["monthly_m1_m24"]
    m12 = proj["monthly_m1_m12"]
    assert len(m24) == 24
    assert m24[11]["cumulative_cash"] == m12[11]["cumulative_cash"]
    assert m24[-1]["cumulative_cash"] == proj["base_ending_cumulative_cash"]


def test_t08_bundle_hash_reproducible(tmp_path: Path):
    """T-08: Dos ejecuciones sobre los mismos datos producen exactamente el mismo sha256_hash."""
    sim_dir = tmp_path / "sim_hash"
    sim_dir.mkdir(parents=True, exist_ok=True)
    SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_hash",
        sim_dir=sim_dir,
        sample_size=15,
        price_ladder=[5000, 12000, 25000, 45000, 80000],
        use_llm=False,
        seed=1234,
    )
    b1 = AnalyticsBundleBuilder().build(simulation_id="sim_hash", sim_dir=sim_dir, write_file=False)
    time.sleep(0.02)
    b2 = AnalyticsBundleBuilder().build(simulation_id="sim_hash", sim_dir=sim_dir, write_file=False)
    assert b1["generated_at"] != b2["generated_at"]
    assert b1["sha256_hash"] == b2["sha256_hash"]


def test_t09_coverage_counts_raw_records(tmp_path: Path):
    """T-09: Cobertura de datos cuenta registros crudos (incluidos abandonados), no es tautología 100%."""
    sim_dir = tmp_path / "sim_cov"
    sim_dir.mkdir(parents=True, exist_ok=True)
    store = ChannelSQLiteStore(sim_dir)
    rows = []
    for i in range(15):
        rows.append(
            {
                "respondent_id": f"resp_{i+1:04d}",
                "actor_agent_id": i,
                "channel_origin": "structured_survey",
                "status": "completed" if i < 10 else "abandoned",
                "city_divipola": "11001",
                "city_name": "Bogotá",
                "region_macro": "Andina",
                "stratum_code": "E3",
                "wealth_tier_norm": 3,
                "age": 30,
                "gender": "F",
                "dynamic_study_role": "Comprador",
                "attitude_segment": "neutral",
                "pain_score": 6,
                "trust_score": 6,
                "nps_score": 7,
                "csat_score": 4,
                "ces_score": 4,
                "vw_too_cheap": 10000.0,
                "vw_cheap": 20000.0,
                "vw_expensive": 35000.0,
                "vw_too_expensive": 50000.0,
                "nms_intent_cheap": 4,
                "nms_intent_expensive": 2,
                "gg_grid_json": json.dumps({"25000": 0.6}),
                "preferred_channel": "whatsapp_1on1",
                "main_objection": "Ninguna",
                "verbatim_response": "Texto de prueba",
                "respondent_weight": 1.0,
                "created_at": "2026-11-29T00:00:00Z",
            }
        )
    store.record_survey_responses_bulk("sim_cov", rows)
    loaded = DataLoader().load("sim_cov", sim_dir)
    assert loaded.audit is not None
    assert loaded.audit.total_surveys_db == 15
    assert loaded.audit.surveys_analyzed == 10
    assert loaded.audit.db_coverage_pct < 100.0


def test_t11_no_default_pass_without_calibration():
    """T-11: Sin calibration_result, V-26..V-29 fallan cerrado (BLOCKED)."""
    bundle, sctx = _minimal_bundle()
    res = ReportValidator().validate(
        bundle=bundle,
        study_context=sctx,
        report_markdown=f"{SYNTHETIC_DISCLOSURE_NOTICE}\nLTV y recurrencia.",
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=None,
    )
    blocker_ids = {b["rule_id"] for b in res["blocking_errors"]}
    assert res["status"] == "BLOCKED"
    assert {"V-26", "V-28", "V-29"}.issubset(blocker_ids)


def test_t12_signature_required():
    """T-12: Sin firma o con firma por defecto falsa, V-45 falla."""
    bundle, sctx = _minimal_bundle()
    for sig in (None, "", "Analista Principal Prospéctica"):
        res = ReportValidator().validate(
            bundle=bundle,
            study_context=sctx,
            report_markdown=f"{SYNTHETIC_DISCLOSURE_NOTICE}\nLTV y recurrencia.",
            analyst_signature=sig,
        )
        blocker_ids = {b["rule_id"] for b in res["blocking_errors"]}
        assert "V-45" in blocker_ids


def test_t14_backtest_empty_without_cases(monkeypatch):
    """T-14: Sin casos reales verificados, no hay casos inventados ni métricas de precisión."""
    assert len(DEFAULT_BACKTEST_CASES) == 0
    monkeypatch.setenv("API_KEY", "test-api-key")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")
    from app.config import Config
    monkeypatch.setattr(Config, "API_KEY", "test-api-key")
    monkeypatch.setattr(Config, "SECRET_KEY", "test-secret-key")
    app = create_app()
    app.config["TESTING"] = True
    app.config["API_KEY"] = "test-api-key"
    client = app.test_client()
    r = client.get("/api/backtesting/dashboard", headers={"X-API-Key": "test-api-key"})
    assert r.status_code == 200
    data = r.get_json()["data"]
    assert data["status"] == "sin_casos_verificados"
    assert data["n_cases"] == 0


def test_t15_api_requires_key_cors_and_version(monkeypatch):
    """T-15: API exige X-API-Key, DELETE exige X-Admin-Key, CORS restringido y /api/version responde."""
    from app.config import Config
    monkeypatch.setattr(Config, "SECRET_KEY", "test-secret-key")
    monkeypatch.setattr(Config, "API_KEY", "test-api-key")
    monkeypatch.setattr(Config, "ADMIN_API_KEY", "test-admin-key")
    monkeypatch.setattr(Config, "ALLOWED_ORIGINS", ["http://localhost:3000"])

    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # Sin API key -> 401
    r_no_auth = client.post("/api/brief", json={"project_id": "p1"})
    assert r_no_auth.status_code == 401

    # DELETE sin Admin key -> 401 o 403
    r_del_no_admin = client.delete(
        "/api/project/p1/data",
        headers={"X-API-Key": "test-api-key"},
    )
    assert r_del_no_admin.status_code in (401, 403)

    # CORS rechaza origen no autorizado
    r_cors = client.get(
        "/api/version",
        headers={"Origin": "https://attacker.example.com"},
    )
    assert r_cors.status_code == 200
    assert r_cors.headers.get("Access-Control-Allow-Origin") not in ("*", "https://attacker.example.com")
    ver = r_cors.get_json()
    assert "git_commit" in ver and "engine_version" in ver


def test_t17_report_tables_have_no_dash_cells_and_heuristic_watermark(tmp_path: Path):
    """T-17: Tablas de evidencias/competidores sin celdas '-', etiquetas [SUPUESTO] y marca heurística."""
    bundle, sctx = _minimal_bundle()
    res = ReportBuilderV3().build_report(
        report_id="rep_t17_test",
        simulation_id="sim_fase_a_test",
        bundle=bundle,
        study_context=sctx,
        analyst_signature="Dra. Camila Restrepo",
        output_dir=tmp_path,
    )
    ch03 = next(c["content_markdown"] for c in res["chapters"] if c["chapter_number"] == 3)
    ch05 = next(c["content_markdown"] for c in res["chapters"] if c["chapter_number"] == 5)
    assert "| - | - | - |" not in ch03
    assert "EV-001" in ch03
    assert "[SUPUESTO]" in ch03
    assert "[VERIFICADO]" not in ch03
    assert "| - | - | - |" not in ch05
    assert res["confidence_grade"]["grade"] == "D"
    assert "SIMULACIÓN HEURÍSTICA" in res["markdown_content"]
    assert "[SINTÉTICO·CALIBRADO]" not in res["markdown_content"]
    assert "[SINTÉTICO·DIRECCIONAL]" in res["markdown_content"]


def test_t20_cofre_report_blocked_by_at_least_8_rules(monkeypatch, tmp_path: Path):
    """T-20: Reporte equivalente a COFRE defectuoso dispara >= 8 bloqueos y API devuelve HTTP 422."""
    from app.config import Config
    monkeypatch.setattr(Config, "SECRET_KEY", "test-secret-key")
    monkeypatch.setattr(Config, "API_KEY", "test-api-key")

    bundle, sctx = _minimal_bundle()
    # Inyectar todas las fallas reales detectadas en el reporte COFRE del Anexo C
    sctx["business_model_template"]["revenue_mechanism"] = "comision_pct"
    bundle["pricing_econometrics"]["mechanism_evaluated"] = "tarifa_fija"
    bundle["funnel_and_cdj"]["funnel_stages"] = [
        {"stage": "Awareness", "count": 308, "share_of_total_pct": 100.0},
        {"stage": "Consideration", "count": 308, "share_of_total_pct": 100.0},
        {"stage": "Trial_Intent", "count": 308, "share_of_total_pct": 100.0},
        {"stage": "Adoption", "count": 139, "share_of_total_pct": 45.1},
        {"stage": "Advocacy", "count": 51, "share_of_total_pct": 16.6},
    ]
    bundle["funnel_and_cdj"]["cdj_channel_loops"] = [
        {"channel_id": f"ch_{i}", "touchpoints": 10, "friction_events": 5 if i < 8 else 6, "friction_rate": 0.5 if i < 8 else 0.6}
        for i in range(13)
    ]
    bundle["qualitative_coding"]["codebook"] = [
        {
            "code": "OBJ_DESCONFIANZA",
            "label": "Desconfianza",
            "mentions": 12,
            "sample_quotes": [{"quote": f"Hablando claro, cita número {i} sobre pagos"} for i in range(12)],
        }
    ]
    bundle["funnel_finance"]["cac_exceeds_first_margin"] = True
    bundle["funnel_finance"]["has_proven_recurrence"] = False
    bundle["funnel_finance"]["reconciliation_table"] = {
        "primary_price_cop": 25000.0,
        "blended_revenue_per_unit_cop": 36250.0,
        "mix_explanation": "",
    }
    bad_md = "Ficha Técnica ESOMAR / ISO 20252. NPS medio en estrato 3 es 5.1."

    val = ReportValidator().validate(
        bundle=bundle,
        study_context=sctx,
        report_markdown=bad_md,
        analyst_signature=None,
        calibration_result=None,
    )
    blocker_ids = {b["rule_id"] for b in val["blocking_errors"]}
    assert val["status"] == "BLOCKED"
    assert len(blocker_ids) >= 8, f"Se esperaban >=8 bloqueos, obtuvo {len(blocker_ids)}: {sorted(blocker_ids)}"

    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()
    resp = client.post(
        "/api/v3/report/generate",
        headers={"X-API-Key": "test-api-key"},
        json={
            "report_id": "rep_t20_blocked",
            "simulation_id": "sim_fase_a_test",
            "bundle": bundle,
            "study_context": sctx,
        },
    )
    assert resp.status_code == 422
