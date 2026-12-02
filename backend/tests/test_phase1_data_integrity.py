"""Pruebas TDD de Fase 1: integridad de datos, conciliación, definición de texto analizado y Wilson."""

from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.data_loader import DataLoader, LoadedSimulationData
from app.services.analytics.qualitative_coder import QualitativeCoder
from app.services.analytics.weighting_and_stats import WeightingAndStatsEngine
from app.services.report_builder_v3 import ReportBuilderV3


def _create_channels_db(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE channel_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id TEXT,
            actor_agent_id INTEGER,
            actor_name TEXT,
            city_divipola TEXT,
            city_name TEXT,
            stratum_code TEXT,
            region_macro TEXT,
            attitude_segment TEXT,
            channel_id TEXT,
            round_num INTEGER,
            simulated_hour INTEGER,
            action_type TEXT,
            content_text TEXT,
            sentiment_score REAL,
            objection_tag TEXT,
            is_friction INTEGER,
            metadata_json TEXT,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE whatsapp_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id TEXT,
            session_key TEXT,
            actor_agent_id INTEGER,
            actor_name TEXT,
            city_divipola TEXT,
            city_name TEXT,
            stratum_code TEXT,
            region_macro TEXT,
            round_num INTEGER,
            message_role TEXT,
            message_type TEXT,
            content_text TEXT,
            audio_transcript TEXT,
            duration_sec INTEGER,
            payment_friction_tag TEXT,
            objection_tag TEXT,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE focus_group_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id TEXT,
            session_id TEXT,
            block_name TEXT,
            round_num INTEGER,
            turn_index INTEGER,
            actor_agent_id INTEGER,
            actor_name TEXT,
            city_divipola TEXT,
            city_name TEXT,
            stratum_code TEXT,
            region_macro TEXT,
            attitude_segment TEXT,
            content_text TEXT,
            objection_tag TEXT,
            consensus_signal REAL,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE survey_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id TEXT,
            respondent_id TEXT,
            actor_agent_id INTEGER,
            channel_origin TEXT,
            status TEXT,
            city_divipola TEXT,
            city_name TEXT,
            region_macro TEXT,
            stratum_code TEXT,
            wealth_tier_norm INTEGER,
            age INTEGER,
            gender TEXT,
            dynamic_study_role TEXT,
            attitude_segment TEXT,
            pain_score INTEGER,
            trust_score INTEGER,
            nps_score INTEGER,
            csat_score INTEGER,
            ces_score INTEGER,
            vw_too_cheap REAL,
            vw_cheap REAL,
            vw_expensive REAL,
            vw_too_expensive REAL,
            nms_intent_cheap INTEGER,
            nms_intent_expensive INTEGER,
            gg_grid_json TEXT,
            preferred_channel TEXT,
            main_objection TEXT,
            verbatim_response TEXT,
            respondent_weight REAL,
            generation_mode TEXT,
            awareness INTEGER,
            consideration INTEGER,
            purchase_intent_0_10 INTEGER,
            model_name TEXT,
            model_family TEXT,
            prompt_hash TEXT,
            seed_used INTEGER,
            created_at TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE media_exposures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_id TEXT,
            channel_id TEXT,
            round_num INTEGER,
            simulated_hour INTEGER,
            actor_agent_id INTEGER,
            actor_name TEXT,
            city_divipola TEXT,
            stratum_code TEXT,
            region_macro TEXT,
            piece_format TEXT,
            time_slot TEXT,
            recall_score REAL,
            comprehension_score REAL,
            credibility_score REAL,
            prohibited_promise_rejected INTEGER,
            reaction_text TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def _seed_sample_sim(sim_dir: Path, sim_id: str = "sim_phase1") -> None:
    sim_dir.mkdir(parents=True, exist_ok=True)
    profiles = [
        {"agent_id": i, "name": f"Agente {i}", "city_name": "Bogotá, D.C.", "stratum_code": "E3"}
        for i in range(1, 5)
    ]
    (sim_dir / "profiles_enriched.json").write_text(
        json.dumps({"profiles": profiles}, ensure_ascii=False), encoding="utf-8"
    )
    db_path = sim_dir / "simulation_channels.db"
    _create_channels_db(db_path)
    conn = sqlite3.connect(str(db_path))
    # 3 eventos: 2 válidos + 1 vacío
    conn.execute(
        "INSERT INTO channel_events (simulation_id, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, attitude_segment, channel_id, round_num, simulated_hour, action_type, content_text, sentiment_score, objection_tag) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, 1, "Ana", "11001", "Bogotá, D.C.", "E3", "Centro", "promotor", "whatsapp_1on1", 1, 10, "MSG", "Me interesa el respaldo del pago", 0.6, None),
    )
    conn.execute(
        "INSERT INTO channel_events (simulation_id, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, attitude_segment, channel_id, round_num, simulated_hour, action_type, content_text, sentiment_score, objection_tag) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, 2, "Luis", "05001", "Medellín", "E2", "Antioquia", "esceptico", "facebook_groups", 1, 11, "POST", "No confío en pagos adelantados sin soporte", -0.5, "desconfianza_pago"),
    )
    conn.execute(
        "INSERT INTO channel_events (simulation_id, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, attitude_segment, channel_id, round_num, simulated_hour, action_type, content_text, sentiment_score, objection_tag) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, 3, "Vacío", "11001", "Bogotá, D.C.", "E3", "Centro", "neutral", "instagram", 1, 12, "POST", "   ", 0.0, None),
    )
    # 4 encuestas: 2 completed (1 con verbatim, 1 sin verbatim), 1 refused, 1 time_pressure
    conn.execute(
        "INSERT INTO survey_responses (simulation_id, respondent_id, actor_agent_id, channel_origin, status, city_divipola, city_name, region_macro, stratum_code, wealth_tier_norm, age, gender, dynamic_study_role, attitude_segment, pain_score, trust_score, nps_score, csat_score, ces_score, vw_too_cheap, vw_cheap, vw_expensive, vw_too_expensive, nms_intent_cheap, nms_intent_expensive, gg_grid_json, preferred_channel, main_objection, verbatim_response, respondent_weight, generation_mode, awareness, consideration, purchase_intent_0_10) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "r1", 1, "street_survey", "completed", "11001", "Bogotá, D.C.", "Centro", "E3", 3, 30, "female", "Comprador", "promotor", 8, 7, 9, 5, 6, 5000, 12000, 25000, 40000, 4, 2, '{"5000": 0.9, "25000": 0.6}', "whatsapp_1on1", "precio_tarifa", "Lo usaría si el soporte responde rápido", 1.0, "rules_domain", 1, 1, 8),
    )
    conn.execute(
        "INSERT INTO survey_responses (simulation_id, respondent_id, actor_agent_id, channel_origin, status, city_divipola, city_name, region_macro, stratum_code, wealth_tier_norm, age, gender, dynamic_study_role, attitude_segment, pain_score, trust_score, nps_score, csat_score, ces_score, vw_too_cheap, vw_cheap, vw_expensive, vw_too_expensive, nms_intent_cheap, nms_intent_expensive, gg_grid_json, preferred_channel, main_objection, verbatim_response, respondent_weight, generation_mode, awareness, consideration, purchase_intent_0_10) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "r2", 2, "street_survey", "completed", "05001", "Medellín", "Antioquia", "E2", 2, 28, "male", "Vendedor", "esceptico", 6, 4, 4, 3, 4, 4000, 10000, 20000, 35000, 3, 1, '{"5000": 0.7, "25000": 0.3}', "whatsapp_1on1", "desconfianza_pago", "", 1.0, "rules_domain", 1, 0, 3),
    )
    conn.execute(
        "INSERT INTO survey_responses (simulation_id, respondent_id, actor_agent_id, channel_origin, status, city_divipola, city_name, region_macro, stratum_code, wealth_tier_norm, age, gender, dynamic_study_role, attitude_segment, pain_score, trust_score, nps_score, csat_score, ces_score, vw_too_cheap, vw_cheap, vw_expensive, vw_too_expensive, nms_intent_cheap, nms_intent_expensive, gg_grid_json, preferred_channel, main_objection, verbatim_response, respondent_weight, generation_mode, awareness, consideration, purchase_intent_0_10) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "r3", 3, "street_survey", "refused", "11001", "Bogotá, D.C.", "Centro", "E3", 3, 40, "male", "Vendedor", "critico_hate", 5, 2, 1, 1, 2, 3000, 8000, 15000, 25000, 2, 1, '{"5000": 0.2}', "whatsapp_1on1", "desconfianza_pago", "No respondo encuestas de apps nuevas", 1.0, "rules_domain", 1, 0, 1),
    )
    conn.execute(
        "INSERT INTO survey_responses (simulation_id, respondent_id, actor_agent_id, channel_origin, status, city_divipola, city_name, region_macro, stratum_code, wealth_tier_norm, age, gender, dynamic_study_role, attitude_segment, pain_score, trust_score, nps_score, csat_score, ces_score, vw_too_cheap, vw_cheap, vw_expensive, vw_too_expensive, nms_intent_cheap, nms_intent_expensive, gg_grid_json, preferred_channel, main_objection, verbatim_response, respondent_weight, generation_mode, awareness, consideration, purchase_intent_0_10) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "r4", 4, "street_survey", "time_pressure", "76001", "Santiago de Cali", "Pacífico", "E4", 4, 35, "female", "Comprador", "neutral", 5, 5, 6, 3, 5, 5000, 10000, 20000, 30000, 3, 2, '{"5000": 0.5}', "whatsapp_1on1", "friccion_proceso", "No tengo tiempo hoy", 1.0, "rules_domain", 1, 0, 2),
    )
    # 2 whatsapp: 1 con texto, 1 con audio_transcript
    conn.execute(
        "INSERT INTO whatsapp_sessions (simulation_id, session_key, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, round_num, message_role, message_type, content_text, audio_transcript) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "s1", 1, "Ana", "11001", "Bogotá, D.C.", "E3", "Centro", 1, "user", "text", "Cómo me garantizan la devolución?", None),
    )
    conn.execute(
        "INSERT INTO whatsapp_sessions (simulation_id, session_key, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, round_num, message_role, message_type, content_text, audio_transcript) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "s2", 2, "Luis", "05001", "Medellín", "E2", "Antioquia", 1, "user", "audio", "", "Nota de voz: necesito soporte por WhatsApp"),
    )
    # 2 focus group: 1 válido, 1 vacío
    conn.execute(
        "INSERT INTO focus_group_turns (simulation_id, session_id, block_name, round_num, turn_index, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, attitude_segment, content_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "fg1", "confianza", 1, 0, 1, "Ana", "11001", "Bogotá, D.C.", "E3", "Centro", "promotor", "En mesa sí valoramos acuerdos escritos"),
    )
    conn.execute(
        "INSERT INTO focus_group_turns (simulation_id, session_id, block_name, round_num, turn_index, actor_agent_id, actor_name, city_divipola, city_name, stratum_code, region_macro, attitude_segment, content_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "fg1", "confianza", 1, 1, 2, "Luis", "05001", "Medellín", "E2", "Antioquia", "esceptico", ""),
    )
    # 2 media exposures: 1 válido, 1 vacío
    conn.execute(
        "INSERT INTO media_exposures (simulation_id, channel_id, round_num, simulated_hour, actor_agent_id, actor_name, city_divipola, stratum_code, region_macro, piece_format, time_slot, recall_score, comprehension_score, credibility_score, prohibited_promise_rejected, reaction_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "tv", 1, 20, 1, "Ana", "11001", "E3", "Centro", "spot", "prime", 0.7, 0.8, 0.7, 0, "El comercial explica bien los 5 pasos"),
    )
    conn.execute(
        "INSERT INTO media_exposures (simulation_id, channel_id, round_num, simulated_hour, actor_agent_id, actor_name, city_divipola, stratum_code, region_macro, piece_format, time_slot, recall_score, comprehension_score, credibility_score, prohibited_promise_rejected, reaction_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sim_id, "radio", 1, 8, 2, "Luis", "05001", "E2", "Antioquia", "cuña", "morning", 0.4, 0.5, 0.4, 0, None),
    )
    conn.commit()
    conn.close()


def test_empty_db_coverage_is_zero_not_100(tmp_path: Path) -> None:
    empty_sim = tmp_path / "sim_empty"
    empty_sim.mkdir()
    loaded = DataLoader().load("sim_empty", empty_sim)
    assert loaded.audit is not None
    assert loaded.audit.db_coverage_pct == 0.0
    assert loaded.audit.all_tables_coverage_pct == 0.0

    qual = QualitativeCoder().analyze(loaded)
    assert qual["reference_total_records"] == 0
    assert qual["total_texts_indexed"] == 0
    assert qual["corpus_coverage_pct"] == 0.0


def test_dataloader_reconciliation_unifies_received_included_excluded_analyzed(tmp_path: Path) -> None:
    sim_dir = tmp_path / "sim_phase1"
    _seed_sample_sim(sim_dir)
    loaded = DataLoader().load("sim_phase1", sim_dir)
    audit = loaded.audit
    assert audit is not None

    # Conteos exactos
    assert audit.total_agents_db == 4
    assert audit.agents_analyzed == 4
    assert audit.total_events_db == 3
    assert audit.events_analyzed == 2
    assert audit.total_surveys_db == 4
    assert audit.surveys_analyzed == 2
    assert audit.discarded_records_count == 3  # 1 evento vacío + 2 encuestas no completadas

    rec = audit.reconciliation
    assert set(("agents", "channel_events", "survey_responses", "whatsapp_sessions", "focus_group_turns", "media_exposures", "core_tables", "all_tables")).issubset(rec.keys())
    for key in ("agents", "channel_events", "survey_responses", "whatsapp_sessions", "focus_group_turns", "media_exposures"):
        row = rec[key]
        assert row["received"] == row["included"] + row["excluded"]
        assert row["included"] == row["analyzed"]
    assert rec["survey_responses"]["excluded"] == 2
    assert rec["channel_events"]["excluded"] == 1
    assert rec["focus_group_turns"]["excluded"] == 1
    assert rec["media_exposures"]["excluded"] == 1
    assert rec["core_tables"]["received"] == 11
    assert rec["core_tables"]["included"] == 8
    assert rec["core_tables"]["excluded"] == 3
    assert audit.db_coverage_pct == round(100.0 * 8 / 11, 2)


def test_qualitative_coder_calculates_real_coverage_and_excludes_non_completed(tmp_path: Path) -> None:
    sim_dir = tmp_path / "sim_phase1"
    _seed_sample_sim(sim_dir)
    loaded = DataLoader().load("sim_phase1", sim_dir)
    qual = QualitativeCoder().analyze(loaded)

    assert qual["text_definition"]
    assert qual["reference_total_records"] == 3 + 4 + 2 + 2 + 2  # 13 registros textuales potenciales
    # Válidos incluidos:
    # channel_events=2, survey_responses(completed + verbatim no vacío)=1, whatsapp=2, focus_group=1, media=1 => 7
    assert qual["total_texts_indexed"] == 7
    assert qual["excluded_records"] == 6
    assert qual["corpus_coverage_pct"] == round(100.0 * 7 / 13, 2)
    assert qual["corpus_coverage_pct"] < 100.0
    by_tbl = qual["reconciliation_by_table"]
    assert by_tbl["survey_responses"]["excluded"] == 3  # 2 no completadas + 1 completed sin verbatim
    assert by_tbl["whatsapp_sessions"]["analyzed"] == 2
    assert by_tbl["focus_group_turns"]["analyzed"] == 1
    assert by_tbl["media_exposures"]["analyzed"] == 1


def test_wilson_includes_sample_size_and_report_never_prints_n_zero(tmp_path: Path) -> None:
    sim_dir = tmp_path / "sim_phase1"
    _seed_sample_sim(sim_dir)
    loaded = DataLoader().load("sim_phase1", sim_dir)
    stats_out = WeightingAndStatsEngine("co").analyze(loaded.survey_responses)
    w = stats_out["wilson_high_nps_rate"]
    assert w["n"] == 2
    assert w["successes"] == 1
    assert w["ci_95_low"] > 0.0
    assert stats_out["sample_reconciliation"] == {
        "received": 4,
        "included_completed": 2,
        "excluded_non_completed": 2,
    }

    bundle = AnalyticsBundleBuilder().build(
        simulation_id="sim_phase1",
        sim_dir=sim_dir,
        write_file=False,
        study_context={
            "project_name": "TestFase1",
            "sector": "servicios",
            "geographic_scope": "Colombia",
            "reference_price_cop": 25000,
        },
    )
    out = ReportBuilderV3().build_report(
        report_id="rep_phase1",
        simulation_id="sim_phase1",
        bundle=bundle,
        output_dir=tmp_path / "rep_phase1",
    )
    md = out["markdown_content"]
    assert "Conciliación de Registros" in md
    assert "n=2" in md
    assert "n=0" not in md
    assert "([0.0%, 0.0%], n=0)" not in md
    assert "(0% del panel" not in md


def test_cofre_frozen_regression_reconciles_counts_and_metrics(tmp_path: Path) -> None:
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
    orig_bundle = json.loads((freeze_dir / "json" / "analytics_bundle.json").read_text(encoding="utf-8"))
    # Construir profiles_enriched.json con 49 perfiles mínimos para igualar la BD congelada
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
    audit = bundle["data_audit"]
    assert audit["total_surveys_db"] == 72
    assert audit["surveys_analyzed"] == 68
    assert audit["reconciliation"]["survey_responses"]["excluded"] == 4
    assert audit["reconciliation"]["channel_events"]["received"] == 136
    assert bundle["weighting_and_stats"]["wilson_high_nps_rate"]["n"] == 68
    assert bundle["qualitative_coding"]["reference_total_records"] > 0
    assert bundle["qualitative_coding"]["corpus_coverage_pct"] < 100.0

    # Verificar coherencia M24 y Wilson en el reporte reconstruido
    out = ReportBuilderV3().build_report(
        report_id="rep_cofre_phase1",
        simulation_id="sim_3aa3263fbedd",
        bundle=bundle,
        study_context=orig_bundle.get("study_context"),
        output_dir=tmp_path / "rep_cofre",
    )
    md = out["markdown_content"]
    assert "n=68" in md
    assert "n=0" not in md
    assert "([0.0%, 0.0%], n=0)" not in md
    assert "(0% del panel" not in md
    m24_rev = int(bundle["funnel_finance"]["projection_24m"]["monthly_m1_m24"][-1]["revenue"])
    assert f"COP {m24_rev:,}" in md
    assert "en el mes 24 para" in md
    assert f"ingreso mensual base de `COP {m24_rev:,}` en el mes 24" in md
    assert f"En el mes 24 base de **COFRE** (`fintech_escrow`), el ingreso alcanza `COP {m24_rev:,}`" in md
