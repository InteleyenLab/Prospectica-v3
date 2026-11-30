"""Adaptador 10: Televisión abierta nacional/regional y cable por franjas horarias."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, now_iso, select_diverse_actors

TV_SLOTS = ["mañana", "noticiero_mediodia", "prime_noche"]


@ChannelRegistry.register
class TVAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="tv",
        display_name="Televisión (Nacional, regional y cable)",
        category="medios_masivos",
        topology=InteractionTopology.BROADCAST_MEDIA,
        supports_media_exposure=True,
        description="Exposición a menciones y pauta en TV por franjas y su impacto en legitimidad institucional.",
        peak_hours=[7, 12, 13, 19, 20, 21],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        slot = TV_SLOTS[(round_num - 1) % len(TV_SLOTS)]
        sample = select_diverse_actors(actors, limit=min(5, max(2, len(actors))), round_num=round_num)
        ts = now_iso()
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            is_critic = ev_ctx["attitude_segment"] in ("esceptico", "critico_hate")
            msg = (
                f"{ev_ctx['opening']} {ev_ctx['city_name']} (TV {slot}): salir en noticiero da visibilidad a {ev_ctx['project_name']}, pero reviso opiniones reales."
                if is_critic
                else f"{ev_ctx['opening']} {ev_ctx['city_name']} (TV {slot}): la nota sobre {ev_ctx['project_name']} transmite confianza gracias a {ev_ctx['trust_signal']}."
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="TV_SEGMENT_REACTION",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"time_slot": slot},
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
                    "piece_format": "tv_spot_30s",
                    "time_slot": slot,
                    "recall_score": 0.76,
                    "comprehension_score": 0.72,
                    "credibility_score": 0.62 if is_critic else 0.86,
                    "prohibited_promise_rejected": False,
                    "reaction_text": msg,
                    "created_at": ts,
                }
            )
        return result
