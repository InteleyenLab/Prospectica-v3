"""Adaptador 3: Encuesta de calle presencial en puntos de interceptación colombianos."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from ...services.agent_survey_runner import AgentSurveyRunner, RespondentTask
from ...services.demographic_sampler import DemographicAllocation
from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import (
    build_event,
    empty_result,
    evaluate_actor_for_channel,
    select_diverse_actors,
)

INTERCEPT_POINTS = ["plaza_mercado", "centro_comercial", "paradero_transporte", "evento_feria"]


@ChannelRegistry.register
class StreetSurveyAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="street_survey",
        display_name="Encuesta de Calle (Interceptación territorial)",
        category="campo_presencial",
        topology=InteractionTopology.FIELD_INTERCEPT,
        supports_media_exposure=False,
        description="Interceptaciones presenciales en plazas, centros comerciales, paraderos y ferias con tasa real de rechazo.",
        peak_hours=[9, 10, 11, 12, 15, 16, 17],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        topic = study_context.get("topic_short", "este servicio o producto")
        ladder = sorted(int(p) for p in (study_context.get("price_ladder_cop") or [35000, 50000, 70000, 100000, 140000]) if p)
        sample = select_diverse_actors(actors, limit=min(6, max(3, len(actors))), round_num=round_num)
        runner = AgentSurveyRunner(use_live_llm=False)

        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            point = INTERCEPT_POINTS[(idx + round_num) % len(INTERCEPT_POINTS)]
            objection = ev_ctx["objection_tag"]
            tier = int(actor.get("wealth_tier_norm") or 3)
            alloc = DemographicAllocation(
                slot_index=idx,
                country_code=str(actor.get("country_code") or "co"),
                country_name=str(actor.get("country_name") or "Colombia"),
                city_name=ev_ctx["city_name"],
                divipola_code=ev_ctx["city_divipola"],
                region_macro=ev_ctx["region_macro"],
                stratum_code=ev_ctx["stratum_code"],
                wealth_tier_norm=tier,
                income_band_local=str(actor.get("income_band_local") or ""),
                static_archetype_code=str(actor.get("static_archetype_code") or "ROLO_PRAGMATICO"),
                static_archetype_name=str(actor.get("static_archetype_name") or "Urbano"),
                dynamic_study_role=str(actor.get("dynamic_study_role") or "ConsumidorFinal"),
                attitude_segment=ev_ctx["attitude_segment"],
                stance=str(actor.get("stance") or "neutral"),
                age=int(actor.get("age") or 34),
                gender=str(actor.get("gender") or "male"),
                income_cop=int(actor.get("income_cop") or tier * 950_000),
                psychographic_traits=dict(actor.get("psychographic_traits") or {}),
            )
            _, model_fam, model_name = runner._select_model_for_slot(idx + round_num)
            task = RespondentTask(
                allocation=alloc,
                study_context=study_context,
                price_ladder=[float(p) for p in ladder],
                seed=round_num * 100 + idx * 17 + ev_ctx["actor_agent_id"],
                slot_index=idx,
                model_name=model_name,
                model_family=model_fam,
            )
            eval_res = runner.evaluate_task(task)

            if ev_ctx["attitude_segment"] == "critico_hate" and idx % 3 == 0:
                status = "refused"
                text = f"{ev_ctx['opening']} {ev_ctx['city_name']} ({point}): no tengo tiempo para encuestas sobre {topic}, gracias."
            elif idx % 5 == 4:
                status = "time_pressure"
                text = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']} ({point}): voy de afán, máximo consideraría "
                    f"COP {int(eval_res['vw_expensive']):,} por {topic}."
                )
            else:
                status = "completed"
                text = eval_res["verbatim_response"]

            result["survey_responses"].append(
                {
                    "respondent_id": f"street_{round_num}_{ev_ctx['actor_agent_id']}",
                    "actor_agent_id": ev_ctx["actor_agent_id"],
                    "channel_origin": "street_survey",
                    "status": status,
                    "city_divipola": ev_ctx["city_divipola"],
                    "city_name": ev_ctx["city_name"],
                    "region_macro": ev_ctx["region_macro"],
                    "stratum_code": ev_ctx["stratum_code"],
                    "wealth_tier_norm": tier,
                    "age": int(actor.get("age") or 34),
                    "gender": str(actor.get("gender") or "male"),
                    "dynamic_study_role": str(actor.get("dynamic_study_role") or "ConsumidorFinal"),
                    "attitude_segment": ev_ctx["attitude_segment"],
                    "pain_score": eval_res["pain_score"],
                    "trust_score": eval_res["trust_score"],
                    "nps_score": eval_res["nps_score"],
                    "csat_score": eval_res["csat_score"],
                    "ces_score": eval_res["ces_score"],
                    "vw_too_cheap": eval_res["vw_too_cheap"],
                    "vw_cheap": eval_res["vw_cheap"],
                    "vw_expensive": eval_res["vw_expensive"],
                    "vw_too_expensive": eval_res["vw_too_expensive"],
                    "nms_intent_cheap": eval_res["nms_intent_cheap"],
                    "nms_intent_expensive": eval_res["nms_intent_expensive"],
                    "gg_grid_json": json.dumps(eval_res["gg_grid"]),
                    "preferred_channel": point,
                    "main_objection": eval_res["main_objection"],
                    "verbatim_response": text,
                    "respondent_weight": 1.0,
                    "generation_mode": eval_res["generation_mode"],
                    "created_at": eval_res["created_at"],
                }
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type=f"STREET_INTERCEPT_{status.upper()}",
                    content_text=text,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=objection,
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"intercept_point": point, "status": status},
                )
            )
        return result
