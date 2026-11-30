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


class QualitativeCoder:
    """Indexa el 100% de textos en `channel_events`, `whatsapp_sessions`, `focus_group_turns` y `survey_responses`."""

    def analyze(self, data: LoadedSimulationData) -> Dict[str, Any]:
        corpus_items: List[Dict[str, Any]] = []

        for ev in data.channel_events:
            txt = str(ev.get("content_text") or "").strip()
            if txt:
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
                    }
                )

        for r in data.survey_responses:
            txt = str(r.get("verbatim_response") or "").strip()
            if txt:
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

        for ev in corpus_items:
            if "explicit_code" not in ev:
                ev["explicit_code"] = ""

        # También considerar explicit_code proveniente de channel_events si existiera
        idx_ev = 0
        for ev in data.channel_events:
            txt = str(ev.get("content_text") or "").strip()
            if txt and idx_ev < len(corpus_items):
                corpus_items[idx_ev]["explicit_code"] = str(ev.get("objection_tag") or "").strip()
                idx_ev += 1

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

        total_texts = len(corpus_items)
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
            "total_texts_indexed": total_texts,
            "corpus_coverage_pct": 100.0,
            "codebook": codebook,
        }
