"""Codificador cualitativo determinístico del 100% del corpus textual con trazabilidad."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List

from .data_loader import LoadedSimulationData

CODEBOOK_RULES: List[tuple[str, str, re.Pattern[str]]] = [
    ("OBJ_DESCONFIANZA_PAGO", "Desconfianza de pago anticipado / temor a estafa", re.compile(r"adelant|tumbe|estafa|desconf|transfer|nit|rut|garant|respaldo|segur", re.I)),
    ("OBJ_PRECIO_TARIFA", "Sensibilidad al precio, tarifa o comisión", re.compile(r"precio|caro|barato|tarifa|comisi[oó]n|pagar|cobran|plata|costo|valor", re.I)),
    ("OBJ_FRICCION_PROCESO", "Fricción operativa, registro o complejidad de uso", re.compile(r"tr[aá]mite|papel|registro|paso|demora|enred|tiempo|complic|disputa", re.I)),
    ("CANAL_DIGITAL_PAGO", "Preferencia o fricción en canales y pagos (WhatsApp / Nequi / PSE)", re.compile(r"whatsapp|nequi|daviplata|pse|audio|instagram|tiktok|web|p[aá]gina|redes", re.I)),
    ("DRIVER_PROPUESTA_VALOR", "Valoración de claridad, protección, orden y cumplimiento", re.compile(r"orden|claridad|protecci[oó]n|acompañ|soluci[oó]n|confianza|acuerdo|beneficio", re.I)),
    ("ALT_COMPETENCIA_TRADICIONAL", "Preferencia por compra directa o alternativa tradicional", re.compile(r"directo|gratis|tradicional|conocido|efectivo|contraentrega|competencia", re.I)),
]


TEXT_UNIT_DEFINITION = (
    "Unidad textual analizable = registro con texto no vacío en channel_events.content_text, "
    "survey_responses.verbatim_response (solo status='completed'), whatsapp_sessions "
    "(content_text o audio_transcript), focus_group_turns.content_text y media_exposures.reaction_text."
)


class QualitativeCoder:
    """Indexa registros textuales trazables en 5 tablas con conciliación y cobertura real."""

    def analyze(self, data: LoadedSimulationData) -> Dict[str, Any]:
        corpus_items: List[Dict[str, Any]] = []
        reconciliation_by_table: Dict[str, Dict[str, Any]] = {}

        def _init_tbl(name: str, received: int) -> Dict[str, Any]:
            row = {
                "received": received,
                "included": 0,
                "excluded": 0,
                "analyzed": 0,
                "exclusion_reasons": {},
            }
            reconciliation_by_table[name] = row
            return row

        def _add_exclusion(tbl: Dict[str, Any], reason: str) -> None:
            tbl["excluded"] += 1
            reasons = tbl["exclusion_reasons"]
            reasons[reason] = reasons.get(reason, 0) + 1

        ev_tbl = _init_tbl("channel_events", len(data.channel_events))
        for ev in data.channel_events:
            txt = str(ev.get("content_text") or "").strip()
            if not txt:
                _add_exclusion(ev_tbl, "empty_text")
                continue
            ev_tbl["included"] += 1
            corpus_items.append(
                {
                    "source_table": "channel_events",
                    "agent_id": ev.get("actor_agent_id", 0),
                    "city": ev.get("city_name", "N/D"),
                    "stratum": ev.get("stratum_code", "N/D"),
                    "age": ev.get("age", "-"),
                    "role": ev.get("dynamic_study_role", ev.get("action_type", "Ciudadano")),
                    "channel": ev.get("channel_id", "desconocido"),
                    "stance": ev.get("attitude_segment", "neutral"),
                    "text": txt,
                    "explicit_code": str(ev.get("objection_tag") or "").strip(),
                }
            )
        ev_tbl["analyzed"] = ev_tbl["included"]

        sr_tbl = _init_tbl("survey_responses", len(data.survey_responses))
        for r in data.survey_responses:
            status_val = str(r.get("status", "completed") or "completed").strip()
            if status_val != "completed":
                _add_exclusion(sr_tbl, f"status_{status_val}")
                continue
            txt = str(r.get("verbatim_response") or "").strip()
            if not txt:
                _add_exclusion(sr_tbl, "empty_verbatim")
                continue
            sr_tbl["included"] += 1
            corpus_items.append(
                {
                    "source_table": "survey_responses",
                    "agent_id": r.get("actor_agent_id") or r.get("respondent_id"),
                    "city": r.get("city_name", "N/D"),
                    "stratum": r.get("stratum_code", "N/D"),
                    "age": r.get("age", "-"),
                    "role": r.get("dynamic_study_role", "Respondente"),
                    "channel": r.get("channel_origin", "structured_survey"),
                    "stance": r.get("attitude_segment", "neutral"),
                    "text": txt,
                    "explicit_code": str(r.get("main_objection") or "").strip(),
                }
            )
        sr_tbl["analyzed"] = sr_tbl["included"]

        wa_tbl = _init_tbl("whatsapp_sessions", len(data.whatsapp_sessions))
        for w in data.whatsapp_sessions:
            txt = str(w.get("content_text") or "").strip() or str(w.get("audio_transcript") or "").strip()
            if not txt:
                _add_exclusion(wa_tbl, "empty_text")
                continue
            wa_tbl["included"] += 1
            corpus_items.append(
                {
                    "source_table": "whatsapp_sessions",
                    "agent_id": w.get("actor_agent_id", 0),
                    "city": w.get("city_name", "N/D"),
                    "stratum": w.get("stratum_code", "N/D"),
                    "age": "-",
                    "role": w.get("message_role", "Participante"),
                    "channel": "whatsapp_1on1",
                    "stance": "neutral",
                    "text": txt,
                    "explicit_code": str(w.get("objection_tag") or "").strip(),
                }
            )
        wa_tbl["analyzed"] = wa_tbl["included"]

        fg_tbl = _init_tbl("focus_group_turns", len(data.focus_group_turns))
        for f in data.focus_group_turns:
            txt = str(f.get("content_text") or "").strip()
            if not txt:
                _add_exclusion(fg_tbl, "empty_text")
                continue
            fg_tbl["included"] += 1
            corpus_items.append(
                {
                    "source_table": "focus_group_turns",
                    "agent_id": f.get("actor_agent_id", 0),
                    "city": f.get("city_name", "N/D"),
                    "stratum": f.get("stratum_code", "N/D"),
                    "age": "-",
                    "role": f.get("block_name", "FocusGroup"),
                    "channel": "focus_group",
                    "stance": f.get("attitude_segment", "neutral"),
                    "text": txt,
                    "explicit_code": str(f.get("objection_tag") or "").strip(),
                }
            )
        fg_tbl["analyzed"] = fg_tbl["included"]

        md_tbl = _init_tbl("media_exposures", len(data.media_exposures))
        for m in data.media_exposures:
            txt = str(m.get("reaction_text") or "").strip()
            if not txt:
                _add_exclusion(md_tbl, "empty_text")
                continue
            md_tbl["included"] += 1
            corpus_items.append(
                {
                    "source_table": "media_exposures",
                    "agent_id": m.get("actor_agent_id", 0),
                    "city": m.get("city_name", "N/D"),
                    "stratum": m.get("stratum_code", "N/D"),
                    "age": "-",
                    "role": m.get("piece_format", "Audiencia"),
                    "channel": m.get("channel_id", "media"),
                    "stance": "neutral",
                    "text": txt,
                    "explicit_code": "",
                }
            )
        md_tbl["analyzed"] = md_tbl["included"]

        code_counts: Counter[str] = Counter()
        code_labels: Dict[str, str] = {code: label for code, label, _ in CODEBOOK_RULES}
        quotes_by_code: Dict[str, List[Dict[str, Any]]] = {code: [] for code, _, _ in CODEBOOK_RULES}

        for item in corpus_items:
            matched_codes: List[str] = []
            explicit_raw = item.get("explicit_code") or ""
            if explicit_raw and explicit_raw.lower() not in ("ninguna", "ninguna_mayor", "none", "null"):
                dyn_code = "OBJ_" + re.sub(r"[^A-Z0-9]+", "_", explicit_raw.upper()).strip("_")[:42]
                code_labels.setdefault(dyn_code, explicit_raw.replace("_", " ").capitalize())
                quotes_by_code.setdefault(dyn_code, [])
                code_counts[dyn_code] += 1
                matched_codes.append(dyn_code)
                if len(quotes_by_code[dyn_code]) < 8:
                    citation_tag = (
                        f"[{item['agent_id']} | {item['city']} | {item['stratum']} | "
                        f"{item['age']} | {item['role']} | {item['channel']} | {item['stance']}]"
                    )
                    quotes_by_code[dyn_code].append(
                        {
                            "citation_tag": citation_tag,
                            "quote": item["text"],
                            "source_table": item["source_table"],
                        }
                    )

            for code, _, pat in CODEBOOK_RULES:
                if pat.search(item["text"]):
                    code_counts[code] += 1
                    matched_codes.append(code)
                    if len(quotes_by_code[code]) < 8:
                        citation_tag = (
                            f"[{item['agent_id']} | {item['city']} | {item['stratum']} | "
                            f"{item['age']} | {item['role']} | {item['channel']} | {item['stance']}]"
                        )
                        quotes_by_code[code].append(
                            {
                                "citation_tag": citation_tag,
                                "quote": item["text"],
                                "source_table": item["source_table"],
                            }
                        )
            item["codes"] = matched_codes

        reference_total_records = sum(row["received"] for row in reconciliation_by_table.values())
        total_texts = len(corpus_items)
        excluded_records = max(0, reference_total_records - total_texts)
        corpus_coverage_pct = (
            0.0 if reference_total_records == 0 else round(100.0 * total_texts / reference_total_records, 2)
        )
        codebook = [
            {
                "code": code,
                "label": code_labels.get(code, code),
                "mentions": int(cnt),
                "share_of_corpus_pct": round(100.0 * cnt / max(1, total_texts), 2),
                "sample_quotes": quotes_by_code.get(code, []),
            }
            for code, cnt in code_counts.most_common()
            if cnt > 0
        ]

        return {
            "status": "ok",
            "text_definition": TEXT_UNIT_DEFINITION,
            "reference_total_records": reference_total_records,
            "total_texts_indexed": total_texts,
            "excluded_records": excluded_records,
            "corpus_coverage_pct": corpus_coverage_pct,
            "reconciliation_by_table": reconciliation_by_table,
            "codebook": codebook,
        }
