"""Adaptador 8: Web Colombiana (Landing, señales de confianza y conversión móvil)."""

from __future__ import annotations

from typing import Any, Dict, List

from ..base import ChannelAdapter, ChannelConfig, ChannelRegistry, InteractionTopology
from ._helpers import build_event, empty_result, evaluate_actor_for_channel, select_diverse_actors


@ChannelRegistry.register
class ColombianWebAdapter(ChannelAdapter):
    config = ChannelConfig(
        channel_id="colombian_web",
        display_name="Web Colombiana (Landing y señales de confianza)",
        category="web_conversion",
        topology=InteractionTopology.WEB_FUNNEL,
        supports_media_exposure=False,
        description="Audita navegación en landing, verificación de privacidad Ley 1581 y señales de confianza del estudio.",
        peak_hours=[9, 10, 14, 15, 19, 20, 21],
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
        for idx, actor in enumerate(sample):
            ev_ctx = evaluate_actor_for_channel(actor, study_context, self.config.channel_id, round_num, idx)
            is_critic = ev_ctx["attitude_segment"] in ("esceptico", "critico_hate")
            obj_txt = (ev_ctx["objection_tag"] or "falta de claridad").replace("_", " ")
            if is_critic:
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']} ({ev_ctx['stratum_code']}): "
                    f"revisando la web de {ev_ctx['project_name']}, si no aclaran {obj_txt} y aviso Ley 1581, cierro la pestaña."
                )
            else:
                msg = (
                    f"{ev_ctx['opening']} {ev_ctx['city_name']}: la web de {ev_ctx['project_name']} "
                    f"muestra {ev_ctx['trust_signal']} y explica {ev_ctx['payment_mechanism']} sin enredos."
                )
            result["events"].append(
                build_event(
                    actor=actor,
                    channel_id=self.config.channel_id,
                    round_num=round_num,
                    simulated_hour=simulated_hour,
                    action_type="WEB_TRUST_AUDIT",
                    content_text=msg,
                    sentiment_override=ev_ctx["sentiment_score"],
                    objection_override=ev_ctx["objection_tag"],
                    is_friction_override=ev_ctx["is_friction"],
                    metadata={"checks": ["Ley_1581", "Claridad_Oferta", "Canal_Contacto"]},
                )
            )
        return result
