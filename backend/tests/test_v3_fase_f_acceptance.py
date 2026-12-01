"""Pruebas de aceptación Fase F (Sesión F1: F-01, F-06, F-07)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import yaml

from app import create_app
from app.config import Config


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_t24_frontend_sends_auth_via_server_proxy():
    """T-24 (F-01 / N-04): El proxy del servidor inyecta X-API-Key sin exponerla en frontend/src y Docker sirve UI+API."""
    vite_cfg = (REPO_ROOT / "frontend" / "vite.config.js").read_text(encoding="utf-8")
    assert "X-API-Key" in vite_cfg, "vite.config.js debe inyectar X-API-Key en el proxy /api"
    assert "VITE_API_KEY" not in vite_cfg, "La clave de API nunca debe llevar prefijo VITE_"

    for src_file in (REPO_ROOT / "frontend" / "src").rglob("*"):
        if src_file.is_file() and src_file.suffix in {".js", ".ts", ".vue"}:
            txt = src_file.read_text(encoding="utf-8")
            assert "VITE_API_KEY" not in txt, f"Clave pública VITE_API_KEY prohibida en {src_file}"

    nginx_tpl = REPO_ROOT / "docker" / "nginx.conf.template"
    assert nginx_tpl.exists(), "Debe existir docker/nginx.conf.template"
    nginx_text = nginx_tpl.read_text(encoding="utf-8")
    assert "listen 3000" in nginx_text
    assert "/app/frontend/dist" in nginx_text
    assert "proxy_set_header X-API-Key" in nginx_text
    assert "127.0.0.1:5001" in nginx_text

    entrypoint = REPO_ROOT / "docker" / "entrypoint.sh"
    assert entrypoint.exists(), "Debe existir docker/entrypoint.sh"
    ep_text = entrypoint.read_text(encoding="utf-8")
    assert "gunicorn" in ep_text and "nginx" in ep_text

    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "nginx" in dockerfile
    assert "entrypoint.sh" in dockerfile


def test_t25_ci_triggers_on_push_and_runs_full_suite():
    """T-25 (F-06 / N-05): El CI debe dispararse en push y pull_request y ejecutar toda la suite no-local_data."""
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    assert ci_path.exists()
    ci_raw = ci_path.read_text(encoding="utf-8")
    ci_data = yaml.safe_load(ci_raw)

    # PyYAML interpreta 'on' como True en YAML 1.1
    triggers = ci_data.get("on") if "on" in ci_data else ci_data.get(True)
    if isinstance(triggers, dict):
        trigger_names = set(triggers.keys())
    elif isinstance(triggers, list):
        trigger_names = set(triggers)
    else:
        trigger_names = {str(triggers)}

    assert "push" in trigger_names, "ci.yml debe dispararse en push"
    assert "pull_request" in trigger_names, "ci.yml debe dispararse en pull_request"

    backend_steps = ci_data["jobs"]["backend-hermetic-tests"]["steps"]
    run_cmds = "\n".join(str(s.get("run") or "") for s in backend_steps)
    assert 'not local_data' in run_cmds
    assert "test_v3_*.py" not in run_cmds, "ci.yml debe ejecutar toda la suite no-local_data, no solo test_v3_*.py"


def test_t21_no_keyword_branching_and_domain_yaml_with_live_llm_sensitivity(tmp_path: Path):
    """T-21 (F-05 / N-01): Sin if/else por palabras clave de idea; domain_models.yaml con assumption:true y sensibilidad real vía LLM."""
    yaml_path = REPO_ROOT / "backend" / "country_packs" / "co" / "domain_models.yaml"
    assert yaml_path.exists(), "Debe existir backend/country_packs/co/domain_models.yaml"
    dm_data = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or {}
    models = dm_data.get("domain_models") or {}
    assert "general_service" in models
    for mid, spec in models.items():
        assert spec.get("assumption") is True, f"Modelo {mid} debe declarar assumption: true"
        assert str(spec.get("justification") or "").strip(), f"Modelo {mid} debe declarar justification"
        assert str(spec.get("source") or "").strip(), f"Modelo {mid} debe declarar source"

    runner_src = (REPO_ROOT / "backend" / "app" / "services" / "agent_survey_runner.py").read_text(encoding="utf-8")
    for forbidden_branch in ("is_fintech_escrow", "is_pet_care", "is_saas_b2b", "is_mobility"):
        assert forbidden_branch not in runner_src, f"Ramificación por palabras clave prohibida (Regla 15): {forbidden_branch}"

    from app.services.survey_engine import SurveyEngine

    unseen_ideas = [
        "Clases de yoga en vivo",
        "Bicicletas eléctricas por horas",
        "Suscripción de café de origen",
        "Taller de cerámica artesanal",
        "Guardería nocturna infantil",
        "Reparación de electrodomésticos a domicilio",
    ]
    ladder = [5000, 12000, 25000, 45000, 80000]

    # 1. Sin modelo específico en domain_models.yaml -> general_service etiquetado "sin modelo de dominio" y grado máximo D
    res_rules = SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_t21_nodom",
        sim_dir=tmp_path / "nodom",
        sample_size=24,
        study_topic=unseen_ideas[0],
        price_ladder=ladder,
        study_context={"project_name": unseen_ideas[0], "sector": "bienestar_personal"},
        mode="rules_domain",
        seed=1234,
    )
    assert res_rules.get("domain_label") == "sin modelo de dominio"
    assert res_rules.get("confidence_ceiling") == "D"

    # 2. Con live LLM sensible a la idea -> >= 4 huellas distintas entre las 6 ideas no vistas
    class IdeaSensitiveGateway:
        def __init__(self, slot_idx: int = 0):
            self.slot_idx = slot_idx
            self.last_audit_metadata = {}

        def chat_json(self, *, messages, temperature=0.45, max_tokens=700, seed=42):
            prompt_txt = json.dumps(messages, ensure_ascii=False)
            h = int(hashlib.sha256(f"{seed}:{prompt_txt}".encode("utf-8")).hexdigest()[:8], 16)
            nps = (h % 9) + 1
            pain = 2 + (h % 8)
            trust = 2 + ((h >> 4) % 8)
            base_p = 8000 + ((h % 6) * 5000)
            self.last_audit_metadata = {
                "provider": "mock_gateway",
                "model": "mock-sensitive-model",
                "model_family": "mock_family",
                "prompt_hash": hashlib.sha256(prompt_txt.encode("utf-8")).hexdigest()[:16],
                "pii_redacted": False,
            }
            return {
                "pain_score": pain,
                "trust_score": trust,
                "nps_score": nps,
                "awareness": 1,
                "consideration": 1 if nps >= 4 else 0,
                "purchase_intent_0_10": nps,
                "vw_too_cheap": float(base_p * 0.4),
                "vw_cheap": float(base_p * 0.7),
                "vw_expensive": float(base_p * 1.15),
                "vw_too_expensive": float(base_p * 1.6),
                "gg_grid": {str(p): round(max(0.05, min(0.95, (base_p * 1.3) / max(1.0, p) * 0.35)), 3) for p in ladder},
                "main_objection": f"reparo_{h % 997}",
                "verbatim_response": f"Evaluación real sobre la idea #{h % 997}",
            }

    from app.services.agent_survey_runner import AgentSurveyRunner
    from app.services.demographic_sampler import DemographicSampler

    allocs = DemographicSampler("co").sample_allocations(count=18, seed=1234)
    fingerprints = set()
    for idx, idea in enumerate(unseen_ideas):
        gw = IdeaSensitiveGateway(idx)
        runner = AgentSurveyRunner(llm_gateway=gw, use_live_llm=True)
        recs = []
        for s_i, alloc in enumerate(allocs):
            from app.services.agent_survey_runner import RespondentTask
            task = RespondentTask(
                allocation=alloc,
                study_context={"project_name": idea, "topic_short": idea, "sector": "general"},
                price_ladder=ladder,
                seed=1234 + s_i,
                slot_index=s_i,
                model_name="pending",
                model_family="pending",
            )
            recs.append(runner.evaluate_task(task))
        avg_nps = round(sum(r["nps_score"] for r in recs) / len(recs), 3)
        curve = tuple(round(sum(r["gg_grid"][str(p)] for r in recs) / len(recs), 3) for p in ladder)
        fingerprints.add((avg_nps, curve))

    assert len(fingerprints) >= 4, f"Se esperaban >= 4 huellas distintas, se obtuvieron {len(fingerprints)}"


def test_t22_label_honesty_and_v46_validator():
    """T-22 (F-02 / F-03 / N-03): Sin LLM real, no se etiqueta llm_agent ni se inventa model_name/prompt_hash; V-46 bloquea fraude."""
    from app.services.agent_survey_runner import AgentSurveyRunner, RespondentTask
    from app.services.demographic_sampler import DemographicSampler
    from app.services.validators import ReportValidator
    from tests.test_v3_fase_a_acceptance import _minimal_bundle

    alloc = DemographicSampler("co").sample_allocations(count=3, seed=99)[0]
    task = RespondentTask(
        allocation=alloc,
        study_context={"project_name": "Servicio Test", "sector": "general"},
        price_ladder=[10000, 20000, 35000, 50000],
        seed=99,
        slot_index=0,
        model_name="nvidia/nemotron-3.5-lightning-30b-a3b",
        model_family="nvidia_nemotron",
    )
    runner = AgentSurveyRunner(use_live_llm=False)
    rec = runner.evaluate_task(task)
    assert rec["generation_mode"] == "rules_domain"
    assert rec["generation_mode"] != "llm_agent"
    assert rec["model_name"] == "none"
    assert rec["model_family"] == "none"
    assert rec["prompt_hash"] is None

    # V-46 debe bloquear un bundle que se autodenomine llm_agent sin procedencia verificable
    bundle, sctx = _minimal_bundle()
    bundle["generation_mode"] = "llm_agent"
    bundle["data_audit"]["generation_mode"] = "llm_agent"
    bundle["data_audit"]["models_used"] = ["none"]
    bundle["data_audit"]["prompt_hashes_present"] = False
    bundle["data_audit"]["llm_verified_records"] = 0

    val = ReportValidator().validate(bundle=bundle, study_context=sctx)
    v46 = next((r for r in val["rules"] if r["rule_id"] == "V-46"), None)
    assert v46 is not None, "Debe existir regla V-46 en ReportValidator"
    assert v46["severity"] == "BLOQUEO"
    assert v46["passed"] is False


def test_t23_api_uses_v2_engine(tmp_path: Path):
    """T-23 (F-04 / N-02): POST /api/swarm/<sim_id>/survey/run con mode=rules_domain/agents usa PersonaEngineV2."""
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()
    headers = {"X-API-Key": Config.API_KEY}

    with patch.object(Config, "OASIS_SIMULATION_DATA_DIR", str(tmp_path)):
        for mode_req in ("rules_domain", "agents"):
            sim_id = f"sim_t23_{mode_req}"
            resp = client.post(
                f"/api/swarm/{sim_id}/survey/run",
                headers=headers,
                json={"sample_size": 12, "mode": mode_req, "sync": True},
            )
            assert resp.status_code == 200, resp.get_data(as_text=True)
            res = resp.get_json()["data"]["result"]
            assert res["persona_engine_version"] == "v2"
            assert res["generation_mode"] == "rules_domain"

