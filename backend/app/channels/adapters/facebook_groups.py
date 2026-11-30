"""Adaptador 4: Grupos de Facebook barriales, moteros y de comerciantes en Colombia."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, select_diverse_actors


@ChannelRegistry.register
class FacebookGroupsAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="facebook_groups",
        display_name="Grupos de Facebook (Comunidades y gremios)",
        category="social_comunidad",
        topology=InteractionTopology.COMMUNITY_BOARD,
        supports_media_exposure=False,
        description="Discusiones vecinales, clubes de motos y comerciantes donde se validan referencias y alertas de estafa.",
        peak_hours=[12, 13, 19, 20, 21, 22],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        topic = study_context.get("topic_short", "esta propuesta")
        sample = select_diverse_actors(actors, limit=min(5, max(2, len(actors))), round_num=round_num)
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            obj_txt = (ev_ctx["objection_tag"] or "costo beneficio").replace("_", " ")
            if ev_ctx["attitude_segment"] in ("esceptico", "critico_hate"):
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: ¿alguien ya probó {topic}? "
                    f"Preocupa {obj_txt} frente a opciones locales."
                )
            else:
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: en el grupo comentan que {topic} "
                    f"resuelve bien si cumplen con {ev_ctx['trust_signal']}."
                )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="FB_GROUP_COMMENT",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"group_scope": f"Comunidad_{ev_ctx['city_name']}"},
                )
            )
        return result
