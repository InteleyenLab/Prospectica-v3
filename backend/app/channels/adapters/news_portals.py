"""Adaptador 7: Portales de noticias nacionales y regionales de Colombia."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, now_iso, select_diverse_actors

PORTALS = ["El Tiempo / Portafolio", "El Colombiano", "El País Cali", "El Heraldo", "Vanguardia"]


@ChannelRegistry.register
class NewsPortalsAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="news_portals",
        display_name="Portales de Noticias (Nacionales y regionales)",
        category="prensa_digital",
        topology=InteractionTopology.EDITORIAL_COMMENTS,
        supports_media_exposure=True,
        description="Lectura de notas económicas y comentarios polarizados de lectores en prensa colombiana.",
        peak_hours=[7, 8, 12, 13, 20, 21],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        topic = study_context.get("topic_short", "este modelo de servicio")
        sample = select_diverse_actors(actors, limit=min(5, max(2, len(actors))), round_num=round_num)
        ts = now_iso()
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            portal = PORTALS[(idx + round_num) % len(PORTALS)]
            is_critic = ev_ctx["attitude_segment"] in ("esceptico", "critico_hate")
            obj_txt = (ev_ctx["objection_tag"] or "condiciones claras").replace("_", " ")
            msg = (
                f"{ev_ctx['opening']} {ev_ctx['city_name']} leyendo {portal}: sobre {topic} preocupa {obj_txt} y falta supervisión."
                if is_critic
                else f"{ev_ctx['opening']} {ev_ctx['city_name']} ({portal}): {topic} destaca por {ev_ctx['trust_signal']}."
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="NEWS_COMMENT",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"portal": portal},
                )
            )
            result["media_exposures"].append(
                {
                    "channel_id": self.config.channel_id,
                    "round_num": round_num,
                    "simulated_hour": simulated_hour,
                    "actor_agent_id": ev_ctx["actor_agent_id"],
                    "actor_name": ev_ctx["actor_name"],
                    "city_divipola": ev_ctx["city_divipola"],
                    "stratum_code": ev_ctx["stratum_code"],
                    "region_macro": ev_ctx["region_macro"],
                    "piece_format": "editorial_article_comment",
                    "time_slot": portal,
                    "recall_score": 0.68,
                    "comprehension_score": 0.80,
                    "credibility_score": 0.55 if is_critic else 0.84,
                    "prohibited_promise_rejected": False,
                    "reaction_text": msg,
                    "created_at": ts,
                }
            )
        return result
