"""Motor de encuestas estructuradas estratificadas (N=300+) con Van Westendorp, Gabor-Granger y CX."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field

from ..channels.persistence import ChannelSQLiteStore
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger
from .agent_survey_runner import AgentSurveyRunner, RespondentTask
from .demographic_sampler import DemographicAllocation, DemographicSampler

logger = get_logger("mirofish.survey_engine")

DEFAULT_GG_PRICES_COP: List[int] = [35000, 50000, 70000, 100000, 140000]


class StructuredSurveyRecord(BaseModel):
    """Registro auditado de un respondente sintético colombiano/LATAM."""

    respondent_id: str
    actor_agent_id: Optional[int] = None
    channel_origin: str = "structured_survey"
    status: str = "completed"
    city_divipola: str
    city_name: str
    region_macro: str
    stratum_code: str
    wealth_tier_norm: int = Field(..., ge=1, le=5)
    age: int = Field(..., ge=18, le=90)
    gender: str
    dynamic_study_role: str
    attitude_segment: str
    pain_score: int = Field(..., ge=1, le=10)
    trust_score: int = Field(..., ge=1, le=10)
    nps_score: int = Field(..., ge=0, le=10)
    csat_score: int = Field(..., ge=1, le=5)
    ces_score: int = Field(..., ge=1, le=7)
    vw_too_cheap: float = Field(..., gt=0)
    vw_cheap: float = Field(..., gt=0)
    vw_expensive: float = Field(..., gt=0)
    vw_too_expensive: float = Field(..., gt=0)
    nms_intent_cheap: int = Field(..., ge=1, le=5)
    nms_intent_expensive: int = Field(..., ge=1, le=5)
    gg_grid: Dict[str, float]
    preferred_channel: str
    main_objection: str
    verbatim_response: str
    respondent_weight: float = 1.0
    generation_mode: str = "heuristic"
    awareness: Optional[int] = None
    consideration: Optional[int] = None
    purchase_intent_0_10: Optional[int] = None
    model_name: Optional[str] = None
    model_family: Optional[str] = None
    prompt_hash: Optional[str] = None
    seed_used: Optional[int] = None
    created_at: str


class SurveyEngine:
    """Genera, valida y persiste encuestas estructuradas (N=300+) en `simulation_channels.db`."""

    def __init__(
        self,
        country_code: str = "co",
        llm_client: Optional[LLMClient] = None,
    ):
        self.country_code = (country_code or "co").strip().lower()
        self.sampler = DemographicSampler(country_code=self.country_code)
        self._llm_client = llm_client

    def _get_llm(self) -> LLMClient:
        if self._llm_client is None:
            self._llm_client = LLMClient()
        return self._llm_client

    def run_survey(
        self,
        simulation_id: str,
        sim_dir: Path,
        sample_size: int = 300,
        target_cities: Optional[List[str]] = None,
        target_strata: Optional[List[str]] = None,
        study_topic: str = "Estudio de Mercado en Colombia",
        price_ladder: Optional[List[int]] = None,
        use_llm: Optional[bool] = None,
        batch_size: int = 10,
        max_workers: int = 3,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        cancel_checker: Optional[Callable[[], bool]] = None,
        seed: Optional[int] = None,
        study_context: Optional[Dict[str, Any]] = None,
        live_llm: bool = False,
        mode: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Ejecuta encuesta estratificada y persiste 100% de registros en `survey_responses`."""
        is_commission_mode = False
        resolved_sctx: Dict[str, Any] = dict(study_context) if isinstance(study_context, dict) else {}
        if not price_ladder:
            if resolved_sctx:
                bmt = resolved_sctx.get("business_model_template") or {}
                if bmt.get("revenue_mechanism") == "comision_pct":
                    price_ladder = [float(p) for p in (bmt.get("commission_ladder_pct") or [1.5, 2.5, 3.5, 5.0, 7.0])]
                    is_commission_mode = True
                elif isinstance(resolved_sctx.get("price_ladder_cop"), list) and resolved_sctx["price_ladder_cop"]:
                    price_ladder = [int(p) for p in resolved_sctx["price_ladder_cop"]]
            if not price_ladder:
                try:
                    from .simulation_manager import SimulationManager
                    from .study_context_builder import load_study_context
                    st = SimulationManager().get_simulation(simulation_id)
                    if st and st.project_id:
                        sctx = load_study_context(st.project_id)
                        if sctx:
                            if not resolved_sctx:
                                resolved_sctx = dict(sctx)
                            bmt = sctx.get("business_model_template") or {}
                            if bmt.get("revenue_mechanism") == "comision_pct":
                                price_ladder = [float(p) for p in (bmt.get("commission_ladder_pct") or [1.5, 2.5, 3.5, 5.0, 7.0])]
                                is_commission_mode = True
                            elif isinstance(sctx.get("price_ladder_cop"), list) and sctx["price_ladder_cop"]:
                                price_ladder = [int(p) for p in sctx["price_ladder_cop"]]
                except Exception:
                    pass
        prices = sorted(price_ladder or DEFAULT_GG_PRICES_COP)
        if prices and max(prices) <= 100:
            is_commission_mode = True
        study_seed = (
            int(seed)
            if seed is not None
            else (int(hashlib.sha256(f"{simulation_id}:{study_topic}".encode("utf-8")).hexdigest()[:8], 16) % 100000)
        )
        max_city_share = resolved_sctx.get("city_cap", 0.35) if isinstance(resolved_sctx, dict) else 0.35
        allocations = self.sampler.sample_allocations(
            count=sample_size,
            country_code=self.country_code,
            target_cities=target_cities,
            target_strata=target_strata,
            seed=study_seed + sample_size,
            max_city_share=max_city_share,
        )

        # Dividir en lotes compactos para prevenir HTTP 413 en FreeLLMAPI
        batches: List[List[DemographicAllocation]] = [
            allocations[i : i + max(1, batch_size)]
            for i in range(0, len(allocations), max(1, batch_size))
        ]
        all_records: List[StructuredSurveyRecord] = []
        llm_recovered_batches = 0
        persona_engine_version = "legacy_sampler"
        microdata_available = False
        confidence_ceiling = "D"
        domain_label = "heuristic"
        normalized_mode = (mode or "").strip().lower()

        if normalized_mode == "heuristic" or (
            not normalized_mode and use_llm is False and not study_context and not live_llm
        ):
            run_mode = "heuristic"
            for b_idx, batch in enumerate(batches):
                if cancel_checker and cancel_checker():
                    break
                for alloc in batch:
                    all_records.append(self._heuristic_baseline_record(alloc, study_topic, prices, seed_offset=study_seed))
                if progress_callback:
                    progress_callback(len(all_records), sample_size, f"Lote {b_idx+1}/{len(batches)}")
        elif normalized_mode in ("rules_domain", "llm_agent", "agents") or study_context is not None or use_llm is None or live_llm:
            if not resolved_sctx:
                resolved_sctx = {"project_name": study_topic, "topic_short": study_topic}
            from .persona_engine_v2 import PersonaEngineV2

            pe2 = PersonaEngineV2(country_code=self.country_code)
            cohort_v2 = pe2.generate_cohort(
                count=sample_size,
                study_context=resolved_sctx,
                target_cities=target_cities,
                target_strata=target_strata,
                seed=study_seed + sample_size,
            )
            persona_engine_version = str(cohort_v2.get("persona_engine_version") or "v2")
            microdata_available = bool(cohort_v2.get("microdata_available", False))
            confidence_ceiling = str(cohort_v2.get("confidence_ceiling") or "C")
            personas_v2 = cohort_v2.get("personas") or []
            # Sincronizar edad/sexo balanceados en las asignaciones correspondientes
            for idx, alloc in enumerate(allocations):
                if idx < len(personas_v2):
                    l1 = personas_v2[idx].get("layer_1_demographics") or {}
                    alloc.age = int(l1.get("age", alloc.age))
                    alloc.gender = str(l1.get("gender", alloc.gender))

            use_live_flag = bool(live_llm or normalized_mode == "llm_agent")
            runner = AgentSurveyRunner(use_live_llm=use_live_flag)
            raw_evals = runner.run_all(
                allocations=allocations,
                study_context=resolved_sctx,
                price_ladder=prices,
                seed=study_seed,
                personas=personas_v2,
                progress_callback=progress_callback,
                cancel_checker=cancel_checker,
            )
            for item in raw_evals:
                if cancel_checker and cancel_checker():
                    break
                all_records.append(StructuredSurveyRecord(**item))
            if all_records and all(r.generation_mode == "llm_agent" for r in all_records):
                run_mode = "llm_agent"
            else:
                run_mode = "rules_domain"
            domain_label = str(getattr(runner, "last_domain_label", None) or "rules_domain")
            if getattr(runner, "last_no_domain_model", False) and run_mode != "llm_agent":
                confidence_ceiling = "D"
            if progress_callback and not raw_evals:
                progress_callback(len(all_records), sample_size, f"Encuestas agente-a-agente: {len(all_records)}/{sample_size}")
        else:
            run_mode = "llm_batch_override"
            with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
                futures = {
                    pool.submit(
                        self._run_llm_batch_safe, batch, study_topic, prices
                    ): b_idx
                    for b_idx, batch in enumerate(batches)
                }
                for fut in concurrent.futures.as_completed(futures):
                    if cancel_checker and cancel_checker():
                        break
                    recs, recovered = fut.result()
                    if recovered:
                        llm_recovered_batches += 1
                    all_records.extend(recs)
                    if progress_callback:
                        progress_callback(
                            min(len(all_records), sample_size),
                            sample_size,
                            f"Encuestas recolectadas: {len(all_records)}/{sample_size}",
                        )

        # Ordenar por respondent_id numérico y persistir en simulation_channels.db
        all_records.sort(key=lambda r: int(r.respondent_id.split("_")[-1]))
        store = ChannelSQLiteStore(Path(sim_dir))
        rows_to_insert = []
        for rec in all_records:
            d = rec.model_dump()
            d["gg_grid_json"] = json.dumps(d.pop("gg_grid"), ensure_ascii=False)
            rows_to_insert.append(d)
        inserted = store.record_survey_responses_bulk(simulation_id, rows_to_insert)

        return {
            "simulation_id": simulation_id,
            "requested_n": sample_size,
            "completed_n": inserted,
            "use_llm": use_llm,
            "generation_mode": run_mode,
            "persona_engine_version": persona_engine_version,
            "microdata_available": microdata_available,
            "confidence_ceiling": confidence_ceiling,
            "domain_label": domain_label,
            "llm_recovered_batches": llm_recovered_batches,
            "pricing_mode": "comision_pct" if is_commission_mode else "cop",
            "evaluated_ladder": prices,
            "model_families": sorted({r.model_family for r in all_records if r.model_family}),
            "seed": study_seed,
            "db_path": str(store.db_path),
            "table": "survey_responses",
        }

    def _run_llm_batch_safe(
        self,
        batch: List[DemographicAllocation],
        study_topic: str,
        prices: List[int],
    ) -> tuple[List[StructuredSurveyRecord], bool]:
        """Consulta el LLM en un lote pequeño; ante error/413 divide o respalda sin fallar."""
        compact_respondents = [
            {
                "slot": a.slot_index,
                "city": a.city_name,
                "stratum": a.stratum_code,
                "role": a.dynamic_study_role,
                "attitude": a.attitude_segment,
            }
            for a in batch
        ]
        prompt = (
            f"Estudio: {study_topic[:140]}\n"
            f"Respondentes colombianos: {json.dumps(compact_respondents, ensure_ascii=False)}\n"
            "Devuelve JSON con clave 'responses': lista del mismo largo con "
            "{'slot': int, 'pain_score': 1-10, 'trust_score': 1-10, 'nps_score': 0-10, "
            "'main_objection': texto corto, 'verbatim': opinión colombiana realista <=140 chars}."
        )
        recovered = False
        llm_by_slot: Dict[int, Dict[str, Any]] = {}
        try:
            res = self._get_llm().chat_json(
                messages=[
                    {
                        "role": "system",
                        "content": "Simulador de panel de encuesta colombiano. Responde SOLO JSON válido en español.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.5,
                max_tokens=900,
                max_attempts=1,
            )
            for item in res.get("responses", []):
                if isinstance(item, dict) and "slot" in item:
                    llm_by_slot[int(item["slot"])] = item
        except Exception as exc:  # noqa: BLE001
            recovered = True
            logger.warning(f"Lote LLM encuesta recuperado por respaldo determinista ({len(batch)} items): {exc}")

        records: List[StructuredSurveyRecord] = []
        for alloc in batch:
            llm_override = llm_by_slot.get(alloc.slot_index)
            records.append(self._heuristic_baseline_record(alloc, study_topic, prices, llm_override=llm_override))
        return records, recovered

    @staticmethod
    def _heuristic_baseline_record(
        alloc: DemographicAllocation,
        study_topic: str,
        prices: List[int],
        llm_override: Optional[Dict[str, Any]] = None,
        seed_offset: int = 7000,
    ) -> StructuredSurveyRecord:
        ladder = [float(p) for p in (prices or DEFAULT_GG_PRICES_COP)]
        payload_override: Optional[Dict[str, Any]] = None
        if isinstance(llm_override, dict) and llm_override:
            payload_override = dict(llm_override)
            if "verbatim" in payload_override and "verbatim_response" not in payload_override:
                payload_override["verbatim_response"] = payload_override["verbatim"]

        task = RespondentTask(
            allocation=alloc,
            study_context={
                "topic_short": study_topic,
                "project_name": study_topic,
                "offer_summary": study_topic,
            },
            price_ladder=ladder,
            seed=int(seed_offset) + alloc.slot_index * 31,
            slot_index=alloc.slot_index,
            model_name="heuristic_baseline",
            model_family="heuristic",
        )
        mode_used = "llm_batch_override" if payload_override else "heuristic"
        rec_dict = AgentSurveyRunner._synthesize_validated_evaluation(
            task=task,
            prompt_hash="heuristic_baseline",
            mode_used=mode_used,
            llm_payload=payload_override,
        )
        return StructuredSurveyRecord(**rec_dict)

    # Alias legado para compatibilidad con el script de diagnóstico del Anexo B
    _synthesize_record = _heuristic_baseline_record
