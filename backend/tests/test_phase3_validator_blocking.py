"""Pruebas TDD de Fase 3: validador bloqueante (V-47..V-52), sin ceros silenciosos y exportación bloqueada."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.report_exporters import export_pdf, export_pptx, export_xlsx, export_zip
from app.services.secondary_research import SecondaryResearchEngine
from app.services.validators import ReportValidator


def _valid_fixture() -> tuple[dict, dict, dict, str]:
    cofre = {
        "project_name": "COFRE_VALIDO",
        "sector": "fintech_escrow",
        "geographic_scope": "Colombia",
        "confirmed": True,
        "offer_summary": "Escrow digital para comercio social",
        "business_model_template": {
            "revenue_mechanism": "comision_pct",
            "revenue_mechanisms": ["comision_pct"],
            "avg_gmv_ticket_cop": 100_000.0,
        },
        "city_cap": 0.40,
    }
    fin = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=25_000.0,
        conversion_rate_probable=0.08,
        monte_carlo_seed=42,
        study_context=cofre,
    )
    sec = SecondaryResearchEngine().run(cofre)
    for idx, ev in enumerate(sec["evidence_ledger"]):
        ev["verified"] = True
        ev["snapshot_path"] = f"snapshots/s_{idx}.html"
        ev["content_hash"] = f"hash_{idx:04d}"
    sec["verified_sources_count"] = len(sec["evidence_ledger"])

    bundle = {
        "simulation_id": "sim_phase3_valid",
        "country_code": "co",
        "generation_mode": "rules_domain",
        "data_audit": {
            "total_agents_db": 40,
            "agents_analyzed": 40,
            "total_events_db": 22,
            "events_analyzed": 22,
            "total_surveys_db": 40,
            "surveys_analyzed": 40,
            "db_coverage_pct": 100.0,
            "reconciliation": {
                "survey_responses": {"received": 40, "included": 40, "excluded": 0, "analyzed": 40},
                "channel_events": {"received": 22, "included": 22, "excluded": 0, "analyzed": 22},
            },
        },
        "weighting_and_stats": {
            "n_completed": 40,
            "wilson_high_nps_rate": {"n": 40, "successes": 16, "rate": 0.4, "ci_95_low": 0.26, "ci_95_high": 0.55},
            "crosstabs": {"city_name": {"Bogotá": {"n": 14}, "Medellín": {"n": 13}, "Cali": {"n": 13}}},
        },
        "pricing_econometrics": {
            "mechanism_evaluated": "comision_pct",
            "van_westendorp": {
                "status": "ok",
                "pmc": 12_000,
                "opp": 22_000,
                "idp": 28_000,
                "pme": 45_000,
                "curves": {"prices": [12_000, 22_000, 28_000, 45_000]},
            },
            "gabor_granger": {
                "optimal_price": 25_000,
                "points": [{"price": 25_000, "demand_monotonic": 0.6}],
            },
        },
        "cx_and_polarization": {"nps": {"nps": 10.0}},
        "funnel_and_cdj": {
            "funnel_stages": [
                {"stage": "Awareness", "count": 40, "share_of_total_pct": 100.0},
                {"stage": "Consideration", "count": 28, "share_of_total_pct": 70.0},
                {"stage": "Trial_Intent", "count": 16, "share_of_total_pct": 40.0},
                {"stage": "Adoption", "count": 8, "share_of_total_pct": 20.0},
            ],
            "cdj_channel_loops": [
                {"channel_id": "whatsapp_1on1", "touchpoints": 10, "friction_events": 2, "friction_rate": 0.20},
                {"channel_id": "instagram", "touchpoints": 10, "friction_events": 4, "friction_rate": 0.40},
                {"channel_id": "tiktok", "touchpoints": 10, "friction_events": 6, "friction_rate": 0.60},
            ],
        },
        "funnel_finance": fin,
        "secondary_research": sec,
        "qualitative_coding": {
            "reference_total_records": 22,
            "total_texts_indexed": 22,
            "excluded_records": 0,
            "corpus_coverage_pct": 100.0,
            "codebook": [],
            "all_texts": [
                f"{pref} sobre la propuesta en ciudad {i}"
                for i, pref in enumerate(
                    [
                        "En mi caso", "Por experiencia propia", "Revisando el presupuesto", "Cuando busco opciones",
                        "Con gastos diarios", "Antes de contratar", "Sinceramente veo que", "Para mi familia",
                        "Comparando precios locales", "Si decido hoy", "Haciendo cuentas claras", "Conociendo este mercado",
                        "Desde mi perspectiva", "Analizando las condiciones", "Con base en referencias", "Mirando otras opciones",
                        "Evaluando la seguridad", "Para uso frecuente", "Teniendo en cuenta esto", "Al revisar los costos",
                        "Pensando a mediano plazo", "Viendo los detalles reales",
                    ]
                )
            ],
        },
        "sha256_hash": "b" * 64,
    }
    valid_cal = {
        "executed": True,
        "gate": "PARCIAL",
        "verified_anchors_count": 15,
        "sector_geo_anchors": 5,
        "all_dated": True,
        "all_verified": True,
    }
    valid_md = "[VERIFICADO] Estudio con agentes sintéticos, transparencia y análisis de LTV y payback (n=40)."
    return bundle, cofre, valid_cal, valid_md


def test_v47_blocks_incompatible_percentiles_and_probabilities() -> None:
    bundle, ctx, cal, md = _valid_fixture()
    v = ReportValidator()
    assert v.validate(bundle, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)["can_publish"] is True

    # P90 < 0 pero prob_negative_ending_cash = 0.0 -> BLOQUEO V-47
    b1 = copy.deepcopy(bundle)
    b1["funnel_finance"]["monte_carlo"]["ending_cash_percentiles"] = {"p10": -300.0, "p50": -200.0, "p90": -100.0}
    b1["funnel_finance"]["monte_carlo"]["prob_negative_ending_cash"] = 0.0
    b1["funnel_finance"]["monte_carlo"]["prob_negative_cash"] = 0.0
    r1 = v.validate(b1, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert r1["can_publish"] is False
    v47 = next(r for r in r1["blocking_errors"] if r["rule_id"] == "V-47")
    assert v47["field"] and v47["expected"] and v47["cause"]

    # Campo prob_negative_ending_cash ausente o inválido (no debe convertirse en 0 silencioso)
    b2 = copy.deepcopy(bundle)
    b2["funnel_finance"]["monte_carlo"]["prob_negative_ending_cash"] = None
    b2["funnel_finance"]["monte_carlo"].pop("prob_negative_cash", None)
    r2 = v.validate(b2, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-47" in {r["rule_id"] for r in r2["blocking_errors"]}

    # Reporte dice déficit `0.0%` cuando prob_negative_ending_cash == 0.9
    b3 = copy.deepcopy(bundle)
    b3["funnel_finance"]["monte_carlo"]["ending_cash_percentiles"] = {"p10": -300.0, "p50": -200.0, "p90": 50.0}
    b3["funnel_finance"]["monte_carlo"]["prob_negative_ending_cash"] = 0.85
    r3 = v.validate(b3, ctx, md + " déficit `0.0%`", analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-47" in {r["rule_id"] for r in r3["blocking_errors"]}


def test_v48_blocks_scenarios_misaligned_with_monte_carlo() -> None:
    bundle, ctx, cal, md = _valid_fixture()
    v = ReportValidator()

    b1 = copy.deepcopy(bundle)
    # Desordenar o desalinear escenario base de M24
    b1["funnel_finance"]["projection_24m"]["monthly_m1_m24"][-1]["cumulative_cash"] = 999_999_999.0
    r1 = v.validate(b1, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-48" in {r["rule_id"] for r in r1["blocking_errors"]}

    b2 = copy.deepcopy(bundle)
    # Invertir optimista < conservador
    b2["funnel_finance"]["scenarios"][2]["ending_cumulative_cash"] = (
        b2["funnel_finance"]["scenarios"][0]["ending_cumulative_cash"] - 500_000.0
    )
    r2 = v.validate(b2, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-48" in {r["rule_id"] for r in r2["blocking_errors"]}


def test_v49_blocks_sample_size_incongruence_and_n_zero() -> None:
    bundle, ctx, cal, md = _valid_fixture()
    v = ReportValidator()

    b1 = copy.deepcopy(bundle)
    b1["weighting_and_stats"]["wilson_high_nps_rate"]["n"] = 0
    r1 = v.validate(b1, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-49" in {r["rule_id"] for r in r1["blocking_errors"]}

    r2 = v.validate(bundle, ctx, md + " ([0.0%, 0.0%], `n=0`)", analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-49" in {r["rule_id"] for r in r2["blocking_errors"]}

    b3 = copy.deepcopy(bundle)
    b3["data_audit"]["surveys_analyzed"] = 68
    b3["weighting_and_stats"]["n_completed"] = 40
    r3 = v.validate(b3, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-49" in {r["rule_id"] for r in r3["blocking_errors"]}


def test_v50_blocks_source_and_corpus_count_discrepancies() -> None:
    bundle, ctx, cal, md = _valid_fixture()
    v = ReportValidator()

    # 100% corpus con reference_total_records == 0
    b1 = copy.deepcopy(bundle)
    b1["qualitative_coding"]["reference_total_records"] = 0
    b1["qualitative_coding"]["total_texts_indexed"] = 0
    b1["qualitative_coding"]["corpus_coverage_pct"] = 100.0
    r1 = v.validate(b1, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-50" in {r["rule_id"] for r in r1["blocking_errors"]}

    # verified_sources_count inconsistente con evidence_ledger
    b2 = copy.deepcopy(bundle)
    b2["secondary_research"]["verified_sources_count"] = 99
    r2 = v.validate(b2, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-50" in {r["rule_id"] for r in r2["blocking_errors"]}


def test_v51_and_v52_block_provenance_contradictions_and_unreconciled_pricing() -> None:
    bundle, ctx, cal, md = _valid_fixture()
    v = ReportValidator()

    # V-51: llm_verified_records > 0 con prompt_hashes_present=False o sin assumptions_provenance
    b1 = copy.deepcopy(bundle)
    b1["data_audit"]["llm_verified_records"] = 60
    b1["data_audit"]["prompt_hashes_present"] = False
    r1 = v.validate(b1, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-51" in {r["rule_id"] for r in r1["blocking_errors"]}

    b2 = copy.deepcopy(bundle)
    b2["funnel_finance"].pop("assumptions_provenance", None)
    r2 = v.validate(b2, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-51" in {r["rule_id"] for r in r2["blocking_errors"]}

    # V-52: mezcla de escalas <100 y >=1000 en Van Westendorp + GG fuera de RAP sin nota
    b3 = copy.deepcopy(bundle)
    b3["pricing_econometrics"]["mechanism_evaluated"] = "tarifa_fija"
    b3["pricing_econometrics"]["van_westendorp"]["curves"]["prices"] = [0.3, 2.5, 5.0, 12_000.0, 25_000.0]
    b3["pricing_econometrics"]["gabor_granger"]["optimal_price"] = 80_000.0
    r3 = v.validate(b3, ctx, md, analyst_signature="Analista Real, PhD", calibration_result=cal)
    assert "V-52" in {r["rule_id"] for r in r3["blocking_errors"]}


def test_frozen_cofre_fails_each_blocking_rule_with_structured_fields_and_blocked_pdf(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    freeze_dir = repo_root / "frozen_runs" / "FREEZE-COFRE-20261201-sim_3aa3263fbedd"
    if not freeze_dir.exists():
        pytest.skip("Paquete congelado de COFRE no presente")

    orig_bundle = json.loads((freeze_dir / "json" / "analytics_bundle.json").read_text(encoding="utf-8"))
    orig_manifest = json.loads((freeze_dir / "json" / "report_manifest.json").read_text(encoding="utf-8"))
    orig_md = (freeze_dir / "report" / "full_report.md").read_text(encoding="utf-8")

    res = ReportValidator().validate(
        bundle=orig_bundle,
        study_context=orig_bundle.get("study_context"),
        report_markdown=orig_md,
        analyst_signature=None,
        calibration_result=orig_manifest.get("calibration_gate"),
    )
    assert res["status"] == "BLOCKED"
    assert res["can_publish"] is False
    assert "methodological_warnings" in res

    blocker_ids = {r["rule_id"] for r in res["blocking_errors"]}
    # El caso congelado de COFRE debe bloquear por sus inconsistencias reales detectadas
    assert {"V-06", "V-33", "V-45", "V-47", "V-49", "V-51", "V-52"}.issubset(blocker_ids)
    for err in res["blocking_errors"]:
        assert err.get("field"), f"Falta field en {err['rule_id']}"
        assert err.get("expected") is not None, f"Falta expected en {err['rule_id']}"
        assert err.get("cause"), f"Falta cause en {err['rule_id']}"

    # Exportación bloqueada debe marcarse como borrador no publicable
    manifest = copy.deepcopy(orig_manifest)
    manifest["validation_report"] = res
    pdf_p = export_pdf(tmp_path, manifest, orig_md)
    pptx_p = export_pptx(tmp_path, manifest, [])
    xlsx_p = export_xlsx(tmp_path, manifest, orig_bundle)
    zip_p = export_zip(tmp_path, manifest, orig_md, orig_bundle, [])
    for p in (pdf_p, pptx_p, xlsx_p, zip_p):
        assert "BORRADOR_BLOQUEADO" in p.name
        assert p.exists() and p.stat().st_size > 0
    assert pdf_p.read_bytes().startswith(b"%PDF-")
