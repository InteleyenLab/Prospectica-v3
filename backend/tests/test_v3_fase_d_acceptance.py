"""Pruebas de aceptación de Fase D — 'Informe profesional y producto' (§26).

Escritas primero (TDD): deben FALLAR antes de implementar los tickets de la Fase D.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import openpyxl
import pytest

from app import create_app
from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.calibration import BayesianCalibrator
from app.services.github_connector import GitHubReadOnlyConnector
from app.services.report_builder_v3 import ReportBuilderV3
from app.services.report_exporters import export_pptx, export_xlsx
from app.services.survey_engine import SurveyEngine
from app.services.validators import ReportValidator
from tests.test_v3_fase_b_acceptance import _cofre_study_context, _dog_walking_study_context
from tests.test_v3_phase0 import _build_valid_bundle, _valid_calibration


def test_t18_chapters_differ_between_ideas_and_n1_word_count(tmp_path: Path):
    """T-18 (R-13): Capítulos 1,2,7,15,16,17 difieren entre ideas, sin plantillas fijas y >=8000 palabras."""
    cofre = _cofre_study_context()
    perros = _dog_walking_study_context()

    sim_a = tmp_path / "sim_cofre_d"
    sim_b = tmp_path / "sim_perros_d"
    sim_a.mkdir(parents=True, exist_ok=True)
    sim_b.mkdir(parents=True, exist_ok=True)

    SurveyEngine("co").run_survey(
        "sim_cofre_d",
        sim_a,
        sample_size=30,
        price_ladder=cofre["price_ladder_cop"],
        study_topic=cofre["topic_short"],
        study_context=cofre,
        seed=101,
    )
    SurveyEngine("co").run_survey(
        "sim_perros_d",
        sim_b,
        sample_size=30,
        price_ladder=perros["price_ladder_cop"],
        study_topic=perros["topic_short"],
        study_context=perros,
        seed=101,
    )

    b_cofre = AnalyticsBundleBuilder().build("sim_cofre_d", sim_a, study_context=cofre, write_file=False)
    b_perros = AnalyticsBundleBuilder().build("sim_perros_d", sim_b, study_context=perros, write_file=False)

    cal = _valid_calibration()
    rep_cofre = ReportBuilderV3().build_report(
        report_id="rep_cofre_d",
        simulation_id="sim_cofre_d",
        bundle=b_cofre,
        study_context=cofre,
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=cal,
        output_dir=tmp_path / "out_cofre",
    )
    rep_perros = ReportBuilderV3().build_report(
        report_id="rep_perros_d",
        simulation_id="sim_perros_d",
        bundle=b_perros,
        study_context=perros,
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=cal,
        output_dir=tmp_path / "out_perros",
    )

    # Informe N1 completo >= 8000 palabras y 0 celdas vacías '| - | - | - |'
    words_cofre = len(rep_cofre["markdown_content"].split())
    words_perros = len(rep_perros["markdown_content"].split())
    assert words_cofre >= 8000
    assert words_perros >= 8000
    assert "| - | - | - |" not in rep_cofre["markdown_content"]
    assert "| - | - | - |" not in rep_perros["markdown_content"]

    ch_cofre = {c["chapter_number"]: c["content_markdown"] for c in rep_cofre["chapters"]}
    ch_perros = {c["chapter_number"]: c["content_markdown"] for c in rep_perros["chapters"]}

    # Capítulos estratégicos y narrativos difieren sustancialmente
    for ch_idx in (1, 2, 7, 15, 16, 17):
        assert ch_cofre[ch_idx] != ch_perros[ch_idx]

    # Cap. 2 contiene hipótesis falsables; Cap. 7 contiene JTBD; Cap. 17 contiene umbrales ex-ante
    assert "hipótesis" in ch_perros[2].lower() and ("h1" in ch_perros[2].lower() or "falsable" in ch_perros[2].lower())
    assert "jobs-to-be-done" in ch_perros[7].lower() or "jtbd" in ch_perros[7].lower()
    assert "umbral" in ch_perros[17].lower()

    # Cero contaminación de COFRE/Nequi en DOFA de PaseaCan (Cap. 16)
    assert "nequi" not in ch_perros[16].lower()
    assert "nit/rut" not in ch_perros[16].lower()


def test_d2_d3_multicriteria_verdict_validator_rules_and_xlsx_exporter(tmp_path: Path):
    """D-2/D-3/BK-09: Veredicto multi-criterio, 11 reglas reales del validador y export_xlsx sin celdas None."""
    bundle, sctx = _build_valid_bundle()
    # Inyectar NPS positivo (+22) pero caja P50 negativa y LTV/CAC < 1.0 -> NO puede recomendar AVANZAR
    bundle["cx_and_polarization"]["nps"]["nps"] = 22.0
    bundle["funnel_finance"]["monte_carlo"]["ending_cash_percentiles"]["p50"] = -45_000_000.0
    bundle["funnel_finance"]["monte_carlo"]["ending_cash_percentiles"]["p10"] = -90_000_000.0
    bundle["funnel_finance"]["unit_economics_ranges"]["ltv_cac_ratio"]["probable"] = 0.72
    bundle["funnel_finance"]["unit_economics_ranges"]["payback_months"]["probable"] = 26.0

    res = ReportBuilderV3().build_report(
        report_id="rep_multi_d",
        simulation_id="sim_p0_valid",
        bundle=bundle,
        study_context=sctx,
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=_valid_calibration(),
        output_dir=tmp_path / "multi",
    )
    ch01_low = res["chapters"][1]["content_markdown"].lower()
    assert "avanzar con piloto controlado" not in ch01_low
    assert ("no avanzar" in ch01_low) or ("pivotar" in ch01_low) or ("detener" in ch01_low)

    # export_xlsx llena Flujo_M1_M24 sin None en columnas financieras
    xlsx_path = export_xlsx(tmp_path / "multi", res["manifest"], bundle)
    wb = openpyxl.load_workbook(xlsx_path)
    ws_flow = wb["Flujo_M1_M24"]
    rows = list(ws_flow.iter_rows(min_row=2, values_only=True))
    assert len(rows) >= 12
    for row in rows[:12]:
        assert all(cell is not None for cell in row), f"Fila XLSX con celda None: {row}"

    # export_pptx cubre todos los 18 capítulos (portada + 18 slides = 19)
    pptx_path = export_pptx(tmp_path / "multi", res["manifest"], res["chapters"])
    from pptx import Presentation

    prs = Presentation(str(pptx_path))
    assert len(prs.slides) >= 19

    # BK-09: Las 11 reglas antes fijas en True ahora evalúan de verdad
    val = ReportValidator()
    # Mutación V-30: réplicas inestables (max_cv > 0.25)
    bad_cal = {**_valid_calibration(), "replica_stability": {"replicas_count": 3, "max_cv": 0.42, "stable": False}}
    v_res = val.validate(bundle, sctx, res["markdown_content"], "Dra. Camila Restrepo", bad_cal)
    rules_map = {r["rule_id"]: r for r in v_res["rules"]}
    assert rules_map["V-30"]["passed"] is False

    # Mutación V-19: sin matriz competitiva
    b_no_comp = json.loads(json.dumps(bundle))
    b_no_comp["secondary_research"]["competitor_matrix"] = []
    b_no_comp["secondary_research"]["competitors_matrix"] = []
    v_comp = val.validate(b_no_comp, sctx, res["markdown_content"], "Dra. Camila Restrepo", _valid_calibration())
    assert {r["rule_id"]: r["passed"] for r in v_comp["rules"]}["V-19"] is False

    # Mutación V-34: evidencia sin período
    b_no_period = json.loads(json.dumps(bundle))
    b_no_period["secondary_research"]["evidence_ledger"][0]["period"] = ""
    v_per = val.validate(b_no_period, sctx, res["markdown_content"], "Dra. Camila Restrepo", _valid_calibration())
    assert {r["rule_id"]: r["passed"] for r in v_per["rules"]}["V-34"] is False


def test_d5_github_connector_readonly_api_consent_and_403_private(monkeypatch):
    """D-5 (R-15): GitHubReadOnlyConnector exige consentimiento, lee API segura y falla 403 en privados."""
    # Sin consentimiento explícito -> falla cerrado
    assert hasattr(GitHubReadOnlyConnector, "fetch_and_analyze_repository")
    no_consent = GitHubReadOnlyConnector.fetch_and_analyze_repository(
        repo_url="https://github.com/org/private-app",
        repo_consent_granted=False,
    )
    assert no_consent["status"] == "consent_required"
    assert no_consent["status_code"] == 403

    # Repositorio privado sin permiso (HTTP 403)
    def _mock_403(url: str, headers: Dict[str, str]):
        return {"status_code": 403, "json": {"message": "Forbidden"}, "text": "Forbidden"}

    denied = GitHubReadOnlyConnector.fetch_and_analyze_repository(
        repo_url="https://github.com/org/private-app",
        repo_consent_granted=True,
        http_fetcher=_mock_403,
    )
    assert denied["status"] == "access_denied_403"
    assert denied["status_code"] == 403

    # Repositorio autorizado: extrae README, árbol, dependencias, issues/commits y redacta secretos
    def _mock_ok(url: str, headers: Dict[str, str]):
        if url.endswith("/readme"):
            return {
                "status_code": 200,
                "json": {},
                "text": "Plataforma Flask y Vue para pagos. TOKEN=ghp_abcdefghijklmnopqrstuvwxyz123456",
            }
        if "/git/trees/" in url:
            return {
                "status_code": 200,
                "json": {"tree": [{"path": "backend/app.py"}, {"path": "package.json"}, {"path": "pyproject.toml"}]},
                "text": "",
            }
        if "/commits" in url:
            return {"status_code": 200, "json": [{"sha": "abc123", "commit": {"message": "feat: init"}}], "text": ""}
        if "/issues" in url:
            return {"status_code": 200, "json": [{"number": 1, "title": "Validar latencia"}], "text": ""}
        return {
            "status_code": 200,
            "json": {"full_name": "org/app", "private": False, "license": {"spdx_id": "MIT"}, "description": "App demo"},
            "text": "",
        }

    ok_res = GitHubReadOnlyConnector.fetch_and_analyze_repository(
        repo_url="https://github.com/org/app",
        repo_consent_granted=True,
        http_fetcher=_mock_ok,
    )
    assert ok_res["status"] == "ok"
    assert ok_res["secrets_redacted"] is True
    assert "ghp_abcdefghijklmnopqrstuvwxyz123456" not in ok_res["product_summary"]
    assert "study_context_signals" in ok_res
    assert "technical_risks" in ok_res

    # Endpoint HTTP también exige consentimiento / responde 403 cuando falta permiso
    from app.config import Config

    monkeypatch.setattr(Config, "SECRET_KEY", Config.SECRET_KEY or "test-secret")
    monkeypatch.setattr(Config, "API_KEY", Config.API_KEY or "test-api-key")
    app = create_app()
    client = app.test_client()
    resp_403 = client.post(
        "/api/connectors/github/analyze",
        headers={"X-API-Key": Config.API_KEY},
        json={"repo_url": "https://github.com/org/private-app", "repo_consent_granted": False},
    )
    assert resp_403.status_code == 403


def test_d6_d4_real_data_comparator_parameter_recalibration_and_locales(tmp_path: Path):
    """D-4/D-6 (R-16, R-20): Comparador sintético vs real, auditoría de parámetros y limpieza UI/locales."""
    assert hasattr(BayesianCalibrator, "compare_and_recalibrate")
    comp_res = BayesianCalibrator.compare_and_recalibrate(
        project_dir=tmp_path,
        sector="servicios_mascotas",
        city="Bogotá",
        synthetic_summary={
            "conversion_rate": 0.12,
            "price_acceptance_by_tier": {"20000": 0.65, "35000": 0.48, "50000": 0.30},
            "top_objections": ["riesgo_soltura_mascota", "precio_paseo", "clima"],
            "parameters": {"hypothetical_bias_discount": 0.50, "acquiescence": 0.12, "price_sensitivity": 0.55},
        },
        real_data_batch={
            "consent_verified": True,
            "anonymized": True,
            "channel": "piloto_whatsapp_bogota",
            "real_trials": 60,
            "real_conversions": 4,
            "observed_price_acceptance": {"20000": 0.50, "35000": 0.25, "50000": 0.10},
            "observed_top_objections": ["precio_paseo", "riesgo_soltura_mascota", "horario_recogida"],
        },
    )
    assert comp_res["tag"] == "[REAL]"

    # Fail-closed: n_real < 30 sin gate de calibración aprobado NO puede etiquetarse como [SINTÉTICO·CALIBRADO]
    small_uncalibrated = BayesianCalibrator.update_with_real_data(
        prior_conversion_rate=0.10,
        real_trials=10,
        real_conversions=2,
        notes="Muestra piloto < 30 sin gate aprobado",
    )
    assert small_uncalibrated["tag"] == "[SINTÉTICO·NO CALIBRADO]"
    small_calibrated = BayesianCalibrator.update_with_real_data(
        prior_conversion_rate=0.10,
        real_trials=10,
        real_conversions=2,
        calibration_gate_passed=True,
        notes="Muestra piloto < 30 con gate aprobado",
    )
    assert small_calibrated["tag"] == "[SINTÉTICO·CALIBRADO]"
    assert "side_by_side_comparison" in comp_res
    assert "parameter_updates" in comp_res
    updated_names = {u["parameter"] for u in comp_res["parameter_updates"]}
    assert {"hypothetical_bias_discount", "price_sensitivity"}.issubset(updated_names)
    for upd in comp_res["parameter_updates"]:
        assert upd["before"] != upd["after"]
        assert upd["sector"] == "servicios_mascotas"

    # R-20: Locales y Frontend limpios de ESOMAR/ISO 20252 y conectados al flujo V3
    root = Path(__file__).resolve().parents[2]
    es_json = json.loads((root / "locales" / "es.json").read_text(encoding="utf-8"))
    step04_desc = json.dumps(es_json, ensure_ascii=False)
    assert "ESOMAR" not in step04_desc
    assert "ISO 20252" not in step04_desc

    v3_api_js = (root / "frontend" / "src" / "api" / "v3.js").read_text(encoding="utf-8")
    assert "generateV3Report" in v3_api_js
    assert "runValidators" in v3_api_js

    step4_vue = (root / "frontend" / "src" / "components" / "Step4Report.vue").read_text(encoding="utf-8")
    assert "generationMode" in step4_vue or "generation_mode" in step4_vue
    assert "analystSignature" in step4_vue or "analyst_signature" in step4_vue
