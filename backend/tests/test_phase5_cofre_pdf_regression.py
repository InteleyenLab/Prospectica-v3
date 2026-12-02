"""Prueba de regresión PDF de Fase 5: regeneración COFRE verificada contra analytics_bundle.json con PyMuPDF."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import fitz
import pytest

from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.report_builder_v3 import ReportBuilderV3
from app.services.report_exporters import export_pdf


def test_phase5_regenerated_cofre_pdf_matches_bundle_and_blocks_publication(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    freeze_dir = repo_root / "frozen_runs" / "FREEZE-COFRE-20261201-sim_3aa3263fbedd"
    if not freeze_dir.exists():
        pytest.skip("Paquete congelado de COFRE no presente")

    sim_dir = tmp_path / "sim_3aa3263fbedd"
    proj_dir = tmp_path / "proj_8a3bfc69db31"
    rep_dir = tmp_path / "report_regen"
    sim_dir.mkdir(parents=True)
    proj_dir.mkdir(parents=True)
    rep_dir.mkdir(parents=True)

    shutil.copy2(freeze_dir / "sqlite" / "simulation_channels.db", sim_dir / "simulation_channels.db")
    shutil.copy2(freeze_dir / "sqlite" / "quant_store.sqlite", proj_dir / "quant_store.sqlite")
    shutil.copy2(freeze_dir / "json" / "study_context.json", proj_dir / "study_context.json")
    (sim_dir / "profiles_enriched.json").write_text(
        json.dumps({"profiles": [{"agent_id": i} for i in range(49)]}),
        encoding="utf-8",
    )

    bundle = AnalyticsBundleBuilder().build(
        simulation_id="sim_3aa3263fbedd",
        sim_dir=sim_dir,
        project_dir=proj_dir,
        write_file=True,
    )
    out = ReportBuilderV3().build_report(
        report_id="report_a72fd1347075",
        simulation_id="sim_3aa3263fbedd",
        bundle=bundle,
        study_context=bundle.get("study_context"),
        output_dir=rep_dir,
    )
    manifest = out["manifest"]
    val = manifest["validation_report"]

    # Al persistir inconsistencias en datos congelados (V-06, V-51, V-52, etc.), debe bloquearse
    assert val["status"] == "BLOCKED"
    assert val["can_publish"] is False
    blocker_ids = {b["rule_id"] for b in val["blocking_errors"]}
    assert {"V-06", "V-51", "V-52"}.issubset(blocker_ids)

    pdf_path = export_pdf(rep_dir, manifest, out["markdown_content"])
    assert "BORRADOR_BLOQUEADO" in pdf_path.name
    assert pdf_path.exists() and pdf_path.stat().st_size > 10_000

    doc = fitz.open(str(pdf_path))
    try:
        full_pdf_text = "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()

    # 1. Bloqueo visible, sin glifos rotos ni negritas vacías
    assert "BORRADOR BLOQUEADO" in full_pdf_text
    assert "[AVISO]" in full_pdf_text
    assert "****" not in full_pdf_text

    # 2. Cifras del PDF concuerdan con analytics_bundle.json
    assert f"surveys={bundle['data_audit']['surveys_analyzed']}/{bundle['data_audit']['total_surveys_db']}" in full_pdf_text
    assert f"n={bundle['weighting_and_stats']['wilson_high_nps_rate']['n']}" in full_pdf_text
    assert "n=0" not in full_pdf_text

    fin = bundle["funnel_finance"]
    mc = fin["monte_carlo"]
    assert f"{mc['prob_negative_ending_cash'] * 100:.1f}%" in full_pdf_text
    assert "déficit 0.0%" not in full_pdf_text.replace("`", "")
    m24 = fin["projection_24m"]["monthly_m1_m24"][-1]
    base_sc = next(s for s in fin["scenarios"] if s["scenario"] == "base")
    assert m24["cumulative_cash"] == pytest.approx(base_sc["ending_cumulative_cash"], abs=0.01)
    assert f"COP {int(m24['revenue']):,}" in full_pdf_text

    # 3. Limitaciones y clasificación epistemológica visibles junto a conclusiones
    assert "[OBSERVADO]" in full_pdf_text
    assert "[ESTIMADO]" in full_pdf_text
    assert "[ASUMIDO]" in full_pdf_text
    assert "[SIMULADO]" in full_pdf_text
    assert "Sin confirmación humana registrada" in full_pdf_text
    assert "Resultados de Encuestas Reales" in full_pdf_text
    assert "Resultados de Respuestas Sintéticas" in full_pdf_text
    assert "Necesidad no resuelta atendida por COFRE" not in full_pdf_text
