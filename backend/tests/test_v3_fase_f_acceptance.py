"""Pruebas de aceptación Fase F (Sesión F1: F-01, F-06, F-07)."""

from __future__ import annotations

from pathlib import Path
import yaml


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
