"""Adaptador 5: TikTok Colombia (videos cortos, hook 3s y comentarios rápidos)."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, now_iso, select_diverse_actors


@ChannelRegistry.register
class TikTokAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="tiktok",
        display_name="TikTok (Video corto y comentarios)",
        category="video_corto",
        topology=InteractionTopology.SHORT_VIDEO_FEED,
        supports_media_exposure=True,
        description="Evaluación de hooks de 3 segundos, ironía regional y comentarios en videos verticales.",
        peak_hours=[12, 18, 19, 20, 21, 22, 23],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        topic = study_context.get("topic_short", "este producto o servicio")
        sample = select_diverse_actors(actors, limit=min(5, max(2, len(actors))), round_num=round_num)
        ts = now_iso()
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            is_critic = ev_ctx["attitude_segment"] in ("esceptico", "critico_hate")
            obj_txt = (ev_ctx["objection_tag"] or "falta de pruebas").replace("_", " ")
            msg = (
                f"{ev_ctx['opening']} {ev_ctx['city_name']}: viendo {topic} en TikTok, ¿responden ante {obj_txt} o es solo publicidad?"
                if is_critic
                else f"{ev_ctx['opening']} {ev_ctx['city_name']}: buen video mostrando cómo funciona {topic} con {ev_ctx['trust_signal']}."
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="TIKTOK_COMMENT",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"video_script_card": f"Hook 3s: Conoce {topic}"},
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
                    "piece_format": "short_vertical_video_30s",
                    "time_slot": f"{simulated_hour:02d}:00",
                    "recall_score": 0.72,
                    "comprehension_score": 0.68,
                    "credibility_score": 0.35 if is_critic else 0.78,
                    "prohibited_promise_rejected": is_critic,
                    "reaction_text": msg,
                    "created_at": ts,
                }
            )
        return result
