"""TDD — Fallo cerrado por ciudad en calibración, muestra estratificada con IC Wilson y validación comercial independiente."""

from __future__ import annotations

from typing import Any, Dict, List

import pytest

from app.services.calibration import (
    AnchorProbe,
    CalibrationEngine,
    LLMCalibrationHoldoutRunner,
    design_stratified_calibration_sample,
    generate_stratified_calibration_cohort,
)
from app.services.commercial_validation import CommercialDemandValidator
from app.services.persona_engine_v2 import PersonaEngineV2


def test_city_anchor_fails_closed_when_local_sample_below_threshold() -> None:
    """Si una ciudad (ej. Barranquilla o Cali) tiene n < min_city_sample, NO debe hacer fallback al promedio nacional."""
    pop_small = PersonaEngineV2("co").generate_cohort(count=20, seed=2026)["personas"]
    # Forzar que Barranquilla tenga solo 2 registros (< 5) y verificar que no cae al promedio nacional
    baq_rows = [p for p in pop_small if "barranquilla" in (p.get("layer_1_demographics") or {}).get("city_name", "").lower()]
    if len(baq_rows) >= 5:
        kept = 0
        filtered: List[Dict[str, Any]] = []
        for p in pop_small:
            if "barranquilla" in (p.get("layer_1_demographics") or {}).get("city_name", "").lower():
                if kept < 2:
                    filtered.append(p)
                    kept += 1
            else:
                filtered.append(p)
        pop_small = filtered

    anchor_baq = {"anchor_id": "ANC-023", "geo": "Barranquilla", "metric": "informalidad_laboral_barranquilla_pct"}
    assert AnchorProbe.measure(anchor_baq, pop_small, min_city_sample=5) is None

    unc = AnchorProbe.measure_with_uncertainty(anchor_baq, pop_small, min_city_sample=5)
    assert unc["measured"] is False
    assert unc["value_pct"] is None
    assert unc["n"] < 5
    assert "Barranquilla" in unc["unmeasured_reason"] or "muestra local" in unc["unmeasured_reason"].lower()

    # El gate debe marcar esa ancla como unmeasured=True y prohibir APROBADO
    gate_res = CalibrationEngine().evaluate_gate(
        bundle={},
        study_context={"sector": "fintech_escrow", "geographic_scope": "Colombia"},
        population=pop_small,
        min_city_sample=10,
    )
    baq_chk = next(c for c in gate_res["checks"] if c["anchor_id"] == "ANC-023")
    assert baq_chk["unmeasured"] is True
    assert baq_chk["simulated_value"] is None
    assert baq_chk["within_tolerance"] is False
    assert gate_res["unmeasured_count"] >= 1
    assert gate_res["gate"] != "APROBADO"


def test_stratified_sample_design_before_run_and_wilson_intervals() -> None:
    """El tamaño muestral por ciudad se define antes de correr según precisión y reporta IC Wilson 95%."""
    gate_res = CalibrationEngine().evaluate_gate(
        bundle={},
        study_context={"sector": "fintech_escrow", "geographic_scope": "Colombia"},
        precision_pp=10.0,
    )
    assert gate_res["calibration_scope"] == "calibracion_atributos_sinteticos"
    assert gate_res["commercial_validation_proven"] is False
    assert gate_res["is_real_market_observation"] is False

    plan = gate_res["sample_plan"]
    # Precisión +-10 pp al 95% (z=1.96, p=0.5): ceil((1.96^2 * 0.25) / 0.10^2) = 97 por estrato/ciudad
    assert plan["target_precision_pp"] == 10.0
    assert plan["required_per_city"] >= 96
    for city in ("Bogotá", "Medellín", "Cali", "Barranquilla"):
        assert city in plan["planned_by_city"]
        assert plan["planned_by_city"][city] >= plan["required_per_city"]

    # Ninguna ancla queda sin medir y cada check trae n + intervalo Wilson 95%
    assert gate_res["unmeasured_count"] == 0
    for chk in gate_res["checks"]:
        assert chk["unmeasured"] is False
        assert isinstance(chk["n"], int) and chk["n"] >= 1
        assert 0.0 <= chk["ci_95_low_pct"] <= chk["simulated_value"] <= chk["ci_95_high_pct"] <= 100.0
        assert chk["half_width_pp"] >= 0.0


def test_stratified_cohort_generator_satisfies_city_quotas() -> None:
    from app.services.calibration import _load_anchors_yaml

    anchors = [a for a in _load_anchors_yaml() if a.get("verified") is True]
    plan = design_stratified_calibration_sample(anchors, precision_pp=12.0)
    cohort = generate_stratified_calibration_cohort(anchors, precision_pp=12.0, seed=2026)

    assert len(cohort) == plan["total_planned"]
    for city in ("Bogotá", "Medellín", "Cali", "Barranquilla"):
        n_city = sum(
            1 for p in cohort if city.lower() in str((p.get("layer_1_demographics") or {}).get("city_name") or "").lower()
        )
        assert n_city >= plan["required_per_city"]


def test_llm_holdout_runner_marks_scope_and_blocks_under_threshold_city() -> None:
    """En muestra pequeña n=8, las ciudades sub-umbral deben quedar no medidas y el scope debe quedar explícito."""

    class _MockLLM:
        model = "test-model"
        last_audit_metadata = {"prompt_hash": "c" * 64, "resolved_model": "test-model"}

        def chat_json(self, messages: List[Dict[str, str]], **kwargs: Any) -> Dict[str, Any]:
            return {
                "uses_digital_wallets": True,
                "has_smartphone": True,
                "is_informal": False,
                "vehicle_type": "motocicleta",
                "uses_business_digital_tools": True,
            }

    pop = PersonaEngineV2("co").generate_cohort(count=12, seed=2026)["personas"]
    res = LLMCalibrationHoldoutRunner(_MockLLM()).run(population=pop, sample_size=8, min_city_sample=5)

    assert res["calibration_scope"] == "calibracion_atributos_sinteticos"
    assert res["commercial_validation_proven"] is False
    assert res["is_real_market_observation"] is False

    cal_chk = next(c for c in res["holdout_gate"]["checks"] if c["anchor_id"] == "ANC-022")
    baq_chk = next(c for c in res["holdout_gate"]["checks"] if c["anchor_id"] == "ANC-023")
    assert cal_chk["unmeasured"] is True
    assert baq_chk["unmeasured"] is True
    assert cal_chk["simulated_value"] is None
    assert baq_chk["simulated_value"] is None


def test_commercial_demand_validator_rejects_synthetic_llm_and_evaluates_real_observations() -> None:
    """La validación comercial exige fuentes reales documentadas y rechaza salidas sintéticas o de LLM."""
    val = CommercialDemandValidator()

    # 1. Sin observaciones -> falla cerrado
    empty_res = val.evaluate(predicted_metrics={"offer_acceptance_pct": 28.0}, real_observations=[])
    assert empty_res["status"] == "SIN_OBSERVACIONES_REALES"
    assert empty_res["commercial_validation_passed"] is False

    # 2. Intento de pasar salida de LLM / sintético como observación -> rechazado cerrado
    llm_fake = [
        {
            "metric": "offer_acceptance_pct",
            "source_type": "llm_agent",
            "source_name": "FreeLLMAPI",
            "document_ref": "chat_1",
            "observed_value_pct": 30.0,
            "sample_size": 24,
            "successes": 7,
            "is_synthetic_llm_output": True,
        }
    ]
    rej_res = val.evaluate(predicted_metrics={"offer_acceptance_pct": 28.0}, real_observations=llm_fake)
    assert rej_res["status"] == "RECHAZADO_FUENTE_SINTETICA"
    assert rej_res["commercial_validation_passed"] is False

    # 3. Observaciones reales documentadas (piloto / encuesta en campo independiente) -> evaluación con IC Wilson 95%
    real_obs = [
        {
            "metric": "offer_acceptance_pct",
            "source_type": "piloto_real",
            "source_name": "Piloto Landing Pago Seguro Bogotá",
            "document_ref": "docs/pilotos/piloto_bogota_2026.csv",
            "observed_at": "2026-12-01",
            "sample_size": 120,
            "successes": 30,
            "observed_value_pct": 25.0,
            "tolerance_pp": 8.0,
        },
        {
            "metric": "price_acceptance_25000_pct",
            "source_type": "encuesta_real_campo",
            "source_name": "Encuesta presencial comercios Chapinero",
            "document_ref": "docs/campo/encuesta_chapinero_n80.xlsx",
            "observed_at": "2026-12-01",
            "sample_size": 80,
            "successes": 36,
            "observed_value_pct": 45.0,
            "tolerance_pp": 8.0,
        },
    ]
    ok_res = val.evaluate(
        predicted_metrics={"offer_acceptance_pct": 27.5, "price_acceptance_25000_pct": 43.0},
        real_observations=real_obs,
    )
    assert ok_res["status"] == "APROBADO"
    assert ok_res["commercial_validation_passed"] is True
    assert ok_res["mae_pp"] == pytest.approx(2.25, abs=0.05)
    assert all(c["ci_95_low_pct"] < c["observed_value_pct"] < c["ci_95_high_pct"] for c in ok_res["checks"])
