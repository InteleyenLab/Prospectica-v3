"""Cargador determinístico del 100% de tablas SQLite, JSONL, perfiles y quant_store."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class DataCoverageAudit:
    total_agents_db: int
    agents_analyzed: int
    total_events_db: int
    events_analyzed: int
    total_surveys_db: int
    surveys_analyzed: int
    total_whatsapp_db: int
    total_focus_group_db: int
    total_media_db: int
    is_legacy: bool
    db_coverage_pct: float
    discarded_records_count: int = 0
    all_tables_coverage_pct: float = 0.0
    reconciliation: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LoadedSimulationData:
    simulation_id: str
    sim_dir: Path
    is_legacy: bool
    profiles: List[Dict[str, Any]] = field(default_factory=list)
    channel_events: List[Dict[str, Any]] = field(default_factory=list)
    whatsapp_sessions: List[Dict[str, Any]] = field(default_factory=list)
    focus_group_turns: List[Dict[str, Any]] = field(default_factory=list)
    survey_responses: List[Dict[str, Any]] = field(default_factory=list)
    media_exposures: List[Dict[str, Any]] = field(default_factory=list)
    quant_indicators: List[Dict[str, Any]] = field(default_factory=list)
    data_gaps: List[Dict[str, Any]] = field(default_factory=list)
    audit: Optional[DataCoverageAudit] = None


class DataLoader:
    """Lee la totalidad de artefactos de simulación calculando cobertura real sobre registros crudos."""

    @staticmethod
    def _read_jsonl_with_stats(path: Path) -> tuple[List[Dict[str, Any]], int]:
        if not path.exists():
            return [], 0
        items: List[Dict[str, Any]] = []
        raw_count = 0
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            raw_count += 1
            try:
                raw = json.loads(line)
                if not raw.get("event_type"):
                    items.append(raw)
            except json.JSONDecodeError:
                continue
        return items, raw_count

    @classmethod
    def _read_jsonl(cls, path: Path) -> List[Dict[str, Any]]:
        items, _ = cls._read_jsonl_with_stats(path)
        return items

    @staticmethod
    def _load_profiles(sim_dir: Path) -> List[Dict[str, Any]]:
        enriched = sim_dir / "profiles_enriched.json"
        if enriched.exists():
            try:
                raw = json.loads(enriched.read_text(encoding="utf-8"))
                profs = raw.get("profiles") if isinstance(raw, dict) else raw
                if isinstance(profs, list):
                    return profs
            except Exception:
                pass
        reddit_prof = sim_dir / "reddit_profiles.json"
        if reddit_prof.exists():
            try:
                raw = json.loads(reddit_prof.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    return raw
            except Exception:
                pass
        return []

    @staticmethod
    def _load_quant_store(project_dir: Optional[Path]) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        if not project_dir:
            return [], []
        db_path = Path(project_dir) / "quant_store.sqlite"
        if not db_path.exists():
            return [], []
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        try:
            inds = [dict(r) for r in conn.execute("SELECT * FROM quant_indicators").fetchall()]
            gaps = [dict(r) for r in conn.execute("SELECT * FROM data_gaps").fetchall()]
            return inds, gaps
        finally:
            conn.close()

    def load(
        self,
        simulation_id: str,
        sim_dir: Path,
        project_dir: Optional[Path] = None,
    ) -> LoadedSimulationData:
        sim_dir = Path(sim_dir)
        profiles = self._load_profiles(sim_dir)
        channels_db = sim_dir / "simulation_channels.db"

        events: List[Dict[str, Any]] = []
        wa: List[Dict[str, Any]] = []
        fg: List[Dict[str, Any]] = []
        surveys: List[Dict[str, Any]] = []
        media: List[Dict[str, Any]] = []
        is_legacy = not channels_db.exists()

        if channels_db.exists():
            conn = sqlite3.connect(str(channels_db), timeout=30.0)
            conn.row_factory = sqlite3.Row
            try:
                events = [dict(r) for r in conn.execute("SELECT * FROM channel_events ORDER BY id ASC").fetchall()]
                for r in events:
                    raw_meta = r.pop("metadata_json", None)
                    r["metadata"] = json.loads(raw_meta) if raw_meta else {}
                wa = [dict(r) for r in conn.execute("SELECT * FROM whatsapp_sessions ORDER BY id ASC").fetchall()]
                fg = [dict(r) for r in conn.execute("SELECT * FROM focus_group_turns ORDER BY id ASC").fetchall()]
                surveys = [dict(r) for r in conn.execute("SELECT * FROM survey_responses ORDER BY id ASC").fetchall()]
                for r in surveys:
                    raw_gg = r.get("gg_grid_json")
                    r["gg_grid"] = json.loads(raw_gg) if isinstance(raw_gg, str) and raw_gg else {}
                media = [dict(r) for r in conn.execute("SELECT * FROM media_exposures ORDER BY id ASC").fetchall()]
            finally:
                conn.close()

        # Fallback legado para simulaciones OASIS (como sim_345b78a4490f)
        raw_legacy_lines = 0
        if not events:
            for plat in ("twitter", "reddit"):
                parsed_rows, plat_raw_count = self._read_jsonl_with_stats(sim_dir / plat / "actions.jsonl")
                raw_legacy_lines += plat_raw_count
                for raw in parsed_rows:
                    args = raw.get("action_args") or {}
                    text = args.get("content") or args.get("quote_content") or raw.get("action_type", "")
                    events.append(
                        {
                            "simulation_id": simulation_id,
                            "actor_agent_id": raw.get("agent_id", 0),
                            "actor_name": raw.get("agent_name", "Agente"),
                            "city_divipola": "11001",
                            "city_name": "Legado",
                            "stratum_code": "N/D",
                            "region_macro": "Legado",
                            "attitude_segment": "neutral",
                            "channel_id": f"legacy_{plat}",
                            "round_num": raw.get("round_num", 0),
                            "simulated_hour": 12,
                            "action_type": raw.get("action_type", "ACTION"),
                            "content_text": str(text),
                            "sentiment_score": 0.0,
                            "objection_tag": None,
                            "metadata": args,
                            "created_at": raw.get("timestamp", ""),
                        }
                    )

        quant_inds, gaps = self._load_quant_store(project_dir)

        completed_surveys = [s for s in surveys if s.get("status", "completed") == "completed"]
        non_completed_reasons: Dict[str, int] = {}
        for s in surveys:
            st = str(s.get("status", "completed") or "completed").strip()
            if st != "completed":
                non_completed_reasons[f"status_{st}"] = non_completed_reasons.get(f"status_{st}", 0) + 1

        valid_events = [e for e in events if str(e.get("content_text") or "").strip()]
        valid_wa = [w for w in wa if str(w.get("content_text") or "").strip() or str(w.get("audio_transcript") or "").strip()]
        valid_fg = [f for f in fg if str(f.get("content_text") or "").strip()]
        valid_media = [m for m in media if str(m.get("reaction_text") or "").strip()]

        total_agents_db = len(profiles)
        total_events_db = max(len(events), raw_legacy_lines)
        total_surveys_db = len(surveys)
        denom = total_agents_db + total_events_db + total_surveys_db
        numer = len(profiles) + len(valid_events) + len(completed_surveys)
        discarded = max(0, denom - numer)
        cov = 0.0 if denom == 0 else round(100.0 * numer / denom, 2)

        all_denom = denom + len(wa) + len(fg) + len(media)
        all_numer = numer + len(valid_wa) + len(valid_fg) + len(valid_media)
        all_cov = 0.0 if all_denom == 0 else round(100.0 * all_numer / all_denom, 2)

        def _table_row(received: int, included: int, reasons: Dict[str, int]) -> Dict[str, Any]:
            excluded = max(0, received - included)
            return {
                "received": received,
                "included": included,
                "excluded": excluded,
                "analyzed": included,
                "coverage_pct": 0.0 if received == 0 else round(100.0 * included / received, 2),
                "exclusion_reasons": reasons,
            }

        ev_excluded = max(0, total_events_db - len(valid_events))
        reconciliation = {
            "agents": _table_row(total_agents_db, len(profiles), {}),
            "channel_events": _table_row(
                total_events_db,
                len(valid_events),
                {"empty_or_unparsed": ev_excluded} if ev_excluded else {},
            ),
            "survey_responses": _table_row(total_surveys_db, len(completed_surveys), non_completed_reasons),
            "whatsapp_sessions": _table_row(
                len(wa),
                len(valid_wa),
                {"empty_text": len(wa) - len(valid_wa)} if len(wa) > len(valid_wa) else {},
            ),
            "focus_group_turns": _table_row(
                len(fg),
                len(valid_fg),
                {"empty_text": len(fg) - len(valid_fg)} if len(fg) > len(valid_fg) else {},
            ),
            "media_exposures": _table_row(
                len(media),
                len(valid_media),
                {"empty_text": len(media) - len(valid_media)} if len(media) > len(valid_media) else {},
            ),
            "core_tables": _table_row(denom, numer, {"discarded_core": discarded} if discarded else {}),
            "all_tables": _table_row(
                all_denom,
                all_numer,
                {"discarded_total": max(0, all_denom - all_numer)} if all_denom > all_numer else {},
            ),
        }

        audit = DataCoverageAudit(
            total_agents_db=total_agents_db,
            agents_analyzed=len(profiles),
            total_events_db=total_events_db,
            events_analyzed=len(valid_events),
            total_surveys_db=total_surveys_db,
            surveys_analyzed=len(completed_surveys),
            total_whatsapp_db=len(wa),
            total_focus_group_db=len(fg),
            total_media_db=len(media),
            is_legacy=is_legacy,
            db_coverage_pct=cov,
            discarded_records_count=discarded,
            all_tables_coverage_pct=all_cov,
            reconciliation=reconciliation,
        )

        return LoadedSimulationData(
            simulation_id=simulation_id,
            sim_dir=sim_dir,
            is_legacy=is_legacy,
            profiles=profiles,
            channel_events=events,
            whatsapp_sessions=wa,
            focus_group_turns=fg,
            survey_responses=surveys,
            media_exposures=media,
            quant_indicators=quant_inds,
            data_gaps=gaps,
            audit=audit,
        )
