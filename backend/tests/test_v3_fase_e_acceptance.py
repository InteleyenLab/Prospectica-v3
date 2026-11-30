"""Pruebas de aceptación de Fase E — 'Producción, gobernanza, dependencias y CI hermético' (§26).

Escritas primero (TDD): deben FALLAR antes de implementar los tickets de la Fase E.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from app.config import Config
from app.services import compliance, report_agent_v2
from app.services.report_agent import ReportAgent
import country_packs
from tests.test_v3_phase0 import _build_valid_bundle, _valid_calibration


def test_t19_hermetic_v3_report_without_zep_api_key_or_uploads(tmp_path: Path, monkeypatch):
    """T-19 / E-4 (R-17, R-18): Flujo V3 corre herméticamente sin ZEP_API_KEY ni uploads/ y sin mensajes en chino."""
    monkeypatch.setattr(Config, "ZEP_API_KEY", None)
    monkeypatch.setattr(Config, "ZEP_REQUIRED", False, raising=False)
    monkeypatch.delenv("ZEP_API_KEY", raising=False)
    monkeypatch.setattr(Config, "SECRET_KEY", Config.SECRET_KEY or "ci-secret")
    monkeypatch.setattr(Config, "API_KEY", Config.API_KEY or "ci-api-key")
    monkeypatch.setattr(Config, "LLM_API_KEY", Config.LLM_API_KEY or "ci-llm-key")
    monkeypatch.setattr(Config, "UPLOAD_FOLDER", str(tmp_path / "uploads"))

    errors = Config.validate()
    assert not any("ZEP_API_KEY" in e for e in errors), f"Zep debería ser opcional en V3: {errors}"
    assert not any(re.search(r"[\u4e00-\u9fff]", e) for e in errors), f"Mensajes con chino residual: {errors}"

    bundle, _ = _build_valid_bundle()
    monkeypatch.setattr(
        report_agent_v2.ReportAgentV2,
        "_ensure_analytics_bundle",
        lambda self, sim_id: bundle,
    )

    agent = ReportAgent(
        graph_id="g_t19",
        simulation_id="sim_p0_valid",
        simulation_requirement="Validar COFRE",
    )
    report = agent.generate_report(
        report_id="rep_t19",
        use_v2=True,
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=_valid_calibration(),
    )
    assert report.outline is not None
    assert len(report.outline.sections) == 18


def test_e4_pyproject_requires_python_and_pinned_zep():
    """E-4 (R-17): requires-python compatible con camel-oasis (<3.12) y zep-cloud==3.25.0 fijado."""
    root = Path(__file__).resolve().parents[2]
    pyproject_text = (root / "backend" / "pyproject.toml").read_text(encoding="utf-8")
    assert 'requires-python = ">=3.11,<3.12"' in pyproject_text
    assert '"zep-cloud==3.25.0"' in pyproject_text
    assert "local_data" in pyproject_text


def test_e1_multi_tenant_audit_and_retention_policy(tmp_path: Path):
    """E-1 (R-07): Auditoría multi-tenant por rol y política ejecutable de retención."""
    assert hasattr(compliance, "record_access_audit")
    assert hasattr(compliance, "enforce_retention_policy")

    compliance.record_consent(
        project_id="proj_e1",
        accepted_privacy=True,
        accepted_synthetic_nature=True,
        no_unnecessary_pii=True,
        actor_name="Analista Demo",
        project_dir=tmp_path,
    )

    evt = compliance.record_access_audit(
        project_dir=tmp_path,
        tenant_id="tenant_acme",
        actor="user_admin_1",
        role="admin",
        action="REPORT_EXPORT_PDF",
    )
    assert evt["tenant_id"] == "tenant_acme"
    assert evt["role"] == "admin"
    assert evt["action"] == "REPORT_EXPORT_PDF"
    assert "timestamp" in evt

    audit_path = tmp_path / "access_audit.jsonl"
    assert audit_path.exists()
    lines = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines) >= 1 and lines[0]["tenant_id"] == "tenant_acme"

    stale_file = tmp_path / "stale_cache.json"
    stale_file.write_text('{"old": true}', encoding="utf-8")
    old_ts = time.time() - (120 * 86400)
    os.utime(stale_file, (old_ts, old_ts))

    recent_file = tmp_path / "recent_note.json"
    recent_file.write_text('{"fresh": true}', encoding="utf-8")

    ret_res = compliance.enforce_retention_policy(tmp_path, retention_days=90, dry_run=False)
    assert not stale_file.exists()
    assert recent_file.exists()
    assert audit_path.exists()
    assert (tmp_path / "compliance_consent.json").exists()
    assert "stale_cache.json" in ret_res["deleted_files"]


def test_e7_country_packs_mx_pe_cl_not_published_as_active():
    """E-7 (R-19): MX/PE/CL siguen marcados como planned/no listos y only_active devuelve solo Colombia."""
    assert hasattr(country_packs, "validate_country_pack_readiness")
    for code in ("mx", "pe", "cl"):
        readiness = country_packs.validate_country_pack_readiness(code)
        assert readiness["status"] == "planned"
        assert readiness["ready"] is False
        assert len(readiness["missing_requirements"]) >= 1

    active_packs = country_packs.list_country_packs(only_active=True)
    assert [p["country_code"] for p in active_packs] == ["co"]

    all_packs = country_packs.list_country_packs()
    assert {"co", "mx", "pe", "cl"}.issubset({p["country_code"] for p in all_packs})


def test_e2_e5_ci_workflow_hermetic_and_legacy_workflows_removed():
    """E-2/E-5 (R-05, R-18): CI propio en Python 3.11 sin workflows heredados ni publicación a mirofish."""
    root = Path(__file__).resolve().parents[2]
    wf_dir = root / ".github" / "workflows"
    ci_yml = wf_dir / "ci.yml"
    assert ci_yml.exists()
    ci_text = ci_yml.read_text(encoding="utf-8")
    assert "3.11" in ci_text
    assert "pytest" in ci_text
    assert not (wf_dir / "update-star-history.yml").exists()

    docker_wf = (wf_dir / "docker-image.yml").read_text(encoding="utf-8")
    assert "mirofish" not in docker_wf.lower()
