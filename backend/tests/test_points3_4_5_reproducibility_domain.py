"""TDD Puntos 3 y 4 — Reproducibilidad de corridas LLM (sin auto) y modelo de dominio explícito (Social Finder)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pytest

from app.channels.persistence import ChannelSQLiteStore
from app.services.agent_survey_runner import (
    AgentSurveyRunner,
    RespondentTask,
    _extract_domain_profile,
)
from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.demographic_sampler import DemographicAllocation
from app.services.report_builder_v3 import ReportBuilderV3
from app.services.study_context_builder import extract_and_build_study_context
from app.services.validators import ReportValidator


def _dummy_alloc(slot: int = 0) -> DemographicAllocation:
    return DemographicAllocation(
        slot_index=slot,
        country_code="co",
        country_name="Colombia",
        city_name="Bogotá, D.C.",
        divipola_code="11001",
        region_macro="Andina-Centro",
        stratum_code="E3",
        wealth_tier_norm=3,
        income_band_local="COP 2.9M-5.6M",
        static_archetype_code="CO_ANDINO_BOGOTA",
        static_archetype_name="Urbano Bogotá",
        controlled_slang=[],
        dynamic_study_role="ConsumidorFinal",
        attitude_segment="neutral",
        stance="neutral",
        sentiment_bias=0.0,
        activity_level=0.6,
        digital_trust_level="Condicionada",
        preferred_channels=["whatsapp_1on1"],
        willingness_to_pay_band="Medio",
        purchase_probability=0.35,
        age=33,
        gender="female",
        income_cop=3_400_000,
        psychographic_traits={
            "institutional_trust": 0.48,
            "price_sensitivity": 0.55,
            "openness": 0.52,
            "risk_aversion": 0.50,
            "prior_scam_exposure": 0.42,
            "digital_maturity": 0.60,
        },
    )


def test_punto3_pinned_model_rejects_auto_and_tracks_resolved_model_and_prompt_hash() -> None:
    """Reproducibilidad LLM exige fijar proveedor/modelo (nunca 'auto' si require_pinned_model=True)."""
    with pytest.raises(ValueError, match="auto"):
        AgentSurveyRunner(
            use_live_llm=True,
            pinned_provider="freellm_local",
            pinned_model="auto",
            require_pinned_model=True,
        )

    class _FakePinnedGateway:
        def __init__(self) -> None:
            self.last_audit_metadata: Dict[str, Any] = {}

        def chat_json(self, messages: List[Dict[str, str]], **kwargs: Any) -> Dict[str, Any]:
            self.last_audit_metadata = {
                "provider": "nvidia_nim",
                "model": "qwen/qwen3.8-27b",
                "resolved_model": "qwen/qwen3.8-27b",
                "model_family": "qwen",
                "prompt_hash": "9f" * 32,
            }
            return {
                "pain_score": 7,
                "trust_score": 6,
                "nps_score": 7,
                "awareness": 1,
                "consideration": 1,
                "purchase_intent_0_10": 6,
                "verbatim_response": "Me interesa probarlo con precios transparentes.",
            }

    runner = AgentSurveyRunner(
        llm_gateway=_FakePinnedGateway(),
        use_live_llm=True,
        pinned_provider="nvidia_nim",
        pinned_model="qwen/qwen3.8-27b",
        require_pinned_model=True,
    )
    row = runner.evaluate_task(
        RespondentTask(
            allocation=_dummy_alloc(0),
            study_context={"project_name": "Social Finder", "domain_model_id": "local_discovery_marketplace"},
            price_ladder=[10_000, 25_000, 50_000],
            seed=2026,
            slot_index=0,
            model_name="ignored_default",
            model_family="ignored",
        )
    )
    assert row["generation_mode"] == "llm_agent"
    assert row["requested_model"] == "qwen/qwen3.8-27b"
    assert row["resolved_model"] == "qwen/qwen3.8-27b"
    assert len(row["prompt_hash"]) == 64


def test_punto3_partial_llm_fallback_tracked_in_bundle_validator_and_report(tmp_path: Path) -> None:
    """Si requested_mode=='llm_agent' y hubo fallback a rules_domain, el estado es PARCIAL, se muestra proporción y V-51 bloquea."""
    sim_id = "sim_p3_partial"
    sim_dir = tmp_path / "sim"
    proj_dir = tmp_path / "proj"
    rep_dir = tmp_path / "rep"
    sim_dir.mkdir(parents=True)
    proj_dir.mkdir(parents=True)
    rep_dir.mkdir(parents=True)

    rows = []
    for i in range(6):
        is_llm = i < 4
        rows.append(
            {
                "respondent_id": f"r_{i:03d}",
                "actor_agent_id": i + 1,
                "channel_origin": "structured_survey",
                "status": "completed",
                "city_divipola": "11001" if i % 2 == 0 else "05001",
                "city_name": "Bogotá, D.C." if i % 2 == 0 else "Medellín",
                "region_macro": "Andina-Centro" if i % 2 == 0 else "Antioquia-Eje Cafetero",
                "stratum_code": "E3",
                "wealth_tier_norm": 3,
                "age": 30 + i,
                "gender": "female" if i % 2 == 0 else "male",
                "dynamic_study_role": "ConsumidorFinal",
                "attitude_segment": "neutral" if i % 2 == 0 else "esceptico",
                "pain_score": 6,
                "trust_score": 6,
                "nps_score": 7 if i < 3 else 4,
                "csat_score": 4,
                "ces_score": 3,
                "vw_too_cheap": 10000.0,
                "vw_cheap": 20000.0,
                "vw_expensive": 45000.0,
                "vw_too_expensive": 70000.0,
                "nms_intent_cheap": 4,
                "nms_intent_expensive": 2,
                "gg_grid": {"15000": 0.8, "30000": 0.5, "50000": 0.2},
                "preferred_channel": "whatsapp_1on1",
                "main_objection": "confianza",
                "verbatim_response": f"Desde mi barrio creo que la opción {i + 1} requiere respaldo claro.",
                "respondent_weight": 1.0,
                "generation_mode": "llm_agent" if is_llm else "rules_domain",
                "awareness": 1,
                "consideration": 1 if i < 4 else 0,
                "purchase_intent_0_10": 6 if i < 3 else 3,
                "model_name": "qwen/qwen3.8-27b" if is_llm else "none",
                "requested_model": "qwen/qwen3.8-27b",
                "resolved_model": "qwen/qwen3.8-27b" if is_llm else "none",
                "model_family": "qwen" if is_llm else "none",
                "prompt_hash": ("ab" * 32) if is_llm else None,
                "seed_used": 2026 + i,
                "created_at": "2026-12-02T00:00:00Z",
            }
        )

    store = ChannelSQLiteStore(sim_dir)
    store.record_survey_responses_bulk(sim_id, rows)
    (sim_dir / "profiles_enriched.json").write_text(
        json.dumps({"profiles": [{"agent_id": i + 1} for i in range(6)]}),
        encoding="utf-8",
    )
    (proj_dir / "study_context.json").write_text(
        json.dumps(
            {
                "project_id": "proj_sf",
                "project_name": "Social Finder",
                "project_slug": "social_finder",
                "sector": "local_discovery",
                "domain_model_id": "local_discovery_marketplace",
                "business_model": "B2B2C",
                "confirmed": True,
                "geographic_scope": "Colombia",
                "survey_mode": "llm_agent",
                "survey_sample_size": 6,
                "pinned_provider": "nvidia_nim",
                "pinned_model": "qwen/qwen3.8-27b",
                "simulation_seed": 2026,
                "price_ladder_cop": [15000, 30000, 50000],
                "reference_price_cop": 30000,
                "monthly_opex_cop": 3000000,
                "unit_var_cost_cop": 8000,
                "unit_label": "suscripciones/mes",
                "value_proposition": "Directorio verificado de comercios locales con reseñas reales.",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    bundle = AnalyticsBundleBuilder().build(simulation_id=sim_id, sim_dir=sim_dir, project_dir=proj_dir, write_file=True)
    audit = bundle["data_audit"]
    assert audit["requested_mode"] == "llm_agent"
    assert audit["llm_run_status"] == "PARCIAL"
    assert audit["mode_breakdown"]["llm_agent"]["count"] == 4
    assert audit["mode_breakdown"]["llm_agent"]["pct"] == pytest.approx(66.67, abs=0.1)
    assert audit["mode_breakdown"]["rules_domain"]["count"] == 2
    assert audit["mode_breakdown"]["rules_domain"]["pct"] == pytest.approx(33.33, abs=0.1)

    repro = audit["run_reproducibility_snapshot"]
    assert repro["pinned_model"] == "qwen/qwen3.8-27b"
    assert repro["resolved_models"] == ["qwen/qwen3.8-27b"]
    assert repro["sample_size"] == 6
    assert repro["price_ladder_cop"] == [15000, 30000, 50000]
    assert "Bogotá, D.C." in repro["city_composition"]

    val = ReportValidator().validate(bundle, study_context=bundle["study_context"])
    v51 = next(r for r in val["rules"] if r["rule_id"] == "V-51")
    assert v51["passed"] is False
    assert "PARCIAL" in v51["cause"] or "fallback" in v51["cause"].lower()

    out = ReportBuilderV3().build_report(
        report_id="rep_p3",
        simulation_id=sim_id,
        bundle=bundle,
        study_context=bundle["study_context"],
        output_dir=rep_dir,
    )
    md = out["markdown_content"]
    assert "PARCIAL" in md
    assert "llm_agent=4" in md or "66.7%" in md
    assert "qwen/qwen3.8-27b" in md


def test_punto4_social_finder_explicit_domain_vs_general_service_no_name_matching() -> None:
    """Social Finder NUNCA recibe dominio por parecido de nombre; solo por clave explícita o fallback general_service (Grado D)."""
    # Sin sector/domain_model_id -> cae en general_service con techo Grado D
    implicit = _extract_domain_profile({"project_name": "Social Finder"})
    assert implicit["domain"] == "general_service"
    assert implicit["no_domain_model"] is True
    assert implicit["is_fallback_general_service"] is True
    assert implicit["confidence_ceiling"] == "Grado D"

    # Con clave explícita de Social Finder / directorio local -> resuelve local_discovery_marketplace
    explicit = _extract_domain_profile(
        {"project_name": "Social Finder", "sector": "local_discovery"}
    )
    assert explicit["domain"] == "local_discovery_marketplace"
    assert explicit["no_domain_model"] is False
    assert explicit["is_fallback_general_service"] is False
    assert explicit["assumption"] is True

    # StudyContext guarda domain_model_resolution explícito
    sctx = extract_and_build_study_context(
        project_id="proj_sf_ctx",
        project_name_hint="Social Finder",
        extracted_text="Social Finder es un directorio de descubrimiento comercial local y promociones de barrio.",
        simulation_requirement="Evaluar adopción de Social Finder en Bogotá",
        save=False,
    )
    assert "domain_model_resolution" in sctx
    res_meta = sctx["domain_model_resolution"]
    assert res_meta["resolved_domain"] in ("local_discovery_marketplace", "general_service")
    assert "confidence_ceiling" in res_meta
    assert "assumptions" in res_meta
