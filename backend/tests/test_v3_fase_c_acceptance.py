"""Pruebas de aceptación de Fase C — 'Datos reales de anclaje' (§26).

Escritas primero (TDD): deben FALLAR antes de implementar los tickets de la Fase C.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any, Dict, List

import pytest
import yaml

from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.backtesting import BacktestingEngine
from app.services.calibration import CalibrationEngine
from app.services.persona_engine_v2 import PersonaEngineV2
from app.services.secondary_research import SecondaryResearchEngine
from app.services.survey_engine import SurveyEngine


def test_t13_ledger_has_snapshot_and_content_hash_and_tam_independent(tmp_path: Path):
    """T-13a (R-04): baseline_facts.yaml con verified:false, capturas con hash real y TAM bottom-up independiente."""
    bf_path = Path(__file__).resolve().parents[1] / "country_packs" / "co" / "baseline_facts.yaml"
    assert bf_path.exists(), "Debe existir backend/country_packs/co/baseline_facts.yaml"
    raw_facts = yaml.safe_load(bf_path.read_text(encoding="utf-8")) or []
    assert isinstance(raw_facts, list) and len(raw_facts) >= 12
    assert all(item.get("verified") is False for item in raw_facts)

    sctx_low = {
        "project_id": "proj_tam_low",
        "project_name": "ServicioTest",
        "sector": "servicios",
        "geographic_scope": "Nacional",
        "reference_price_cop": 50_000,
        "confirmed": True,
        "business_model_template": {
            "revenue_mechanism": "tarifa_fija",
            "monthly_leads": 400,
            "conversion_rate": 0.06,
            "active_channels": 2,
        },
    }
    sctx_high = {
        **sctx_low,
        "project_id": "proj_tam_high",
        "business_model_template": {
            "revenue_mechanism": "tarifa_fija",
            "monthly_leads": 3500,
            "conversion_rate": 0.14,
            "active_channels": 5,
        },
    }

    # Sin red/fetcher: todo registro base debe venir [SUPUESTO], verified=False, sin snapshot ni retrieved_at falso
    sec_offline = SecondaryResearchEngine().run(sctx_low, project_dir=tmp_path / "offline")
    assert sec_offline["verified_sources_count"] == 0
    for entry in sec_offline["evidence_ledger"]:
        assert entry["verified"] is False
        assert entry["label"] == "[SUPUESTO]"
        assert entry["snapshot_path"] == ""
        assert entry["retrieved_at"] == ""

    # Con fetcher real inyectado: guarda snapshot y calcula hash sobre bytes descargados (no sobre claim)
    html_bytes = b"<html><body><h1>DANE Estadisticas 2026</h1><p>Poblacion 52,695,952</p></body></html>"

    def _mock_fetcher(url: str) -> Dict[str, Any]:
        return {"ok": True, "url": url, "status_code": 200, "content_bytes": html_bytes, "title": "DANE"}

    sec_live = SecondaryResearchEngine().run(
        sctx_low,
        project_dir=tmp_path / "live",
        live_fetcher=_mock_fetcher,
    )
    verified_entries = [e for e in sec_live["evidence_ledger"] if e.get("verified") is True]
    assert len(verified_entries) >= 1
    first_v = verified_entries[0]
    assert first_v["label"] == "[VERIFICADO]"
    assert first_v["snapshot_path"] and Path(first_v["snapshot_path"]).exists()
    assert first_v["retrieved_at"] != ""
    assert first_v["content_hash"] == hashlib.sha256(html_bytes).hexdigest()
    claim_sig = f"{first_v['claim']}|{first_v['value']}|{first_v['unit']}|{first_v['period']}|{first_v['source_name']}|{first_v['source_url']}"
    assert first_v["content_hash"] != hashlib.sha256(claim_sig.encode("utf-8")).hexdigest()

    # TAM bottom-up independiente del SOM
    sec_high = SecondaryResearchEngine().run(sctx_high, project_dir=tmp_path / "high")
    som_low = sec_offline["tam_sam_som"]["top_down"]["som"]["probable"]
    som_high = sec_high["tam_sam_som"]["top_down"]["som"]["probable"]
    bu_low = sec_offline["tam_sam_som"]["bottom_up_24m"]["probable"]
    bu_high = sec_high["tam_sam_som"]["bottom_up_24m"]["probable"]
    assert som_low == som_high
    assert bu_high > bu_low * 3.0
    assert bu_low != pytest.approx(som_low * 0.85, rel=0.01)


def test_t13_calibration_anchor_probe_and_fail_closed_gate():
    """T-13b (R-02 / F-12): anchors.yaml con >=15 anclas verificadas reales (snapshot + SHA-256), AnchorProbe y gate cerrado."""
    from app.services.calibration import AnchorProbe

    backend_dir = Path(__file__).resolve().parents[1]
    anc_path = backend_dir / "country_packs" / "co" / "anchors.yaml"
    assert anc_path.exists(), "Debe existir backend/country_packs/co/anchors.yaml"
    yaml_anchors = yaml.safe_load(anc_path.read_text(encoding="utf-8")) or []
    assert isinstance(yaml_anchors, list) and len(yaml_anchors) >= 40

    verified_yaml = [a for a in yaml_anchors if a.get("verified") is True]
    unverified_yaml = [a for a in yaml_anchors if a.get("verified") is False]
    assert len(verified_yaml) >= 15, "F-12 requiere al menos 15 anclas verificadas en anchors.yaml"
    assert all(a.get("value") is None for a in unverified_yaml), "Las anclas sin verificar deben mantener value: null"

    # Toda ancla marcada verified: true debe tener captura real en disco y hash SHA-256 coincidente
    for anc in verified_yaml:
        assert anc.get("value") is not None
        assert bool(str(anc.get("source_url") or "").strip())
        assert bool(str(anc.get("retrieved_at") or "").strip())
        snap_rel = str(anc.get("snapshot_path") or "").strip()
        assert snap_rel, f"Falta snapshot_path en {anc.get('anchor_id')}"
        snap_file = backend_dir / snap_rel
        assert snap_file.exists(), f"No existe captura en disco para {anc.get('anchor_id')}: {snap_file}"
        actual_sha = hashlib.sha256(snap_file.read_bytes()).hexdigest()
        assert actual_sha == anc.get("content_hash"), f"SHA-256 no coincide para {anc.get('anchor_id')}"

    # Gate sin anclas verificadas falla cerrado -> NO_EJECUTADO
    bundle_dummy = {"cx_and_polarization": {"nps": {"promoters_pct": 40.0, "detractors_pct": 25.0}}}
    unverified_override = [{**a, "verified": False} for a in yaml_anchors]
    gate_closed = CalibrationEngine().evaluate_gate(
        bundle=bundle_dummy,
        study_context={"sector": "fintech", "geographic_scope": "Nacional"},
        anchors_override=unverified_override,
    )
    assert gate_closed["executed"] is False
    assert gate_closed["gate"] == "NO_EJECUTADO"
    assert gate_closed["status"] == "NO_EJECUTADO"
    assert gate_closed["verified_anchors_count"] == 0

    # Con el banco real (>= 15 anclas verificadas), el gate por defecto ya se ejecuta
    gate_default = CalibrationEngine().evaluate_gate(
        bundle=bundle_dummy,
        study_context={"sector": "fintech", "geographic_scope": "Nacional"},
    )
    assert gate_default["executed"] is True
    assert gate_default["verified_anchors_count"] >= 15
    assert gate_default["gate"] in ("APROBADO", "PARCIAL", "NO APROBADO")

    # AnchorProbe mide directamente sobre atributos reales de la población sintética
    pop_low_tier = PersonaEngineV2("co").generate_cohort(count=60, target_strata=["E1", "E2"], seed=101)["personas"]
    pop_high_tier = PersonaEngineV2("co").generate_cohort(count=60, target_strata=["E5", "E6"], seed=101)["personas"]
    anchor_pse = {
        "anchor_id": "ANC-004",
        "sector": "ecommerce",
        "geo": "Nacional",
        "metric": "uso_pagos_pse_y_transferencias_pct",
        "value": 54.0,
        "verified": True,
        "source_name": "CCCE",
        "source_url": "https://www.ccce.org.co/estudio",
        "retrieved_at": "2026-11-30T10:00:00Z",
    }
    probe = AnchorProbe()
    val_low = probe.measure(anchor_pse, pop_low_tier)
    val_high = probe.measure(anchor_pse, pop_high_tier)
    assert val_high > val_low + 10.0

    # Gate con >= 15 anclas verificadas alineadas a pop_mixed vs. mutación +35 pp en 5 anclas
    pop_mixed = PersonaEngineV2("co").generate_cohort(count=80, seed=2026)["personas"]
    aligned_anchors: List[Dict[str, Any]] = []
    for idx, base_a in enumerate(yaml_anchors[:18]):
        measured = probe.measure(base_a, pop_mixed)
        aligned_anchors.append(
            {
                **base_a,
                "sector": "fintech" if idx < 6 else base_a.get("sector", "general"),
                "value": round(measured, 2),
                "verified": True,
                "source_url": f"https://www.dane.gov.co/ancla-{idx}",
                "retrieved_at": "2026-11-30T10:00:00Z",
                "snapshot_path": f"evidence/anc_{idx:02d}.html",
                "content_hash": f"{idx:064x}",
            }
        )

    gate_ok = CalibrationEngine().evaluate_gate(
        bundle=bundle_dummy,
        study_context={"sector": "fintech", "geographic_scope": "Nacional"},
        anchors_override=aligned_anchors,
        population=pop_mixed,
    )
    assert gate_ok["executed"] is True
    assert gate_ok["gate"] == "APROBADO"
    assert gate_ok["verified_anchors_count"] == 18

    # Mutar 6 anclas en 45 pp reales respecto al valor medido -> debe pasar a NO APROBADO
    mutated = [dict(a) for a in aligned_anchors]
    for i in range(6):
        orig_v = float(mutated[i]["value"])
        mutated[i]["value"] = round(orig_v - 45.0 if orig_v >= 50.0 else orig_v + 45.0, 2)
    gate_mut = CalibrationEngine().evaluate_gate(
        bundle=bundle_dummy,
        study_context={"sector": "fintech", "geographic_scope": "Nacional"},
        anchors_override=mutated,
        population=pop_mixed,
    )
    assert gate_mut["executed"] is True
    assert gate_mut["gate"] in ("NO APROBADO", "NO_APROBADO")
    assert gate_mut["mean_absolute_gap_pp"] >= 15.0


def test_t14_backtest_runner_blind_execution_and_schema(tmp_path: Path):
    """T-14c (R-03): Sin casos verificados devuelve vacío; BacktestRunner ejecuta caso ciego con snapshot."""
    from app.services.backtesting import BacktestRunner

    dash = BacktestingEngine.get_dashboard_status()
    assert dash["status"] == "sin_casos_verificados"
    assert dash["n_cases"] == 0

    snap_file = tmp_path / "BT-TEST-001_inputs.md"
    snap_file.write_text(
        "Nombre comercial: MarcaRealSecreta2025.\n"
        "Servicio de suscripción de café artesanal a domicilio en Bogotá por COP 35.000/mes.\n"
        "Fecha de lanzamiento: 2025-03-15.\n",
        encoding="utf-8",
    )
    case_payload = {
        "case_id": "BT-TEST-001",
        "brand_aliases": ["MarcaRealSecreta2025"],
        "description": "Suscripción mensual de café especial tostado en Bogotá.",
        "public_inputs_snapshot": str(snap_file),
        "launch_date": "2025-03-15",
        "outcome_source_url": "https://registro.ejemplo.co/bt-test-001",
        "outcome_metrics": {
            "actual_conversion": 0.09,
            "actual_price_cop": 35_000.0,
            "top_objections": ["precio_envio", "frecuencia_consumo"],
            "actual_success": True,
        },
        "blind_protocol": "marca y fecha ocultadas al motor",
        "post_model_cutoff": True,
        "verified_by": "Dra. Camila Restrepo",
    }

    runner = BacktestRunner()
    blind_ctx = runner.build_blind_study_context(case_payload)
    assert "MarcaRealSecreta2025" not in str(blind_ctx)
    assert "2025-03-15" not in str(blind_ctx)

    out = runner.run_case(case_payload, sim_dir=tmp_path / "sim_bt", sample_size=24)
    assert out["case_id"] == "BT-TEST-001"
    assert out["blind_protocol_verified"] is True
    assert "conversion_abs_error_pp" in out
    assert "price_mape_pct" in out
    assert "decision_hit" in out


def test_c1_persona_engine_v2_microdata_marginal_alignment_and_imperfections(tmp_path: Path):
    """C-1 (R-09): MicrodataSampler, retiro de MBTI, marginales <=3.5pp, cor ingreso-edu >=0.3 y conexión."""
    from app.services.persona_engine_v2 import MicrodataSampler

    # Sin archivos GEIH/ECV reales -> declara sin microdatos y degrada techo a nivel C
    ms = MicrodataSampler()
    assert ms.microdata_available is False
    assert ms.confidence_ceiling == "C"

    # Con CSV de microdatos en tmp_path -> muestreo conjunto con pesos de expansión
    csv_path = tmp_path / "geih_sample.csv"
    csv_path.write_text(
        "city_divipola,stratum_code,age,gender,education_level,monthly_income_cop,occupation,expansion_weight\n"
        "11001,E2,28,female,Técnico,1800000,Comerciante,3.5\n"
        "11001,E5,42,male,Posgrado,12500000,Directivo,1.2\n"
        "05001,E3,35,male,Profesional,3800000,Empleado formal,2.1\n",
        encoding="utf-8",
    )
    ms_loaded = MicrodataSampler(geih_path=csv_path)
    assert ms_loaded.microdata_available is True
    sampled_rows = ms_loaded.sample_joint(n=10, city_divipola="11001", seed=99)
    assert len(sampled_rows) == 10
    assert all(r["city_divipola"] == "11001" for r in sampled_rows)

    # Cohorte de PersonaEngineV2: sin dependencia de MBTI, correlación ingreso-educación >= 0.30, imperfecciones cuantitativas
    engine = PersonaEngineV2("co")
    cohort = engine.generate_cohort(count=150, study_context={"project_name": "PaseaCan", "sector": "mascotas"}, seed=2026)
    assert cohort["microdata_available"] is False
    assert cohort["confidence_ceiling"] == "C"
    personas = cohort["personas"]

    edu_rank = {
        "Primaria/Secundaria": 1.0,
        "Bachiller": 2.0,
        "Técnico/Tecnólogo": 3.0,
        "Técnico": 3.0,
        "Profesional": 4.0,
        "Posgrado": 5.0,
    }
    incomes = [float(p["layer_2_socioeconomic"]["monthly_income_cop"]) for p in personas]
    edus = [edu_rank[p["layer_1_demographics"]["education_level"]] for p in personas]
    mx, my = sum(incomes) / len(incomes), sum(edus) / len(edus)
    cov = sum((x - mx) * (y - my) for x, y in zip(incomes, edus))
    sx = math.sqrt(sum((x - mx) ** 2 for x in incomes))
    sy = math.sqrt(sum((y - my) ** 2 for y in edus))
    corr_inc_edu = cov / max(1e-9, sx * sy)
    assert corr_inc_edu >= 0.30

    # Imperfecciones humanas explícitas y cuantitativas (Maestro §8.4)
    imp0 = personas[0]["layer_7_human_imperfections"]
    for key in ("acquiescence", "social_desirability", "fatigue_threshold", "inconsistency_prob", "non_response_prob"):
        assert key in imp0

    # Marginales de sexo dentro de +-3.5 pp del 50/50 esperado y adulto mayor representado (>= 63 años)
    female_pct = 100.0 * sum(1 for p in personas if p["layer_1_demographics"]["gender"] == "female") / len(personas)
    assert abs(female_pct - 50.0) <= 3.5
    assert any(p["layer_1_demographics"]["age"] >= 63 for p in personas)

    # Conectado al flujo de SurveyEngine
    sim_dir = tmp_path / "sim_p2_conn"
    sim_dir.mkdir(parents=True, exist_ok=True)
    res_s = SurveyEngine("co").run_survey(
        simulation_id="sim_p2_conn",
        sim_dir=sim_dir,
        sample_size=15,
        study_context={"project_name": "PaseaCan", "topic_short": "Paseo de perros GPS", "sector": "servicios"},
        seed=303,
    )
    assert res_s["persona_engine_version"] == "v2"
    assert res_s["microdata_available"] is False
