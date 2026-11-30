"""Adaptador 1: WhatsApp 1-a-1 con notas de voz simuladas y consulta directa."""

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


@ChannelRegistry.register
class WhatsApp1on1Adapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="whatsapp_1on1",
        display_name="WhatsApp 1-a-1 (Notas de voz y conversión)",
        category="conversacional",
        topology=InteractionTopology.PRIVATE_THREAD,
        supports_media_exposure=False,
        description="Simula conversaciones privadas 1-a-1, audios transcritos y dudas directas sobre el servicio.",
        peak_hours=[7, 8, 9, 12, 13, 18, 19, 20, 21],
    )

    def simulate_round(
        self,
        actors: List[Dict[str, Any]],
        study_context: Dict[str, Any],
        round_num: int,
        simulated_hour: int,
    ) -> Dict[str, Any]:
        result = empty_result()
        sample = select_diverse_actors(actors, limit=min(6, max(3, len(actors))), round_num=round_num)

        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            objection = ev_ctx["objection_tag"]
            is_voice = idx % 2 == 1
            topic = ev_ctx["topic"]
            pay_mech = ev_ctx["payment_mechanism"]
            trust_sig = ev_ctx["trust_signal"]
            friction_tag = f"objecion_{objection}" if objection else "consulta_condiciones"

            if ev_ctx["attitude_segment"] in ("esceptico", "critico_hate"):
                obj_txt = (objection or "falta de respaldo").replace("_", " ")
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: viendo {topic}, "
                    f"mi principal duda es {obj_txt}. ¿Qué respaldo real muestran con {trust_sig}?"
                )
            elif ev_ctx["attitude_segment"] == "promotor":
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: sí probaría {topic} si atienden rápido por WhatsApp "
                    f"y cumplen con {trust_sig} usando {pay_mech}."
                )
            else:
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: ¿el valor de {topic} cubre todo lo prometido bajo {pay_mech} "
                    "o existen condiciones adicionales?"
                )

            session_key = f"wa_{ev_ctx['actor_agent_id']}_{ev_ctx['city_divipola']}"
            ts = now_iso()
            result["whatsapp_sessions"].append(
                {
                    "session_key": session_key,
                    "actor_agent_id": ev_ctx["actor_agent_id"],
                    "actor_name": ev_ctx["actor_name"],
                    "city_divipola": ev_ctx["city_divipola"],
                    "city_name": ev_ctx["city_name"],
                    "stratum_code": ev_ctx["stratum_code"],
                    "region_macro": ev_ctx["region_macro"],
                    "round_num": round_num,
                    "message_role": "citizen",
                    "message_type": "voice_note" if is_voice else "text",
                    "content_text": msg,
                    "audio_transcript": msg if is_voice else None,
                    "duration_sec": (18 + idx * 5) if is_voice else 0,
                    "payment_friction_tag": friction_tag,
                    "objection_tag": objection,
                    "created_at": ts,
                }
            )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="WHATSAPP_VOICE_NOTE" if is_voice else "WHATSAPP_MESSAGE",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=objection,
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={
                        "session_key": session_key,
                        "message_type": "voice_note" if is_voice else "text",
                        "payment_friction_tag": friction_tag,
                    },
                )
            )
        return result
