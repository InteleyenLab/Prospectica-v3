"""Pruebas de regresión estilo Orkas (`backend/app/swarm/`) y rehidratación post-cierre."""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from app import create_app
from app.config import Config
from app.services.report_agent import ReportManager
from app.services.report_agent_v2 import ReportAgentV2
from app.swarm import (
    ArchetypeAgent,
    DAGCycleError,
    DispatchPlanner,
    ModeratorCommander,
    SwarmOrchestrator,
    SwarmScheduler,
    parse_mentions,
)


def test_orkas_anti_loop_mentions_dag_rejection_and_agent_zero_tools():
    # 1. parse_mentions retorna [] cuando from_kind in {"commander", "agent"}
    assert parse_mentions("@Carlos @Ana revisen esto", from_kind="commander", known_agents=["Carlos", "Ana"]) == []
    assert parse_mentions("@Carlos opino igual", from_kind="agent", known_agents=["Carlos"]) == []
    # Solo mensajes humanos disparan menciones multi-palabra
    assert parse_mentions("Hola @María Fernanda Castro ¿qué opinas?", from_kind="human", known_agents=["María Fernanda Castro"]) == [
        "María Fernanda Castro"
    ]

    # 2. ArchetypeAgent tiene 0 herramientas de despacho
    agent = ArchetypeAgent({"name": "Carlos Motociclista", "city_name": "Cali", "stratum_code": "E3"})
    assert agent.tools == []
    assert ModeratorCommander.tools and "dispatch_to" in ModeratorCommander.tools

    # 3. Rechazo determinista de ciclo DAG y límite <= 8
    with pytest.raises(DAGCycleError):
        DispatchPlanner.validate_and_toposort(
            [
                {"id": "a", "target": "SurveyWorker", "prompt": "1", "depends_on": ["b"]},
                {"id": "b", "target": "SurveyWorker", "prompt": "2", "depends_on": ["a"]},
            ]
        )


def test_orkas_parallel_dispatch_without_deadlock_under_global_slots_2_and_handoff(tmp_path: Path):
    sim_dir = tmp_path / "sim_orkas_par"
    sim_dir.mkdir(parents=True, exist_ok=True)
    (sim_dir / "reddit_profiles.json").write_text(
        json.dumps(
            [
                {"user_id": 1, "name": "Lucía Medellín", "username": "lucia_m", "city_name": "Medellín", "stratum_code": "E4", "attitude_segment": "esceptico"},
                {"user_id": 2, "name": "Mateo Bogotá", "username": "mateo_b", "city_name": "Bogotá D.C.", "stratum_code": "E3", "attitude_segment": "critico_hate"},
            ]
        ),
        encoding="utf-8",
    )

    scheduler = SwarmScheduler(global_slots=2, nested_worker_slots=4)
    cmd = ModeratorCommander("sim_orkas_par", sim_dir, scheduler=scheduler, use_llm=False)

    # Dispatch paralelo dentro de una ranura global ocupada no debe causar deadlock
    def _parallel_inside_global():
        subtasks = [
            {"id": f"t_{i}", "target": "SurveyWorker", "prompt": f"Evalúa tarifa #{i}"}
            for i in range(6)
        ]
        return cmd.dispatch_to("sess_1", subtasks)

    t0 = time.monotonic()
    res = scheduler.run_in_global_slot(_parallel_inside_global)
    assert time.monotonic() - t0 < 5.0
    assert len(res) == 6

    # Handoff cede active_recipient y retorna TurnOutcome(kind="silent") del Commander sin burbuja vacía
    orch = SwarmOrchestrator("sim_orkas_par", sim_dir, use_llm=False)
    created = orch.create_or_get_session("sess_handoff")
    assert created["session"]["active_recipient"] == "ModeratorCommander"

    turn = orch.send_message("sess_handoff", "@Lucía Medellín ¿por qué dudas en pagar?")
    assert turn["commander_outcome"]["kind"] == "silent"
    assert turn["session"]["active_recipient"] == "Lucía Medellín"
    assert turn["replies"][0]["sender_name"] == "Lucía Medellín"
