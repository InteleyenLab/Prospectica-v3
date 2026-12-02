"""Pruebas TDD de Fase 4: trazabilidad verificable, confirmación humana, clasificación epistemológica y textos limpios."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.report_builder_v3 import ReportBuilderV3
from app.services.study_context_builder import _extract_value_proposition, extract_and_build_study_context


def _minimal_report_bundle(project_name: str = "ProyectoFase4") -> dict:
    fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=30_000.0,
        conversion_rate_probable=0.06,
        monte_carlo_seed=77,
    )
    return {
        "simulation_id": "sim_phase4_test",
        "country_code": "co",
        "generation_mode": "rules_domain",
        "generated_at": "2026-12-02T05:00:00+00:00",
        "sha256_hash": "f" * 64,
        "data_audit": {
            "total_agents_db": 30,
            "agents_analyzed": 30,
            "total_events_db": 60,
            "events_analyzed": 60,
            "total_surveys_db": 30,
            "surveys_analyzed": 30,
            "db_coverage_pct": 100.0,
            "generation_mode": "rules_domain",
            "models_used": ["none"],
            "prompt_hashes_present": False,
            "llm_verified_records": 0,
        },
        "weighting_and_stats": {
            "n_completed": 30,
            "wilson_high_nps_rate": {"n": 30, "successes": 9, "rate": 0.30, "ci_95_low": 0.167, "ci_95_high": 0.479},
            "crosstabs": {
                "city_name": {
                    "Bogotá": {"n": 10, "mean_pain": 5.5, "mean_trust": 4.2, "mean_nps": 5.1},
                    "Medellín": {"n": 10, "mean_pain": 5.2, "mean_trust": 4.5, "mean_nps": 5.4},
                    "Cali": {"n": 10, "mean_pain": 5.8, "mean_trust": 4.0, "mean_nps": 4.8},
                }
            },
        },
        "cx_and_polarization": {"nps": {"nps": 5.0, "promoters_pct": 30.0, "passives_pct": 45.0, "detractors_pct": 25.0}},
        "pricing_econometrics": {
            "mechanism_evaluated": "tarifa_fija",
            "van_westendorp": {"status": "ok", "pmc": 15_000.0, "opp": 25_000.0, "idp": 28_000.0, "pme": 45_000.0},
            "gabor_granger": {"optimal_price": 30_000.0, "points": [{"price": 30_000.0, "demand_monotonic": 0.55}]},
        },
        "funnel_and_cdj": {
            "overall_awareness_to_adoption": 0.06,
            "funnel_stages": [
                {"stage": "Awareness", "stage_es": "Descubrimiento", "count": 30, "share_of_total_pct": 100.0, "step_conversion_rate": 1.0, "drop_off_rate": 0.0},
                {"stage": "Consideration", "stage_es": "Consideración", "count": 20, "share_of_total_pct": 66.7, "step_conversion_rate": 0.667, "drop_off_rate": 0.333},
                {"stage": "Trial_Intent", "stage_es": "Intención", "count": 10, "share_of_total_pct": 33.3, "step_conversion_rate": 0.5, "drop_off_rate": 0.5},
                {"stage": "Adoption", "stage_es": "Adopción", "count": 2, "share_of_total_pct": 6.67, "step_conversion_rate": 0.2, "drop_off_rate": 0.8},
            ],
            "cdj_channel_loops": [
                {"channel_id": "whatsapp_1on1", "channel_name": "WhatsApp", "touchpoints": 20, "friction_events": 4, "friction_rate": 0.2},
            ],
        },
        "funnel_finance": fin,
        "qualitative_coding": {
            "reference_total_records": 90,
            "total_texts_indexed": 90,
            "excluded_records": 0,
            "corpus_coverage_pct": 100.0,
            "codebook": [{"code": "OBJ_PRECIO", "label": "Sensibilidad al precio", "mentions": 12, "share_of_corpus_pct": 13.3, "sample_quotes": []}],
        },
        "secondary_research": {
            "verified_sources_count": 0,
            "evidence_ledger": [],
            "tam_sam_som": {"top_down": {"tam": {}, "sam": {}, "som": {}}, "bottom_up": {"som_24m": {}}, "triangulation_within_3x": True},
        },
        "study_context": {
            "project_name": project_name,
            "project_slug": "proyecto_fase4",
            "sector": "servicios",
            "geographic_scope": "Colombia",
            "confirmed": False,
            "confirmed_by": None,
            "confirmed_at": None,
            "offer_summary": "Servicio digital estructurado para comercios locales",
        },
    }


def test_report_includes_verifiable_provenance_metadata_without_unknown_commit(tmp_path: Path) -> None:
    bundle = _minimal_report_bundle()
    out = ReportBuilderV3().build_report(
        report_id="rep_f4_meta",
        simulation_id="sim_phase4_test",
        bundle=bundle,
        output_dir=tmp_path / "rep_f4_meta",
    )
    meta = out["manifest"].get("provenance_metadata")
    assert isinstance(meta, dict)
    assert meta["git_commit"] and meta["git_commit"] != "unknown"
    assert meta["engine_version"]
    assert meta["effective_mode"] == "rules_domain"
    assert meta["models_used"] == ["none"]
    assert meta["monte_carlo_seed"] == 77
    assert meta["generated_at"]
    assert meta["analytics_bundle_id"] == "sim_phase4_test"
    assert meta["analytics_sha256"] == "f" * 64

    ch0 = out["chapters"][0]["content_markdown"]
    assert "(`unknown`)" not in ch0
    assert meta["git_commit"] in ch0
    assert "Semilla Monte Carlo" in ch0
    assert "Paquete analítico" in ch0


def test_human_confirmation_only_shown_when_registered_with_owner_and_date(tmp_path: Path) -> None:
    bundle = _minimal_report_bundle()
    out_unconf = ReportBuilderV3().build_report(
        report_id="rep_f4_unconf",
        simulation_id="sim_phase4_test",
        bundle=bundle,
        output_dir=tmp_path / "rep_f4_unconf",
    )
    ch2_unconf = out_unconf["chapters"][2]["content_markdown"]
    assert "Sin confirmación humana registrada" in ch2_unconf
    assert "confirmado por `None`" not in ch2_unconf
    assert out_unconf["manifest"]["provenance_metadata"]["human_confirmed"] is False

    # Confirmado sin fecha tampoco cuenta como confirmación verificada completa
    bundle_partial = _minimal_report_bundle()
    bundle_partial["study_context"]["confirmed"] = True
    bundle_partial["study_context"]["confirmed_by"] = "Analista"
    bundle_partial["study_context"]["confirmed_at"] = None
    out_partial = ReportBuilderV3().build_report(
        report_id="rep_f4_partial",
        simulation_id="sim_phase4_test",
        bundle=bundle_partial,
        output_dir=tmp_path / "rep_f4_partial",
    )
    assert "Sin confirmación humana registrada" in out_partial["chapters"][2]["content_markdown"]

    # Confirmación completa con responsable y fecha
    bundle_ok = _minimal_report_bundle()
    bundle_ok["study_context"]["confirmed"] = True
    bundle_ok["study_context"]["confirmed_by"] = "Dra. Camila Restrepo"
    bundle_ok["study_context"]["confirmed_at"] = "2026-12-01T15:00:00Z"
    out_ok = ReportBuilderV3().build_report(
        report_id="rep_f4_conf",
        simulation_id="sim_phase4_test",
        bundle=bundle_ok,
        output_dir=tmp_path / "rep_f4_conf",
    )
    ch2_ok = out_ok["chapters"][2]["content_markdown"]
    assert "Dra. Camila Restrepo" in ch2_ok
    assert "2026-12-01T15:00:00Z" in ch2_ok
    assert out_ok["manifest"]["provenance_metadata"]["human_confirmed"] is True


def test_epistemological_legend_and_real_vs_synthetic_separation(tmp_path: Path) -> None:
    bundle = _minimal_report_bundle()
    cal = {
        "executed": True,
        "gate": "NO APROBADO",
        "anchors_count": 40,
        "verified_anchors_count": 16,
        "sector_geo_anchors": 8,
        "mean_absolute_gap_pp": 12.5,
        "checks": [
            {"anchor_id": "ANC-001", "metric": "bancarizacion_adulta_pct", "anchor_value": 96.3, "simulated_value": 90.0, "gap_pp": 6.3, "tolerance_pp": 10.0, "within_tolerance": True},
            {"anchor_id": "ANC-002", "metric": "adopcion_billeteras_pct", "anchor_value": 76.1, "simulated_value": 50.0, "gap_pp": 26.1, "tolerance_pp": 12.0, "within_tolerance": False},
        ],
    }
    out = ReportBuilderV3().build_report(
        report_id="rep_f4_epist",
        simulation_id="sim_phase4_test",
        bundle=bundle,
        calibration_result=cal,
        real_data_batch=None,
        output_dir=tmp_path / "rep_f4_epist",
    )
    ch0 = out["chapters"][0]["content_markdown"]
    assert "Clasificación Epistemológica" in ch0
    assert "[OBSERVADO]" in ch0
    assert "[ESTIMADO]" in ch0
    assert "[ASUMIDO]" in ch0
    assert "[SIMULADO]" in ch0

    ch14 = out["chapters"][14]["content_markdown"]
    assert "Resultados de Encuestas Reales" in ch14
    assert "Resultados de Respuestas Sintéticas" in ch14
    assert "Dentro de tolerancia" in ch14 or "dentro de tolerancia" in ch14.lower()
    assert "DENTRO" in ch14 and "FUERA" in ch14


def test_business_sheet_resolves_truncated_text_and_placeholders(tmp_path: Path) -> None:
    sample_doc = (
        "COFRE (SOCIAL FINDER)\n"
        "Problema: los compradores en Instagram y WhatsApp pierden dinero por falta de garantía y temor a estafa en pagos anticipados.\n"
        "Descripción del producto: COFRE organiza cada compra hecha por redes sociales en un acuerdo estructurado de 5 pasos con seguimiento visible para comprador y vendedor.\n"
    )
    vp, osumm = _extract_value_proposition(sample_doc, sample_doc, "COFRE")
    assert not osumm.lower().endswith((" en", " de", " para", " con", " por", " a"))
    assert "5 pasos" in osumm or "redes sociales" in osumm

    sctx = extract_and_build_study_context(
        project_id="proj_f4_text",
        project_name_hint="COFRE",
        extracted_text=sample_doc,
        simulation_requirement=sample_doc,
        use_llm=False,
    )
    assert sctx.get("problem_statement")
    assert "estafa" in sctx["problem_statement"].lower() or "garantía" in sctx["problem_statement"].lower()
    assert not str(sctx["offer_summary"]).lower().endswith((" en", " de", " para", " con"))

    # Si un study_context antiguo trae oferta truncada o sin problem_statement, ReportBuilderV3 no emite placeholders falsos
    bundle = _minimal_report_bundle("COFRE")
    bundle["study_context"]["offer_summary"] = "COFRE organiza cada compra hecha por redes sociales en"
    bundle["study_context"].pop("problem_statement", None)
    out = ReportBuilderV3().build_report(
        report_id="rep_f4_clean",
        simulation_id="sim_phase4_test",
        bundle=bundle,
        output_dir=tmp_path / "rep_f4_clean",
    )
    md = out["markdown_content"]
    assert "Necesidad no resuelta atendida por COFRE" not in md
    assert "redes sociales en`" not in md
    assert "redes sociales en." not in md


def test_cofre_frozen_regression_traceability_and_epistemology(tmp_path: Path) -> None:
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
    out = ReportBuilderV3().build_report(
        report_id="rep_cofre_f4",
        simulation_id="sim_3aa3263fbedd",
        bundle=bundle,
        study_context=bundle.get("study_context"),
        output_dir=tmp_path / "rep_cofre_f4",
    )
    meta = out["manifest"]["provenance_metadata"]
    assert meta["git_commit"] != "unknown"
    assert meta["monte_carlo_seed"] == 42
    assert meta["human_confirmed"] is False

    md = out["markdown_content"]
    assert "Sin confirmación humana registrada" in md
    assert "confirmado por `None`" not in md
    assert "Necesidad no resuelta atendida por COFRE" not in md
    assert "Resultados de Encuestas Reales" in md
    assert "Resultados de Respuestas Sintéticas" in md
    cal = out["manifest"].get("calibration_gate") or {}
    checks = cal.get("checks") or []
    assert checks and any(c.get("within_tolerance") for c in checks) and "DENTRO" in md
    if any(not c.get("within_tolerance") for c in checks):
        assert "FUERA" in md
