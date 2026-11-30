"""Adaptador 2: Mesa de Focus Group moderada multi-región y multi-estrato."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import (
    build_event,
    empty_result,
    evaluate_actor_for_channel,
    now_iso,
    select_diverse_actors,
)


BLOCKS = [
    "bloque_1_dolor_y_necesidad",
    "bloque_2_confianza_y_propuesta",
    "bloque_3_sensibilidad_precio",
    "bloque_4_canales_y_cierre",
]


@ChannelRegistry.register
class FocusGroupAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="focus_group",
        display_name="Focus Group (Mesa moderada heterogénea)",
        category="cualitativo",
        topology=InteractionTopology.MODERATED_GROUP,
        supports_media_exposure=False,
        description="Mesas de 6 a 10 arquetipos con contagio social, contraste regional y registro de objeciones.",
        peak_hours=[18, 19, 20],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        topic = study_context.get("topic_short", "este servicio")
        block_name = BLOCKS[(round_num - 1) % len(BLOCKS)]
        panel = select_diverse_actors(actors, limit=min(8, max(4, len(actors))), round_num=round_num)
        session_id = f"fg_round_{round_num}"

        for turn_idx, actor in enumerate(panel):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, turn_idx)
            sent = ev_ctx["sentiment_score"]
            objection = ev_ctx["objection_tag"]
            obj_txt = (objection or "condiciones del servicio").replace("_", " ")

            if ev_ctx["attitude_segment"] in ("esceptico", "critico_hate"):
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']} ({ev_ctx['stratum_code']}), "
                    f"sobre {topic} me preocupa {obj_txt}; ¿qué garantía concreta existe?"
                )
            elif ev_ctx["attitude_segment"] == "promotor":
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: escuchando la mesa, {topic} aporta valor real "
                    f"gracias a {ev_ctx['trust_signal']}."
                )
            else:
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['stratum_code']} de {ev_ctx['city_name']}: "
                    f"depende de si la relación costo-beneficio frente a opciones actuales convence."
                )

            ts = now_iso()
            result["focus_group_turns"].append(
                {
                    "session_id": session_id,
                    "block_name": block_name,
                    "round_num": round_num,
                    "turn_index": turn_idx,
                    "actor_agent_id": ev_ctx["actor_agent_id"],
                    "actor_name": ev_ctx["actor_name"],
                    "city_divipola": ev_ctx["city_divipola"],
                    "city_name": ev_ctx["city_name"],
                    "stratum_code": ev_ctx["stratum_code"],
                    "region_macro": ev_ctx["region_macro"],
                    "attitude_segment": ev_ctx["attitude_segment"],
                    "content_text": msg,
                    "objection_tag": objection,
                    "consensus_signal": sent,
                    "created_at": ts,
                }
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="FOCUS_GROUP_INTERVENTION",
                    content_text=msg,
                    sentiment_override=sent,
                    objection_override=objection,
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"session_id": session_id, "block_name": block_name, "turn_index": turn_idx},
                )
            )
        return result
