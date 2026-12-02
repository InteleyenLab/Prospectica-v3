"""Pruebas integrales E2E de Fase 6 (Gate G6): Marca Prospéctica Inc., NEXO 7 Etapas, Consumo Masivo CO y no regresión."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from app import create_app
from app.channels import CANONICAL_CHANNEL_IDS
from app.channels.engine import ChannelSimulationEngine
from app.config import Config
from app.config_brand import BRAND_NAME, BRAND_REPORT_HEADER, BRAND_SLUG
from app.services.analytics import AnalyticsBundleBuilder
from app.services.context_fusion import ContextFusionService
from app.services.demographic_sampler import DemographicSampler
from app.services.multimodal_extractor import MultimodalExtractor
from app.services.oasis_profile_generator import OasisProfileGenerator
from app.services.report_agent_v2 import ReportAgentV2, verify_numeric_consistency
from app.services.survey_engine import SurveyEngine
from app.services.zep_entity_reader import EntityNode
from app.swarm import SwarmOrchestrator
from country_packs import get_country_pack, list_country_packs


ROOT_DIR = Path(__file__).resolve().parents[2]
NEXO_PROJECT_DIR = ROOT_DIR / "backend" / "uploads" / "projects" / "proj_047fbadfa161"


def test_brand_migration_and_country_packs_configuration():
    assert BRAND_NAME == "Prospéctica Inc."
    assert BRAND_SLUG == "prospectica"
    assert "Prospéctica Inc." in BRAND_REPORT_HEADER

    packs = {p["country_code"]: p for p in list_country_packs()}
    assert packs["co"]["status"] == "active"
    assert packs["mx"]["status"] == "planned"
    assert get_country_pack("co").currency == "COP"


def test_e2e_case2_consumo_masivo_vitalguayaba_colombia(tmp_path: Path):
    target_cities = ["11001", "05001", "76001", "08001", "68001", "52001", "27001"]
    target_strata = ["E1", "E2", "E3", "E4", "E5"]

    allocs = DemographicSampler("co").sample_allocations(
        count=35,
        country_code="co",
        target_cities=target_cities,
        target_strata=target_strata,
    )
    assert len(allocs) == 35
    sampled_codes = {a.divipola_code for a in allocs}
    assert "52001" in sampled_codes  # Pasto
    assert "27001" in sampled_codes  # Quibdó

    sim_id = "sim_vitalguayaba_co"
    sim_dir = tmp_path / "simulations" / sim_id
    sim_dir.mkdir(parents=True, exist_ok=True)
    survey = SurveyEngine("co").run_survey(
        simulation_id=sim_id,
        sim_dir=sim_dir,
        sample_size=300,
        target_cities=target_cities,
        target_strata=target_strata,
        use_llm=False,
    )
    assert survey["completed_n"] == 300

    ch_summary = ChannelSimulationEngine(sim_id, sim_dir, country_code="co").run_rounds(
        enabled_channels=["street_survey", "whatsapp_1on1", "radio", "tv", "focus_group", "tiktok"],
        rounds=2,
        study_context={"topic_short": "VitalGuayaba bebida funcional 300ml"},
    )
    assert ch_summary["totals"]["events"] >= 12

    bundle = AnalyticsBundleBuilder().build(
        simulation_id=sim_id,
        sim_dir=sim_dir,
        country_code="co",
        write_file=True,
    )
    assert 90.0 <= bundle["data_audit"]["db_coverage_pct"] <= 100.0

    with patch.object(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path / "simulations")), patch.object(
        Config, "UPLOAD_FOLDER", str(tmp_path)
    ):
        rep = ReportAgentV2(use_llm=False).generate_report(
            report_id="report_vitalguayaba_co",
            simulation_id=sim_id,
            simulation_requirement="Validación consumo masivo VitalGuayaba en 7 ciudades CO",
            bundle=bundle,
        )
        assert len(rep["chapters"]) == 12
        assert rep["manifest"]["brand"] != "Prospéctica Inc."
        assert "vitalguayaba" in rep["manifest"]["brand"].lower()
