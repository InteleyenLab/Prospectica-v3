"""Pruebas de aceptación de Fase B — 'Que la simulación simule' (§26).

Escritas primero (TDD): deben FALLAR antes de implementar los tickets de la Fase B.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

import app.channels.adapters  # noqa: F401
from app.channels.base import ChannelRegistry
from app.llm.gateway import UnifiedLLMGateway
from app.services.analytics.bundle_builder import AnalyticsBundleBuilder
from app.services.analytics.data_loader import LoadedSimulationData
from app.services.analytics.funnel_and_cdj import FunnelAndCDJEngine
from app.services.analytics.funnel_finance import FunnelFinanceEngine
from app.services.demographic_sampler import DemographicSampler
from app.services.secondary_research import SecondaryResearchEngine
from app.services.survey_engine import SurveyEngine
from app.services.validators import ReportValidator


def _cofre_study_context() -> Dict[str, Any]:
    return {
        "project_id": "proj_cofre_test",
        "project_name": "COFRE",
        "topic_short": "COFRE escrow de pagos digitales para compras contraentrega y redes sociales",
        "sector": "fintech",
        "category": "fintech_escrow_pagos",
        "offer_summary": (
            "Plataforma escrow que retiene el dinero del comprador hasta confirmar la entrega física del pedido "
            "para reducir estafas en ventas por WhatsApp, Instagram y contraentrega."
        ),
        "problem_statement": "Desconfianza y riesgo de estafa al transferir dinero por adelantado a tiendas desconocidas.",
        "payment_mechanism": "Retención temporal en cuenta custodia y liberación al confirmar entrega con PIN/guía.",
        "trust_signals": ["NIT verificable", "soporte humano", "trazabilidad de envío", "reembolso automático"],
        "domain_risks": ["demoras en liberación de dinero", "desconfianza en pasarela nueva", "reclamos falsos"],
        "geographic_scope": "Colombia",
        "confirmed": True,
        "price_ladder_cop": [10000, 20000, 35000, 50000],
        "business_model_template": {
            "revenue_mechanism": "comision_pct",
            "who_pays": "Vendedor y comprador por custodia",
            "unit_label": "transacciones custodiadas/mes",
        },
    }


def _dog_walking_study_context() -> Dict[str, Any]:
    return {
        "project_id": "proj_paseacan_test",
        "project_name": "PaseaCan",
        "topic_short": "PaseaCan aplicación de paseo de perros en parques urbanos con GPS en vivo",
        "sector": "servicios_mascotas",
        "category": "servicios_mascotas",
        "offer_summary": (
            "Aplicación móvil para agendar paseadores verificados de perros en parques cercanos, "
            "con rastreo GPS en tiempo real, foto del recorrido y recogida en portería."
        ),
        "problem_statement": "Dueños de mascotas que trabajan todo el día no tienen tiempo ni confianza para pasear a sus perros.",
        "payment_mechanism": "Suscripción mensual o pago por paseo completado con tarjeta o efectivo en edificio.",
        "trust_signals": ["antecedentes verificados del paseador", "GPS en vivo", "póliza veterinaria", "reseñas de vecinos"],
        "domain_risks": ["soltura o accidente de la mascota", "compatibilidad con otros perros", "clima lluvioso"],
        "geographic_scope": "Colombia",
        "confirmed": True,
        "price_ladder_cop": [10000, 20000, 35000, 50000],
        "business_model_template": {
            "revenue_mechanism": "tarifa_por_servicio",
            "who_pays": "Dueño de la mascota",
            "unit_label": "paseos/mes",
        },
    }


def test_t01_idea_changes_outcome(tmp_path: Path):
    """T-01: Dos ideas distintas con la misma escalera y semilla producen resultados distintos y objeciones de dominio."""
    sim_a = tmp_path / "sim_cofre"
    sim_b = tmp_path / "sim_perros"
    sim_a.mkdir(parents=True, exist_ok=True)
    sim_b.mkdir(parents=True, exist_ok=True)

    cofre = _cofre_study_context()
    perros = _dog_walking_study_context()
    ladder = [10000, 20000, 35000, 50000]

    res_a = SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_cofre",
        sim_dir=sim_a,
        sample_size=24,
        price_ladder=ladder,
        study_topic=cofre["topic_short"],
        study_context=cofre,
        seed=101,
    )
    res_b = SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_perros",
        sim_dir=sim_b,
        sample_size=24,
        price_ladder=ladder,
        study_topic=perros["topic_short"],
        study_context=perros,
        seed=101,
    )

    assert res_a["generation_mode"] != "heuristic"
    assert res_b["generation_mode"] != "heuristic"

    bundle_a = AnalyticsBundleBuilder().build("sim_cofre", sim_a, study_context=cofre, write_file=False)
    bundle_b = AnalyticsBundleBuilder().build("sim_perros", sim_b, study_context=perros, write_file=False)

    nps_a = bundle_a["cx_and_polarization"]["nps"]["nps"]
    nps_b = bundle_b["cx_and_polarization"]["nps"]["nps"]
    gg_a = [p["demand_monotonic"] for p in bundle_a["pricing_econometrics"]["gabor_granger"]["points"]]
    gg_b = [p["demand_monotonic"] for p in bundle_b["pricing_econometrics"]["gabor_granger"]["points"]]
    max_gg_diff = max(abs(a - b) for a, b in zip(gg_a, gg_b))

    assert abs(nps_a - nps_b) > 3.0 or max_gg_diff >= 0.08

    objs_a = {
        str(r.get("main_objection") or "").lower()
        for r in bundle_a["qualitative_coding"]["codebook"]
        if r.get("code")
    } or {str(c.get("code", "")).lower() for c in bundle_a["qualitative_coding"].get("codebook", [])}
    objs_b = {
        str(c.get("code", "")).lower() for c in bundle_b["qualitative_coding"].get("codebook", [])
    }
    union = objs_a | objs_b
    jaccard = len(objs_a & objs_b) / max(1, len(union))
    assert jaccard < 0.5


def test_t02_optimum_not_tied_to_ladder(tmp_path: Path):
    """T-02: Multiplicar la escalera por 10 NO debe copiar el óptimo x10 ni dejar igual la aceptación."""
    perros = _dog_walking_study_context()
    sim_1 = tmp_path / "sim_l1"
    sim_2 = tmp_path / "sim_l2"
    sim_1.mkdir(parents=True, exist_ok=True)
    sim_2.mkdir(parents=True, exist_ok=True)

    l1 = [5000, 10000, 20000, 40000, 80000]
    l2 = [50000, 100000, 200000, 400000, 800000]

    SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_l1",
        sim_dir=sim_1,
        sample_size=24,
        price_ladder=l1,
        study_topic=perros["topic_short"],
        study_context=perros,
        seed=202,
    )
    SurveyEngine(country_code="co").run_survey(
        simulation_id="sim_l2",
        sim_dir=sim_2,
        sample_size=24,
        price_ladder=l2,
        study_topic=perros["topic_short"],
        study_context=perros,
        seed=202,
    )

    b1 = AnalyticsBundleBuilder().build("sim_l1", sim_1, study_context=perros, write_file=False)
    b2 = AnalyticsBundleBuilder().build("sim_l2", sim_2, study_context=perros, write_file=False)

    gg1 = b1["pricing_econometrics"]["gabor_granger"]
    gg2 = b2["pricing_econometrics"]["gabor_granger"]
    d1_top = gg1["points"][-1]["demand_monotonic"]
    d2_top = gg2["points"][-1]["demand_monotonic"]

    assert gg2["optimal_price"] != pytest.approx(10.0 * gg1["optimal_price"], rel=0.02)
    assert d2_top < d1_top


def test_t03_seed_variability_bounded(tmp_path: Path):
    """T-03: Entre múltiples semillas, la variabilidad de métricas agregadas es real y acotada (2% < CV < 25%)."""
    cofre = _cofre_study_context()
    ladder = [10000, 20000, 35000, 50000]
    demands: List[float] = []

    for seed in (101, 102, 103, 104, 105):
        sdir = tmp_path / f"sim_s_{seed}"
        sdir.mkdir(parents=True, exist_ok=True)
        SurveyEngine(country_code="co").run_survey(
            simulation_id=f"sim_s_{seed}",
            sim_dir=sdir,
            sample_size=24,
            price_ladder=ladder,
            study_topic=cofre["topic_short"],
            study_context=cofre,
            seed=seed,
        )
        b = AnalyticsBundleBuilder().build(f"sim_s_{seed}", sdir, study_context=cofre, write_file=False)
        pts = b["pricing_econometrics"]["gabor_granger"]["points"]
        mid_demand = pts[len(pts) // 2]["demand_monotonic"]
        demands.append(float(mid_demand))

    mean_d = statistics.mean(demands)
    cv = statistics.stdev(demands) / max(1e-6, abs(mean_d))
    assert 0.02 < cv < 0.25


def test_t04_attributes_matter_and_no_fixed_attitude_weights():
    """T-04: Las actitudes y rasgos psicográficos emergen de la demografía, sin cuotas fijas universales."""
    sampler = DemographicSampler(country_code="co")
    low_strata = sampler.sample_allocations(count=80, target_strata=["E1", "E2"], seed=42)
    high_strata = sampler.sample_allocations(count=80, target_strata=["E5", "E6"], seed=42)

    assert hasattr(low_strata[0], "psychographic_traits")
    assert "institutional_trust" in low_strata[0].psychographic_traits
    assert "price_sensitivity" in low_strata[0].psychographic_traits

    low_trust = statistics.mean(a.psychographic_traits["institutional_trust"] for a in low_strata)
    high_trust = statistics.mean(a.psychographic_traits["institutional_trust"] for a in high_strata)
    low_psens = statistics.mean(a.psychographic_traits["price_sensitivity"] for a in low_strata)
    high_psens = statistics.mean(a.psychographic_traits["price_sensitivity"] for a in high_strata)

    assert high_trust > low_trust
    assert low_psens > high_psens

    low_prom_pct = sum(1 for a in low_strata if a.attitude_segment == "promotor") / len(low_strata)
    high_prom_pct = sum(1 for a in high_strata if a.attitude_segment == "promotor") / len(high_strata)
    low_skep_pct = sum(1 for a in low_strata if a.attitude_segment in ("esceptico", "critico_hate")) / len(low_strata)
    high_skep_pct = sum(1 for a in high_strata if a.attitude_segment in ("esceptico", "critico_hate")) / len(high_strata)

    assert abs(high_prom_pct - low_prom_pct) >= 0.05 or abs(low_skep_pct - high_skep_pct) >= 0.05


def test_t05_funnel_not_tautological(tmp_path: Path):
    """T-05: El embudo mide etapas desde agentes con descuento por sesgo hipotético; etapas 2-3 < 100% con objeciones."""
    surveys = []
    events = []
    for i in range(40):
        has_friction = i % 2 == 0
        surveys.append(
            {
                "status": "completed",
                "awareness": 1,
                "consideration": 1 if i % 4 != 0 else 0,
                "purchase_intent_0_10": 3 if has_friction else 7,
                "pain_score": 7,
                "trust_score": 4 if has_friction else 8,
                "nms_intent_cheap": 3 if has_friction else 4,
                "nps_score": 5 if has_friction else 9,
                "main_objection": "desconfianza_pago" if has_friction else "ninguna",
            }
        )
        events.append(
            {
                "channel_id": "whatsapp_1on1" if i % 2 == 0 else "instagram",
                "is_friction": has_friction,
                "objection_tag": "desconfianza_pago" if has_friction else None,
                "sentiment_score": -0.3 if has_friction else 0.5,
            }
        )

    data = LoadedSimulationData(
        simulation_id="sim_funnel_t05",
        sim_dir=tmp_path,
        is_legacy=False,
        survey_responses=surveys,
        channel_events=events,
        media_exposures=[],
        whatsapp_sessions=[],
    )
    res = FunnelAndCDJEngine().analyze(data)
    assert "hypothetical_bias_discount" in res
    assert 0.30 <= float(res["hypothetical_bias_discount"]) <= 0.75

    stages = {s["stage"]: s for s in res["funnel_stages"]}
    assert stages["Awareness"]["count"] == 40
    assert 0 < stages["Consideration"]["share_of_total_pct"] < 100.0
    assert 0 < stages["Trial_Intent"]["share_of_total_pct"] < stages["Consideration"]["share_of_total_pct"]
    assert stages["Adoption"]["count"] <= stages["Trial_Intent"]["count"]


def test_t10_channel_diversity_and_validator_mutations():
    """T-10: Adaptadores descontaminados por idea, Monte Carlo multivariable y 8 mutaciones de §12.3."""
    actors = [a.to_dict() for a in DemographicSampler("co").sample_allocations(count=20, seed=55)]
    perros = _dog_walking_study_context()
    cofre = _cofre_study_context()

    perros_texts: List[str] = []
    perros_tags: set[str] = set()
    cofre_tags: set[str] = set()

    for cid in ChannelRegistry.registered_ids():
        adapter = ChannelRegistry.get(cid)
        out_p = adapter.simulate_round(actors=actors, study_context=perros, round_num=1, simulated_hour=10)
        out_c = adapter.simulate_round(actors=actors, study_context=cofre, round_num=1, simulated_hour=10)
        for ev in out_p["events"]:
            perros_texts.append(ev.content_text.lower())
            if ev.objection_tag:
                perros_tags.add(ev.objection_tag.lower())
        for ev in out_c["events"]:
            if ev.objection_tag:
                cofre_tags.add(ev.objection_tag.lower())
        if cid == "street_survey":
            for sr in out_p["survey_responses"]:
                # No debe seguir copiando base_price * 0.35 de mediana de escalera fija
                assert sr.get("generation_mode") != "heuristic_median_ladder"

    joined_perros = " ".join(perros_texts)
    assert "documentos de rc" not in joined_perros
    assert "no manejan seguros" not in joined_perros
    assert "nequi" not in joined_perros
    assert "daviplata" not in joined_perros
    assert "tumbe" not in joined_perros
    assert "desconfianza_pago_anticipado" not in perros_tags

    tag_jaccard = len(perros_tags & cofre_tags) / max(1, len(perros_tags | cofre_tags))
    assert tag_jaccard < 0.5

    # Monte Carlo multivariable con semilla configurable y P10/P50/P90
    fin1 = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=35000.0,
        conversion_rate_probable=0.08,
        monte_carlo_seed=777,
    )
    fin2 = FunnelFinanceEngine().analyze(
        country_code="co",
        optimal_price_a=35000.0,
        conversion_rate_probable=0.08,
        monte_carlo_seed=888,
    )
    assert fin1["monte_carlo"]["seed"] == 777
    assert fin2["monte_carlo"]["seed"] == 888
    assert fin1["monte_carlo"]["ending_cash_percentiles"]["p50"] != fin2["monte_carlo"]["ending_cash_percentiles"]["p50"]
    sampled_vars = set(fin1["monte_carlo"].get("sampled_variables") or [])
    assert {"cpl", "conv_rate", "avg_ticket_cop", "variable_cost_pct", "fixed_opex_monthly_cop", "monthly_churn"}.issubset(
        sampled_vars
    )
    scen_map = {s["scenario"]: s for s in fin1["scenarios"]}
    assert scen_map["conservador"]["ending_cumulative_cash"] == pytest.approx(
        fin1["monte_carlo"]["ending_cash_percentiles"]["p10"], rel=0.05
    )
    assert scen_map["base"]["ending_cumulative_cash"] == pytest.approx(
        fin1["monte_carlo"]["ending_cash_percentiles"]["p50"], rel=0.05
    )
    assert scen_map["optimista"]["ending_cumulative_cash"] == pytest.approx(
        fin1["monte_carlo"]["ending_cash_percentiles"]["p90"], rel=0.05
    )

    # 8 mutaciones de §12.3 en ReportValidator
    sec = SecondaryResearchEngine().run(cofre)
    for idx, ev in enumerate(sec["evidence_ledger"]):
        ev["verified"] = True
        ev["snapshot_path"] = f"snapshots/s_{idx}.html"
        ev["content_hash"] = f"hash_{idx:04d}"
    sec["verified_sources_count"] = len(sec["evidence_ledger"])

    base_bundle = {
        "simulation_id": "sim_val",
        "country_code": "co",
        "data_audit": {"surveys_analyzed": 40},
        "weighting_and_stats": {"crosstabs": {"city_name": {"Bogotá": {"n": 14}, "Medellín": {"n": 13}, "Cali": {"n": 13}}}},
        "pricing_econometrics": {
            "mechanism_evaluated": "comision_pct",
            "van_westendorp": {"status": "ok", "pmc": 12000, "opp": 22000, "idp": 28000, "pme": 45000},
            "gabor_granger": {"optimal_price": 25000, "points": [{"price": 25000, "demand_monotonic": 0.6}]},
        },
        "cx_and_polarization": {"nps": {"nps": 10.0}},
        "funnel_and_cdj": {
            "funnel_stages": [
                {"stage": "Awareness", "count": 40, "share_of_total_pct": 100.0},
                {"stage": "Consideration", "count": 28, "share_of_total_pct": 70.0},
                {"stage": "Trial_Intent", "count": 16, "share_of_total_pct": 40.0},
                {"stage": "Adoption", "count": 8, "share_of_total_pct": 20.0},
            ],
            "cdj_channel_loops": [
                {"channel_id": "whatsapp_1on1", "touchpoints": 10, "friction_events": 2, "friction_rate": 0.20},
                {"channel_id": "instagram", "touchpoints": 10, "friction_events": 4, "friction_rate": 0.40},
                {"channel_id": "tiktok", "touchpoints": 10, "friction_events": 6, "friction_rate": 0.60},
            ],
        },
        "funnel_finance": fin1,
        "secondary_research": sec,
        "qualitative_coding": {
            "codebook": [],
            "all_texts": [
                f"{pref} sobre la propuesta en ciudad {i}"
                for i, pref in enumerate(
                    [
                        "En mi caso",
                        "Por experiencia propia",
                        "Revisando el presupuesto",
                        "Cuando busco opciones",
                        "Con gastos diarios",
                        "Antes de contratar",
                        "Sinceramente veo que",
                        "Para mi familia",
                        "Comparando precios locales",
                        "Si decido hoy",
                        "Haciendo cuentas claras",
                        "Conociendo este mercado",
                        "Desde mi perspectiva",
                        "Analizando las condiciones",
                        "Con base en referencias",
                        "Mirando otras opciones",
                        "Evaluando la seguridad",
                        "Para uso frecuente",
                        "Teniendo en cuenta esto",
                        "Al revisar los costos",
                        "Pensando a mediano plazo",
                        "Viendo los detalles reales",
                    ]
                )
            ],
        },
        "sha256_hash": "b" * 64,
    }
    valid_cal = {
        "executed": True,
        "gate": "PARCIAL",
        "verified_anchors_count": 15,
        "sector_geo_anchors": 5,
        "all_dated": True,
        "all_verified": True,
    }
    validator = ReportValidator()
    valid_md = "[VERIFICADO] Estudio con agentes sintéticos, transparencia y análisis de LTV y payback."
    ok_res = validator.validate(
        bundle=base_bundle,
        study_context=cofre,
        report_markdown=valid_md,
        analyst_signature="Dra. Camila Restrepo",
        calibration_result=valid_cal,
    )
    assert ok_res["status"] == "PASS"

    def _failed_ids(res: Dict[str, Any]) -> set[str]:
        return {r["rule_id"] for r in res["rules"] if not r["passed"]}

    # 1. Embudo con etapas 2-3 al 100% -> V-12
    m1 = json.loads(json.dumps(base_bundle))
    m1["funnel_and_cdj"]["funnel_stages"][1]["share_of_total_pct"] = 100.0
    m1["funnel_and_cdj"]["funnel_stages"][2]["share_of_total_pct"] = 100.0
    assert "V-12" in _failed_ids(validator.validate(m1, cofre, valid_md, "Dra. Camila Restrepo", valid_cal))

    # 2. Canales con fricción constante 0.5 -> V-21
    m2 = json.loads(json.dumps(base_bundle))
    for ch in m2["funnel_and_cdj"]["cdj_channel_loops"]:
        ch["friction_rate"] = 0.5
    assert "V-21" in _failed_ids(validator.validate(m2, cofre, valid_md, "Dra. Camila Restrepo", valid_cal))

    # 3. 12 citas que empiezan igual -> V-20
    m3 = json.loads(json.dumps(base_bundle))
    m3["qualitative_coding"]["all_texts"] = [f"Hablando claro sobre el tema {i}" for i in range(12)]
    assert "V-20" in _failed_ids(validator.validate(m3, cofre, valid_md, "Dra. Camila Restrepo", valid_cal))

    # 4. Informe sin firma -> V-45
    assert "V-45" in _failed_ids(validator.validate(base_bundle, cofre, valid_md, "", valid_cal))

    # 5. Sin calibración -> V-26, V-27, V-28, V-29
    f5 = _failed_ids(validator.validate(base_bundle, cofre, valid_md, "Dra. Camila Restrepo", None))
    assert {"V-26", "V-27", "V-28", "V-29"}.issubset(f5)

    # 6. Mecanismo evaluado != confirmado -> V-06
    m6 = json.loads(json.dumps(base_bundle))
    m6["pricing_econometrics"]["mechanism_evaluated"] = "tarifa_fija"
    assert "V-06" in _failed_ids(validator.validate(m6, cofre, valid_md, "Dra. Camila Restrepo", valid_cal))

    # 7. Ingreso por unidad 45% sobre precio sin explicación -> V-05
    m7 = json.loads(json.dumps(base_bundle))
    m7["funnel_finance"]["reconciliation_table"]["blended_revenue_per_unit_cop"] = 36250.0
    m7["funnel_finance"]["reconciliation_table"]["mix_explanation"] = ""
    assert "V-05" in _failed_ids(validator.validate(m7, cofre, valid_md, "Dra. Camila Restrepo", valid_cal))

    # 8. Reporte fallido acumulado (>= 8 reglas en BLOQUEO)
    m8 = json.loads(json.dumps(m1))
    m8["qualitative_coding"]["all_texts"] = [f"Hablando claro sobre tema {i}" for i in range(12)]
    m8["secondary_research"]["evidence_ledger"] = []
    res8 = validator.validate(m8, cofre, "Estudio", "", None)
    assert res8["blocking_count"] >= 8


def test_t16_no_pii_sent_to_llm():
    """T-16: UnifiedLLMGateway redacta PII (correo, teléfono, cédula) antes de enviar al proveedor LLM."""
    captured_payloads: List[Dict[str, Any]] = []

    class _MockCompletions:
        def create(self, **kwargs):
            captured_payloads.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        finish_reason="stop",
                        message=SimpleNamespace(content="Respuesta sin datos personales."),
                    )
                ]
            )

    mock_client = SimpleNamespace(chat=SimpleNamespace(completions=_MockCompletions()))
    gw = UnifiedLLMGateway(api_key="test-key", base_url="http://localhost:9999/v1", model="mock-model", client=mock_client)

    out = gw.chat(
        messages=[
            {
                "role": "user",
                "content": "Contactar a juan.perez@empresa.co al celular 3001234567 o CC 1020304050 para validar.",
            }
        ]
    )
    assert out
    assert len(captured_payloads) == 1
    sent_text = json.dumps(captured_payloads[0]["messages"], ensure_ascii=False)
    assert "juan.perez@empresa.co" not in sent_text
    assert "3001234567" not in sent_text
    assert "1020304050" not in sent_text
    assert "[REDACTADO_EMAIL]" in sent_text
    assert hasattr(gw, "last_audit_metadata")
    assert gw.last_audit_metadata["pii_redacted"] is True
    assert len(gw.last_audit_metadata["prompt_hash"]) >= 16
