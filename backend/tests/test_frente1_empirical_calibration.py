"""TDD Frente 1 — Calibración empírica estructural (Train/Hold-out) y Hold-out real trazable en llm_agent."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import pytest

from app.services.calibration import (
    HOLDOUT_ANCHOR_IDS,
    AnchorProbe,
    CalibrationEngine,
    LLMCalibrationHoldoutRunner,
)
from app.services.persona_engine_v2 import PersonaEngineV2


def test_frente1_gate_evaluates_all_16_verified_anchors_with_train_holdout_split() -> None:
    """CalibrationEngine debe evaluar las 16 anclas verificadas, separar Train (10) vs Hold-out (6) y aprobar."""
    gate_res = CalibrationEngine().evaluate_gate(
        bundle={},
        study_context={"sector": "fintech_escrow", "geographic_scope": "Colombia"},
    )
    assert gate_res["executed"] is True
    assert gate_res["verified_anchors_count"] == 16
    assert len(gate_res["checks"]) == 16, f"Deben evaluarse las 16 anclas verificadas, no {len(gate_res['checks'])}"

    train_checks = [c for c in gate_res["checks"] if c["split"] == "train"]
    holdout_checks = [c for c in gate_res["checks"] if c["split"] == "holdout"]
    assert len(train_checks) == 10
    assert len(holdout_checks) == 6
    assert {c["anchor_id"] for c in holdout_checks} == set(HOLDOUT_ANCHOR_IDS)

    assert gate_res["train_summary"]["count"] == 10
    assert gate_res["holdout_summary"]["count"] == 6
    assert gate_res["holdout_summary"]["mean_absolute_gap_pp"] <= 12.0, (
        f"Hold-out MAE excede 12.0 pp: {gate_res['holdout_summary']}"
    )
    assert gate_res["gate"] == "APROBADO", (
        f"Se esperaba gate APROBADO, obtenido {gate_res['gate']} (mean_gap={gate_res['mean_absolute_gap_pp']})"
    )


def test_frente1_anchor_probe_measures_structural_attributes_and_fails_closed() -> None:
    """AnchorProbe debe medir atributos reales (motos, SOAT, arriendo, PyMEs, microempresas) y fallar cerrado si no existe sonda."""
    cohort = PersonaEngineV2("co").generate_cohort(count=150, seed=2026)["personas"]
    probe = AnchorProbe()

    # Métrica desconocida -> debe devolver None (fail-closed, nunca fallback silencioso)
    assert probe.measure({"metric": "metrica_inexistente_falsa_xyz", "geo": "Nacional"}, cohort) is None

    # Cada agente tiene atributos estructurales explícitos en layer_2 / layer_5
    sample_p = cohort[0]
    assert sample_p["layer_2_socioeconomic"]["housing_tenure"] in ("arriendo", "propia_o_familiar")
    assert sample_p["layer_2_socioeconomic"]["vehicle_type"] in ("motocicleta", "automovil", "ninguno")
    assert "has_soat" in sample_p["layer_2_socioeconomic"]
    assert "operates_business" in sample_p["layer_2_socioeconomic"]

    # Métricas vehiculares medidas únicamente sobre propietarios de vehículo
    moto_pct = probe.measure({"metric": "participacion_motocicletas_parque_pct", "geo": "Nacional"}, cohort)
    soat_pct = probe.measure({"metric": "penetracion_soat_parque_automotor_pct", "geo": "Nacional"}, cohort)
    rent_pct = probe.measure({"metric": "hogares_en_arriendo_urbano_pct", "geo": "Nacional"}, cohort)
    pyme_tools_pct = probe.measure({"metric": "adopcion_herramientas_digitales_pyme_pct", "geo": "Nacional"}, cohort)
    micro_pct = probe.measure({"metric": "microempresas_en_rues_participacion_pct", "geo": "Nacional"}, cohort)

    assert moto_pct is not None and 45.0 <= moto_pct <= 80.0
    assert soat_pct is not None and 35.0 <= soat_pct <= 70.0
    assert rent_pct is not None and 25.0 <= rent_pct <= 55.0
    assert pyme_tools_pct is not None and 85.0 <= pyme_tools_pct <= 100.0
    assert micro_pct is not None and 80.0 <= micro_pct <= 100.0


def test_frente1_city_informality_gradient_and_replica_stability() -> None:
    """La informalidad urbana respeta el orden estructural (Bogotá < Cali < Barranquilla) y es estable en 3 semillas."""
    probe = AnchorProbe()
    replicas: List[Dict[str, float]] = []
    for seed in (2026, 2027, 2028):
        pop = PersonaEngineV2("co").generate_cohort(count=300, seed=seed)["personas"]
        inf_bog = probe.measure({"metric": "informalidad_laboral_bogota_pct", "geo": "Bogotá"}, pop)
        inf_med = probe.measure({"metric": "informalidad_laboral_medellin_pct", "geo": "Medellín"}, pop)
        inf_cal = probe.measure({"metric": "informalidad_laboral_cali_pct", "geo": "Cali"}, pop)
        inf_baq = probe.measure({"metric": "informalidad_laboral_barranquilla_pct", "geo": "Barranquilla"}, pop)
        billeteras = probe.measure({"metric": "adopcion_billeteras_digitales_pct", "geo": "Nacional"}, pop)
        smartphone = probe.measure({"metric": "tenencia_smartphone_adultos_pct", "geo": "Nacional"}, pop)

        assert inf_bog is not None and inf_cal is not None and inf_baq is not None and inf_med is not None
        assert inf_bog < inf_cal < inf_baq, (
            f"Semilla {seed}: orden inválido Bog={inf_bog}, Cal={inf_cal}, Baq={inf_baq}"
        )
        assert billeteras is not None and smartphone is not None
        replicas.append(
            {
                "inf_bog": inf_bog,
                "inf_baq": inf_baq,
                "billeteras": billeteras,
                "smartphone": smartphone,
            }
        )

    rep = CalibrationEngine.evaluate_replica_stability(replicas)
    assert rep["stable"] is True, f"Alta varianza entre semillas: {rep}"


def test_frente1_llm_holdout_runner_traceability_and_fail_closed() -> None:
    """LLMCalibrationHoldoutRunner solo etiqueta llm_agent con respuesta JSON válida y falla cerrado si el LLM falla."""

    class _FakeLLMClientOk:
        def __init__(self) -> None:
            self.model = "auto"
            self.base_url = "http://127.0.0.1:3001/v1"
            self.last_audit_metadata: Dict[str, Any] = {}

        def chat_json(self, messages: List[Dict[str, str]], **kwargs: Any) -> Dict[str, Any]:
            user_msg = messages[-1]["content"]
            city_baq = "Barranquilla" in user_msg
            is_low_tier = '"stratum_code": "E1"' in user_msg or '"stratum_code": "E2"' in user_msg
            self.last_audit_metadata = {
                "provider": "freellm_local",
                "model": "auto",
                "resolved_model": "freellm/resolved-test-model",
                "model_family": "freellm_router",
                "prompt_hash": "a" * 64,
            }
            return {
                "uses_digital_wallets": True,
                "has_smartphone": True,
                "is_informal": city_baq or is_low_tier,
                "vehicle_type": "motocicleta" if is_low_tier else "automovil",
                "uses_business_digital_tools": True,
                "confidence_note": "Respuesta coherente con perfil urbano colombiano.",
            }

    cohort = PersonaEngineV2("co").generate_cohort(count=12, seed=2026)["personas"]
    ok_res = LLMCalibrationHoldoutRunner(_FakeLLMClientOk()).run(
        population=cohort,
        sample_size=6,
        seed=2026,
    )
    assert ok_res["status"] == "ok"
    assert ok_res["llm_valid_count"] == 6
    assert ok_res["llm_error_count"] == 0
    assert ok_res["resolved_models"] == ["freellm/resolved-test-model"]
    assert all(r["generation_mode"] == "llm_agent" for r in ok_res["records"])
    assert all(len(r["prompt_hash"]) == 64 for r in ok_res["records"])
    assert ok_res["holdout_gate"]["executed"] is True
    assert len(ok_res["holdout_gate"]["checks"]) == 6

    class _FakeLLMClientFail:
        def __init__(self) -> None:
            self.model = "auto"
            self.base_url = "http://127.0.0.1:3001/v1"
            self.last_audit_metadata = {"prompt_hash": "b" * 64}

        def chat_json(self, messages: List[Dict[str, str]], **kwargs: Any) -> Dict[str, Any]:
            raise RuntimeError("Gateway timeout")

    fail_res = LLMCalibrationHoldoutRunner(_FakeLLMClientFail()).run(
        population=cohort,
        sample_size=4,
        seed=2026,
    )
    assert fail_res["status"] == "failed"
    assert fail_res["llm_valid_count"] == 0
    assert fail_res["llm_error_count"] == 4
    assert all(r["generation_mode"] == "llm_error" for r in fail_res["records"])
    assert not any(r["generation_mode"] == "llm_agent" for r in fail_res["records"])
