"""Adaptador 6: Instagram Colombia (Reels, Stories interactivas y DMs)."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, now_iso, select_diverse_actors


@ChannelRegistry.register
class InstagramAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="instagram",
        display_name="Instagram (Reels, Stories y DMs)",
        category="social_visual",
        topology=InteractionTopology.VISUAL_SOCIAL_FEED,
        supports_media_exposure=True,
        description="Interacción con pauta visual en feed, encuestas en Stories y mensajes directos.",
        peak_hours=[11, 12, 18, 19, 20, 21, 22],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        sample = select_diverse_actors(actors, limit=min(5, max(2, len(actors))), round_num=round_num)
        ts = now_iso()
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            is_critic = ev_ctx["attitude_segment"] in ("esceptico", "critico_hate")
            obj_txt = (ev_ctx["objection_tag"] or "tarifas y cobertura").replace("_", " ")
            msg = (
                f"{ev_ctx['opening']} {ev_ctx['city_name']} viendo Stories de {ev_ctx['project_name']}: falta aclarar {obj_txt} antes de escribir."
                if is_critic
                else f"{ev_ctx['opening']} {ev_ctx['city_name']}: el carrusel de {ev_ctx['project_name']} mostrando {ev_ctx['trust_signal']} me llevó a escribir al DM."
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="IG_STORY_REPLY",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"surface": "stories_ad"},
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
                    "piece_format": "instagram_reel_carousel",
                    "time_slot": f"{simulated_hour:02d}:00",
                    "recall_score": 0.70,
                    "comprehension_score": 0.74,
                    "credibility_score": 0.42 if is_critic else 0.80,
                    "prohibited_promise_rejected": False,
                    "reaction_text": msg,
                    "created_at": ts,
                }
            )
        return result
