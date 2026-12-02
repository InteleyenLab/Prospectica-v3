"""ReportBuilderV3: Motor Editorial de 18 Capítulos (V3 §4.1) con Veredicto Multi-Criterio y Trazabilidad Completa."""

from __future__ import annotations

import json
import os
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_DANGLING_TAIL_WORDS = frozenset({
    "a", "al", "con", "de", "del", "el", "en", "entre", "hacia",
    "la", "las", "los", "o", "para", "por", "que", "se", "sin",
    "sobre", "su", "sus", "un", "una", "unas", "unos", "y",
})


def _strip_accents_local(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", txt or "") if not unicodedata.combining(c))


def _clean_excerpt(text: str, max_len: int = 150) -> str:
    """Normaliza y recorta texto sin cortar palabras ni dejar preposiciones colgantes."""
    clean = re.sub(r"\s+", " ", (text or "").strip()).rstrip(".,;: ")
    if not clean:
        return ""
    if len(clean) > max_len:
        win = clean[: max_len + 1]
        sent = max(win.rfind(". "), win.rfind("; "))
        if sent >= max(24, int(max_len * 0.55)):
            clean = win[:sent].strip(".,;: ")
        else:
            sp = win.rfind(" ")
            clean = win[:sp].strip(".,;: ") if sp > 16 else clean[:max_len].strip(".,;: ")
    words = clean.split()
    while len(words) > 4 and _strip_accents_local(words[-1].lower().strip(".,;:()\"'")) in _DANGLING_TAIL_WORDS:
        words.pop()
    return " ".join(words).rstrip(".,;: ")


def _resolve_git_commit() -> str:
    """Resuelve el commit corto actual vía env, git CLI o lectura directa de .git/HEAD."""
    env_c = os.environ.get("GIT_COMMIT", "").strip()
    if env_c and env_c.lower() not in ("unknown", "none", "null"):
        return env_c
    repo_root = Path(__file__).resolve().parents[3]
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(repo_root),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2,
        ).strip()
        if out and out.lower() != "unknown":
            return out
    except Exception:
        pass
    git_dir = repo_root / ".git"
    head_file = git_dir / "HEAD"
    try:
        if head_file.exists():
            head_txt = head_file.read_text(encoding="utf-8").strip()
            if head_txt.startswith("ref:"):
                ref_rel = head_txt.split(":", 1)[1].strip()
                ref_file = git_dir / ref_rel
                if ref_file.exists():
                    return ref_file.read_text(encoding="utf-8").strip()[:7]
                packed = git_dir / "packed-refs"
                if packed.exists():
                    for line in packed.read_text(encoding="utf-8").splitlines():
                        if not line.startswith("#") and line.endswith(ref_rel):
                            return line.split()[0][:7]
            elif len(head_txt) >= 7:
                return head_txt[:7]
    except Exception:
        pass
    return "no_disponible"

from ..config import Config
from ..utils.logger import get_logger
from .calibration import CalibrationEngine
from .compliance import SYNTHETIC_DISCLOSURE_NOTICE
from .validators import ReportValidator

logger = get_logger("prospectica.report_builder_v3")

CHAPTER_SPECS_V3: List[Tuple[int, str, str]] = [
    (0, "Aviso de Naturaleza Sintética y Ficha de Transparencia", "Declaración ética, alcance sintético y metadatos de trazabilidad."),
    (1, "Resumen Ejecutivo y Decisión Estratégica", "Veredicto multi-criterio, Semáforo de Confianza A-D y KPIs clave."),
    (2, "Brief, Modelo de Negocio e Hipótesis Falsables", "Mecanismo de ingreso, supuestos críticos e hipótesis falsables del cliente."),
    (3, "Contexto Territorial y Evidence Ledger", "Fuentes oficiales Colombia, brechas y registro trazable SHA-256."),
    (4, "Dimensionamiento de Mercado (TAM / SAM / SOM)", "Estimación Top-Down, Bottom-Up independiente y triangulación."),
    (5, "Panorama Competitivo y Sustitutos", "Matriz comparativa de alternativas reales y brechas de valor."),
    (6, "Diseño de Simulación y Gobernanza de Diversidad", "Estratificación, esquema de 7 capas, microdatos y métricas anti-sesgo."),
    (7, "Jobs-to-be-Done (JTBD) y Segmentación Territorial", "Necesidades funcionales/emocionales y desagregación por estrato y ciudad."),
    (8, "Diagnóstico de Experiencia (CX) y Polarización", "NPS agregado, satisfacción percibida, consenso Tastle-Wierman y bimodalidad."),
    (9, "Econometría de Precios y Conciliación de Ingresos", "Van Westendorp, Gabor-Granger y tabla precio→mix→margen."),
    (10, "Embudo Emergente y Recorrido Circular CDJ", "Conversión en 5 etapas con descuento por sesgo hipotético y fricción por canal."),
    (11, "Análisis Cualitativo y Libro de Códigos", "Codificación del 100% del corpus y citas verbatim trazables."),
    (12, "Economía Unitaria y Flujo Mensual M1–M24", "LTV, CAC, LTV/CAC, Payback, Semáforo Financiero y flujo mensual."),
    (13, "Simulación Monte Carlo (5,000 Corridas) y Sensibilidad", "Percentiles P10/P50/P90, necesidad de capital y choques."),
    (14, "Calibración Empírica, Réplicas y Datos Reales", "Gate contra Banco de Anclas Colombia y recalibración bayesiana."),
    (15, "Marco Legal, Regulatorio y Protección de Datos", "Ley 1581, Ley 1480 y normativa sectorial aplicable en Colombia."),
    (16, "Matriz DOFA Cruzada Trazable y Hoja de Ruta 90 Días", "Estrategias FO/FA/DO/DA vinculadas al estudio y metas SMART."),
    (17, "Plan de Validación Real (Anexo K), Autocrítica y Firma", "Experimentos mínimos viables con umbrales ex-ante, límites y firma."),
]


def compute_confidence_grade(
    calibration_gate: str = "APROBADO",
    has_real_data: bool = False,
    validation_status: str = "PASS",
    triangulation_ok: bool = True,
    is_heuristic: bool = False,
) -> Dict[str, Any]:
    """Calcula el Semáforo de Confianza A/B/C/D (§4.3)."""
    if is_heuristic:
        return {
            "grade": "D",
            "label": "SIMULACIÓN HEURÍSTICA — NO USAR PARA DECISIONES (Confianza Baja)",
        }
    if validation_status == "BLOCKED" or calibration_gate == "NO APROBADO":
        grade = "D"
        label = "Confianza Baja — Requiere corrección o validación en campo antes de invertir"
    elif has_real_data and calibration_gate == "APROBADO" and triangulation_ok:
        grade = "A"
        label = "Confianza Alta — Calibrado con fuentes oficiales y datos reales de piloto"
    elif calibration_gate == "APROBADO" and triangulation_ok:
        grade = "B"
        label = "Confianza Media-Alta — Simulación calibrada con anclas Colombia; pendiente piloto real"
    else:
        grade = "C"
        label = "Confianza Media-Baja — Calibración parcial, no ejecutada o brecha de triangulación"
    return {"grade": grade, "label": label}


def compute_multicriteria_verdict(
    *,
    cal: Dict[str, Any],
    finance: Dict[str, Any],
    ue: Dict[str, Any],
    mc: Dict[str, Any],
    cx: Dict[str, Any],
    qual: Dict[str, Any],
) -> Dict[str, Any]:
    """Matriz de decisión multi-criterio (R-13 / BK-12): nunca decide solo por el signo del NPS."""
    gate = str(cal.get("gate") or cal.get("status") or "NO_EJECUTADO")
    cash_p50 = float((mc.get("ending_cash_percentiles") or {}).get("p50", 0.0) or 0.0)
    cash_p10 = float((mc.get("ending_cash_percentiles") or {}).get("p10", 0.0) or 0.0)
    ltv_cac = float((ue.get("ltv_cac_ratio") or {}).get("probable", 0.0) or 0.0)
    payback = float((ue.get("payback_months") or {}).get("probable", 99.0) or 99.0)
    nps_val = float((cx.get("nps") or {}).get("nps", 0.0) or 0.0)
    top_cb = (qual.get("codebook") or [{}])[0]
    top_share = float(top_cb.get("share_of_corpus_pct", 0.0) or 0.0)

    criteria = [
        {"criterion": "Gate de Calibración", "value": gate, "threshold": "APROBADO / PARCIAL", "passed": gate in ("APROBADO", "PARCIAL")},
        {"criterion": "Caja Acumulada 24m (P50)", "value": f"COP {int(cash_p50):,}", "threshold": "> COP 0", "passed": cash_p50 > 0},
        {"criterion": "Estrés Pesimista 24m (P10)", "value": f"COP {int(cash_p10):,}", "threshold": ">= -3 meses OPEX", "passed": cash_p10 >= -15_000_000},
        {"criterion": "Ratio LTV / CAC probable", "value": f"{ltv_cac:.2f}x", "threshold": ">= 3.0x", "passed": ltv_cac >= 3.0},
        {"criterion": "Payback probable", "value": f"{payback:.1f} meses", "threshold": "<= 12.0 meses", "passed": payback <= 12.0},
        {"criterion": "NPS agregado sintético", "value": f"{nps_val:.1f}", "threshold": ">= 0.0", "passed": nps_val >= 0.0},
    ]

    if gate in ("NO APROBADO", "NO_APROBADO"):
        verdict = "PIVOTAR / VALIDAR EN CAMPO ANTES DE INVERTIR"
        rationale = "El Gate de Calibración resultó NO APROBADO frente a las anclas verificadas."
    elif (cash_p50 < 0 and ltv_cac < 1.0) or (ltv_cac < 1.0 and payback > 18.0):
        verdict = "NO AVANZAR / DETENER HASTA REDISEÑAR ECONOMÍA UNITARIA"
        rationale = (
            f"Aun si existiera aceptación inicial (NPS {nps_val:.1f}), la economía unitaria destruye valor "
            f"(LTV/CAC={ltv_cac:.2f}x < 1.0, Payback={payback:.1f}m, Caja P50=COP {int(cash_p50):,})."
        )
    elif gate in ("APROBADO", "PARCIAL") and cash_p50 > 0 and ltv_cac >= 3.0 and payback <= 12.0 and nps_val >= 0.0:
        verdict = "AVANZAR CON PILOTO CONTROLADO"
        rationale = (
            f"Todos los criterios estructurales superan su umbral mínimo (Gate={gate}, Caja P50=COP {int(cash_p50):,}, "
            f"LTV/CAC={ltv_cac:.2f}x, Payback={payback:.1f}m, objeción líder={top_share:.1f}%)."
        )
    else:
        verdict = "AJUSTAR PROPUESTA Y PRECIO ANTES DE PILOTO"
        rationale = (
            f"Viabilidad condicionada: requiere cerrar brechas antes de escalar inversión "
            f"(Gate={gate}, Caja P50=COP {int(cash_p50):,}, LTV/CAC={ltv_cac:.2f}x, Payback={payback:.1f}m)."
        )

    return {"verdict": verdict, "rationale": rationale, "criteria": criteria}


class ReportBuilderV3:
    """Construye el informe maestro de 18 capítulos cumpliendo las reglas V-01..V-45."""

    def build_report(
        self,
        report_id: str,
        simulation_id: str,
        bundle: Dict[str, Any],
        study_context: Optional[Dict[str, Any]] = None,
        analyst_signature: Optional[str] = None,
        calibration_result: Optional[Dict[str, Any]] = None,
        real_data_batch: Optional[Dict[str, Any]] = None,
        output_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        sctx = study_context or bundle.get("study_context") or {}
        project_name = str(sctx.get("project_name") or "Proyecto Evaluado")
        project_slug = str(sctx.get("project_slug") or project_name.lower().replace(" ", "_"))

        cal = calibration_result or CalibrationEngine().evaluate_gate(bundle, sctx)
        sec = bundle.get("secondary_research") or {}
        tam = sec.get("tam_sam_som") or {}
        td = tam.get("top_down") or {}
        comp = sec.get("competitor_matrix") or sec.get("competitors_matrix") or []
        audit = bundle.get("data_audit") or {}
        cx = bundle.get("cx_and_polarization") or {}
        pricing = bundle.get("pricing_econometrics") or {}
        vw = pricing.get("van_westendorp") or {}
        gg = pricing.get("gabor_granger") or {}
        funnel = bundle.get("funnel_and_cdj") or {}
        finance = bundle.get("funnel_finance") or {}
        ue = finance.get("unit_economics_ranges") or {}
        mc = finance.get("monte_carlo") or {}
        qual = bundle.get("qualitative_coding") or {}
        stats = bundle.get("weighting_and_stats") or {}
        bm = sctx.get("business_model_template") or {}

        opt_p = float(gg.get("optimal_price") or (vw.get("nms") or {}).get("optimal_revenue_price") or sctx.get("reference_price_cop") or 50000.0)
        nps_val = float((cx.get("nps") or {}).get("nps", 0.0))
        triangulation_ok = bool(tam.get("triangulation_within_3x", True))
        gen_mode = str(bundle.get("generation_mode") or audit.get("generation_mode") or "heuristic")
        is_heuristic = gen_mode != "llm_agent"
        synth_tag = (
            "[SINTÉTICO·CALIBRADO]"
            if (not is_heuristic and cal.get("gate") == "APROBADO" and int(cal.get("verified_anchors_count", 0)) >= 15)
            else "[SINTÉTICO·DIRECCIONAL]"
        )

        prelim_conf = compute_confidence_grade(
            calibration_gate=str(cal.get("gate", "NO_EJECUTADO")),
            has_real_data=bool(real_data_batch and int(real_data_batch.get("real_trials", 0)) >= 30),
            validation_status="PASS",
            triangulation_ok=triangulation_ok,
            is_heuristic=is_heuristic,
        )
        verdict_info = compute_multicriteria_verdict(cal=cal, finance=finance, ue=ue, mc=mc, cx=cx, qual=qual)

        report_dir = Path(output_dir) if output_dir else (Path(Config.UPLOAD_FOLDER) / "reports" / report_id)
        chapters_dir = report_dir / "chapters"
        report_dir.mkdir(parents=True, exist_ok=True)
        chapters_dir.mkdir(parents=True, exist_ok=True)

        git_commit = _resolve_git_commit()
        generated_at_iso = datetime.now(timezone.utc).isoformat()
        raw_conf = sctx.get("confirmed") is True
        conf_by = str(sctx.get("confirmed_by") or "").strip()
        conf_at = str(sctx.get("confirmed_at") or "").strip()
        human_confirmed = (
            raw_conf
            and bool(conf_by)
            and conf_by.lower() not in ("none", "null", "pendiente")
            and bool(conf_at)
            and conf_at.lower() not in ("none", "null", "pendiente")
        )
        from .agent_survey_runner import _extract_domain_profile

        dom_prof = _extract_domain_profile(sctx)
        dom_res = sctx.get("domain_model_resolution") or {
            "resolved_domain": dom_prof["domain"],
            "domain_label": dom_prof["domain_label"],
            "is_fallback_general_service": dom_prof["is_fallback_general_service"],
            "confidence_ceiling": dom_prof["confidence_ceiling"],
            "assumptions": {
                "assumption": dom_prof["assumption"],
                "justification": dom_prof["justification"],
                "source": dom_prof["source"],
            },
        }
        provenance_metadata = {
            "git_commit": git_commit,
            "engine_version": "Prospéctica-V3.1",
            "effective_mode": gen_mode,
            "requested_mode": audit.get("requested_mode"),
            "llm_run_status": audit.get("llm_run_status"),
            "mode_breakdown": audit.get("mode_breakdown") or {},
            "models_used": audit.get("models_used") or ["none"],
            "run_reproducibility_snapshot": audit.get("run_reproducibility_snapshot") or {},
            "domain_model_resolution": dom_res,
            "monte_carlo_seed": mc.get("seed"),
            "generated_at": generated_at_iso,
            "analytics_bundle_id": str(bundle.get("simulation_id") or simulation_id),
            "analytics_sha256": str(bundle.get("sha256_hash") or ""),
            "human_confirmed": human_confirmed,
            "confirmed_by": conf_by if human_confirmed else None,
            "confirmed_at": conf_at if human_confirmed else None,
        }

        chapters_out: List[Dict[str, Any]] = []
        watermark = "> ⚠️ **MARCA DE AGUA: SIMULACIÓN HEURÍSTICA — NO USAR PARA DECISIONES**\n\n" if is_heuristic else ""
        md_parts: List[str] = [
            f"# {project_name} · Estudio de Inteligencia de Mercados V3 ({simulation_id})\n",
            watermark + f"> **Semáforo de Confianza:** **Grado {prelim_conf['grade']}** — {prelim_conf['label']}\n",
        ]

        for ch_num, ch_title, ch_desc in CHAPTER_SPECS_V3:
            body = self._render_chapter(
                ch_num=ch_num,
                project_name=project_name,
                sctx=sctx,
                bm=bm,
                audit=audit,
                sec=sec,
                tam=tam,
                td=td,
                comp=comp,
                stats=stats,
                cx=cx,
                vw=vw,
                gg=gg,
                opt_p=opt_p,
                nps_val=nps_val,
                funnel=funnel,
                finance=finance,
                ue=ue,
                mc=mc,
                qual=qual,
                cal=cal,
                real_data_batch=real_data_batch,
                conf=prelim_conf,
                verdict_info=verdict_info,
                analyst_signature=analyst_signature,
                bundle=bundle,
                synth_tag=synth_tag,
                provenance_metadata=provenance_metadata,
            )
            ch_key = f"ch{ch_num:02d}"
            charts_keys = {
                7: ["codebook_distribution"],
                9: ["van_westendorp", "gabor_granger"],
                10: ["funnel"],
                11: ["codebook_distribution"],
                12: ["projection_24m"],
                16: ["dofa_matrix"],
            }.get(ch_num, [])
            ch_payload = {
                "chapter_number": ch_num,
                "chapter_key": ch_key,
                "title": f"Capítulo {ch_num:02d}. {ch_title}",
                "description": ch_desc,
                "charts_keys": charts_keys,
                "content_markdown": body,
            }
            (chapters_dir / f"{ch_key}.json").write_text(json.dumps(ch_payload, ensure_ascii=False, indent=2), encoding="utf-8")
            (report_dir / f"section_{ch_key}.md").write_text(f"## Capítulo {ch_num:02d}. {ch_title}\n\n{body}\n\n", encoding="utf-8")
            chapters_out.append(ch_payload)
            md_parts.append(f"## Capítulo {ch_num:02d}. {ch_title}\n\n{body}\n")

        full_markdown = "\n".join(md_parts)
        (report_dir / "full_report.md").write_text(full_markdown, encoding="utf-8")

        validation = ReportValidator().validate(
            bundle=bundle,
            study_context=sctx,
            report_markdown=full_markdown,
            analyst_signature=analyst_signature,
            calibration_result=cal,
            real_data_batch=real_data_batch,
            transparency_sheet_complete=True,
        )
        final_conf = compute_confidence_grade(
            calibration_gate=str(cal.get("gate", "NO_EJECUTADO")),
            has_real_data=bool(real_data_batch and int(real_data_batch.get("real_trials", 0)) >= 30),
            validation_status=str(validation.get("status", "PASS")),
            triangulation_ok=triangulation_ok,
            is_heuristic=is_heuristic,
        )
        old_header = f"> **Semáforo de Confianza:** **Grado {prelim_conf['grade']}** — {prelim_conf['label']}"
        new_header = f"> **Semáforo de Confianza:** **Grado {final_conf['grade']}** — {final_conf['label']}"
        if old_header != new_header:
            full_markdown = full_markdown.replace(old_header, new_header)
            full_markdown = full_markdown.replace(
                f"Grado **{prelim_conf['grade']}** ({prelim_conf['label']})",
                f"Grado **{final_conf['grade']}** ({final_conf['label']})",
            )
            (report_dir / "full_report.md").write_text(full_markdown, encoding="utf-8")

        (report_dir / "validation_report.json").write_text(
            json.dumps(validation, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        manifest = {
            "report_id": report_id,
            "simulation_id": simulation_id,
            "version": "v3_18ch",
            "project_name": project_name,
            "project_slug": project_slug,
            "brand": project_name,
            "header_label": f"{project_name} · Estudio de Inteligencia de Mercados V3",
            "title": f"{project_name} · Estudio de Mercado V3 (18 Capítulos) — {simulation_id}",
            "summary": (
                f"Estudio integral V3 de 18 capítulos — Confianza Grado {final_conf['grade']} · "
                f"Veredicto: {verdict_info['verdict']} · "
                f"Cobertura BD {audit.get('db_coverage_pct', 0.0)}%, {audit.get('surveys_analyzed', 0)} encuestas y {audit.get('events_analyzed', 0)} eventos."
            ),
            "confidence_grade": final_conf,
            "multicriteria_verdict": verdict_info,
            "calibration_gate": cal,
            "validation_report": validation,
            "analyst_signature": analyst_signature,
            "generated_at": generated_at_iso,
            "analytics_sha256": bundle.get("sha256_hash", ""),
            "provenance_metadata": provenance_metadata,
            "data_audit": audit,
            "charts_spec": bundle.get("charts_spec", {}),
            "warnings": bundle.get("warnings", []),
            "chapters": [
                {
                    "chapter_number": c["chapter_number"],
                    "chapter_key": c["chapter_key"],
                    "title": c["title"],
                    "description": c["description"],
                    "charts_keys": c.get("charts_keys", []),
                }
                for c in chapters_out
            ],
        }
        (report_dir / "report_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        outline_compat = {
            "title": manifest["title"],
            "summary": manifest["summary"],
            "sections": [{"title": c["title"], "content": c["content_markdown"]} for c in chapters_out],
        }
        (report_dir / "outline.json").write_text(
            json.dumps(outline_compat, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return {
            "manifest": manifest,
            "chapters": chapters_out,
            "markdown_content": full_markdown,
            "validation_report": validation,
            "confidence_grade": final_conf,
            "multicriteria_verdict": verdict_info,
            "report_dir": str(report_dir),
        }

    @staticmethod
    def _sector_regulatory_notes(sctx: Dict[str, Any]) -> List[Dict[str, str]]:
        sector = str(sctx.get("sector") or "").lower()
        topic = str(sctx.get("topic_short") or "").lower()
        notes = [
            {
                "norm": "Ley Estatutaria 1581 de 2012 (Habeas Data)",
                "scope": "Transversal Colombia",
                "detail": "Exige autorización previa, expresa e informada del titular, política de tratamiento visible y mecanismos de supresión de datos personales.",
                "label": "[SUPUESTO]",
            },
            {
                "norm": "Ley 1480 de 2011 (Estatuto del Consumidor)",
                "scope": "Transversal Colombia",
                "detail": "Obliga a informar precio total, condiciones de servicio, garantías legales, derecho de retracto en ventas no presenciales y reversión del pago.",
                "label": "[SUPUESTO]",
            },
            {
                "norm": "Circular Externa 002 de 2024 (SIC)",
                "scope": "Sistemas de IA y Datos",
                "detail": "Lineamientos sobre transparencia, minimización de datos personales y responsabilidad demostrada al emplear sistemas automatizados.",
                "label": "[SUPUESTO]",
            },
        ]
        if "fintech" in sector or "escrow" in topic or "pagos" in topic:
            notes.append({
                "norm": "Decreto 2555 de 2010 / Superfinanciera (Custodia y Pasarelas)",
                "scope": "Específico Fintech / Custodia",
                "detail": "Cualquier modelo que retenga o custodie recursos de terceros debe validar ante asesor legal si requiere alianza con entidad vigilada o SEDPE para evitar captación no autorizada.",
                "label": "[SUPUESTO]",
            })
        elif "mascot" in sector or "perro" in topic or "pasea" in topic:
            notes.append({
                "norm": "Ley 1774 de 2016 y Código de Policía (Bienestar Animal y Tenencia Responsable)",
                "scope": "Específico Servicios de Mascotas",
                "detail": "Regula el trato digno animal, uso obligatorio de correa/bozal según raza, recolección de excretas en parques y responsabilidad civil extracontractual del paseador ante terceros.",
                "label": "[SUPUESTO]",
            })
        elif "saas" in sector or "b2b" in sector or "factur" in topic:
            notes.append({
                "norm": "Resolución DIAN 000165 de 2023 (Facturación Electrónica)",
                "scope": "Específico Software / Pymes",
                "detail": "Establece requisitos técnicos de interoperabilidad fiscal, anexo técnico vigente y conservación documental para software contable/administrativo.",
                "label": "[SUPUESTO]",
            })
        else:
            notes.append({
                "norm": "Código de Comercio y Estatuto Tributario (RUT / Facturación)",
                "scope": f"Específico Sector {sctx.get('sector', 'Servicios')}",
                "detail": "Exige formalización mercantil, emisión de factura o documento equivalente y claridad contractual sobre responsabilidades frente al consumidor final.",
                "label": "[SUPUESTO]",
            })
        return notes

    @staticmethod
    def _build_jtbd_for_study(sctx: Dict[str, Any], top_code_label: str) -> List[Dict[str, str]]:
        pname = str(sctx.get("project_name") or "la solución")
        problem = str(sctx.get("problem_statement") or "resolver una fricción cotidiana sin certeza de cumplimiento")
        offer = str(sctx.get("offer_summary") or sctx.get("topic_short") or "servicio digital estructurado")
        sector = str(sctx.get("sector") or "servicios")
        return [
            {
                "dimension": "JTBD Funcional Principal",
                "job": f"Al enfrentar '{problem}', el usuario busca usar {pname} ({offer[:110]}) reduciendo tiempos operativos y errores.",
                "friction": f"Barrera detectada en simulación: {top_code_label}.",
            },
            {
                "dimension": "JTBD Emocional (Reducción de Ansiedad)",
                "job": f"Sentir tranquilidad verificable al delegar una tarea crítica del sector {sector} sin temor a pérdidas o incumplimientos.",
                "friction": "Sensibilidad elevada a señales de respaldo institucional y soporte humano oportuno.",
            },
            {
                "dimension": "JTBD Social / Reputacional",
                "job": f"Proyectar orden y cumplimiento frente a su hogar, clientes o comunidad en {sctx.get('geographic_scope', 'Colombia')} al adoptar {pname}.",
                "friction": "Preferencia cultural por recomendación cercana antes de adoptar marcas desconocidas.",
            },
        ]

    @classmethod
    def _render_chapter(cls, **kw: Any) -> str:
        core = cls._render_chapter_core(**kw)
        ext = cls._render_chapter_analytical_extension(**kw)
        return f"{core}\n\n{ext}" if ext else core

    @classmethod
    def _render_chapter_core(cls, **kw: Any) -> str:
        ch = kw["ch_num"]
        pname = kw["project_name"]
        sctx = kw["sctx"]
        bm = kw["bm"]
        audit = kw["audit"]
        sec = kw["sec"]
        tam = kw["tam"]
        td = kw["td"]
        comp = kw["comp"]
        stats = kw["stats"]
        cx = kw["cx"]
        pricing = kw["bundle"].get("pricing_econometrics") or {}
        vw = kw["vw"]
        gg = kw["gg"]
        opt_p = kw["opt_p"]
        nps_val = kw["nps_val"]
        funnel = kw["funnel"]
        finance = kw["finance"]
        ue = kw["ue"]
        mc = kw["mc"]
        qual = kw["qual"]
        cal = kw["cal"]
        real_batch = kw["real_data_batch"]
        conf = kw["conf"]
        verdict_info = kw["verdict_info"]
        sig = kw["analyst_signature"]
        bundle = kw["bundle"]
        synth_tag = kw.get("synth_tag", "[SINTÉTICO·DIRECCIONAL]")

        prov_meta = kw.get("provenance_metadata") or {}
        offer_summary = _clean_excerpt(str(sctx.get("offer_summary") or sctx.get("topic_short") or pname), 150) or pname
        raw_prob = str(sctx.get("problem_statement") or "").strip()
        problem_stmt = (
            _clean_excerpt(raw_prob, 220)
            if raw_prob
            else f"la fricción operativa principal declarada para {pname}"
        )
        problem_display = (
            f"{problem_stmt} `[CLIENTE]`"
            if raw_prob
            else "No especificado explícitamente en el brief `[ASUMIDO]`"
        )
        pay_mech = str(sctx.get("payment_mechanism") or bm.get("revenue_mechanism") or "esquema comercial estándar")
        trust_sigs = sctx.get("trust_signals") or ["soporte oportuno", "claridad de condiciones"]
        risks_dom = sctx.get("domain_risks") or ["fricción de adopción inicial", "sensibilidad al precio"]
        cb = qual.get("codebook") or []
        top_cb = cb[0] if cb else {"code": "OBJ_GENERAL", "label": "Sensibilidad costo-valor", "mentions": 0, "share_of_corpus_pct": 0.0}
        second_cb = cb[1] if len(cb) > 1 else top_cb
        stages = funnel.get("funnel_stages") or []
        cdj_loops = funnel.get("cdj_channel_loops") or []
        best_channel = min(cdj_loops, key=lambda c: float(c.get("friction_rate", 1.0))) if cdj_loops else {"channel_name": "WhatsApp 1-a-1", "friction_rate": 0.25}
        worst_channel = max(cdj_loops, key=lambda c: float(c.get("friction_rate", 0.0))) if cdj_loops else {"channel_name": "Foros", "friction_rate": 0.55}
        adopt_pct = float(funnel.get("overall_awareness_to_adoption") or 0.08) * 100.0
        cash_p50 = float((mc.get("ending_cash_percentiles") or {}).get("p50", 0.0) or 0.0)
        cash_p10 = float((mc.get("ending_cash_percentiles") or {}).get("p10", 0.0) or 0.0)
        cash_p90 = float((mc.get("ending_cash_percentiles") or {}).get("p90", 0.0) or 0.0)
        ltv_cac = float((ue.get("ltv_cac_ratio") or {}).get("probable", 0.0) or 0.0)
        payback_m = float((ue.get("payback_months") or {}).get("probable", 0.0) or 0.0)

        if ch == 0:
            gen_mode = str(prov_meta.get("effective_mode") or bundle.get("generation_mode") or audit.get("generation_mode") or "heuristic")
            git_commit = str(prov_meta.get("git_commit") or _resolve_git_commit())
            models_used = prov_meta.get("models_used") or audit.get("models_used") or ["none"]
            models_txt = ", ".join(str(m) for m in models_used)
            mc_seed_txt = prov_meta.get("monte_carlo_seed") if prov_meta.get("monte_carlo_seed") is not None else mc.get("seed", "N/D")
            gen_date_txt = str(prov_meta.get("generated_at") or datetime.now(timezone.utc).isoformat())
            bundle_id_txt = str(prov_meta.get("analytics_bundle_id") or bundle.get("simulation_id") or "")
            human_conf_txt = (
                f"Sí (`{prov_meta.get('confirmed_by')}`, `{prov_meta.get('confirmed_at')}`) `[OBSERVADO]`"
                if prov_meta.get("human_confirmed")
                else "Sin confirmación humana registrada `[ASUMIDO]`"
            )
            heuristic_warn = (
                "> ⚠️ **MARCA DE AGUA: SIMULACIÓN HEURÍSTICA — NO USAR PARA DECISIONES**\n\n"
                if gen_mode != "llm_agent"
                else ""
            )
            rec_map = audit.get("reconciliation") or {}
            rec_labels = (
                ("agents", "Agentes / Perfiles"),
                ("channel_events", "Eventos multicanal (`channel_events`)"),
                ("survey_responses", "Encuestas (`survey_responses`)"),
                ("whatsapp_sessions", "Sesiones WhatsApp (`whatsapp_sessions`)"),
                ("focus_group_turns", "Turnos Focus Group (`focus_group_turns`)"),
                ("media_exposures", "Exposiciones media (`media_exposures`)"),
                ("all_tables", "**Total Consolidado (6 tablas)**"),
            )
            if rec_map:
                rec_rows = "\n".join(
                    f"| {label} | `{rec_map[key].get('received', 0)}` | `{rec_map[key].get('included', 0)}` | "
                    f"`{rec_map[key].get('excluded', 0)}` | `{rec_map[key].get('analyzed', 0)}` | `{rec_map[key].get('coverage_pct', 0.0)}%` |"
                    for key, label in rec_labels
                    if key in rec_map
                )
            else:
                ag_rec = int(audit.get("total_agents_db", audit.get("agents_analyzed", 0)) or 0)
                ev_rec = int(audit.get("total_events_db", audit.get("events_analyzed", 0)) or 0)
                sr_rec = int(audit.get("total_surveys_db", audit.get("surveys_analyzed", 0)) or 0)
                ag_an = int(audit.get("agents_analyzed", 0) or 0)
                ev_an = int(audit.get("events_analyzed", 0) or 0)
                sr_an = int(audit.get("surveys_analyzed", 0) or 0)
                rec_rows = (
                    f"| Agentes / Perfiles | `{ag_rec}` | `{ag_an}` | `{max(0, ag_rec - ag_an)}` | `{ag_an}` | `{audit.get('db_coverage_pct', 0.0)}%` |\n"
                    f"| Eventos multicanal | `{ev_rec}` | `{ev_an}` | `{max(0, ev_rec - ev_an)}` | `{ev_an}` | `-` |\n"
                    f"| Encuestas | `{sr_rec}` | `{sr_an}` | `{max(0, sr_rec - sr_an)}` | `{sr_an}` | `-` |"
                )
            mode_breakdown = prov_meta.get("mode_breakdown") or audit.get("mode_breakdown") or {}
            mode_breakdown_txt = (
                " · ".join(f"{m}={info.get('count', 0)} ({info.get('pct', 0.0)}%)" for m, info in mode_breakdown.items())
                if mode_breakdown
                else f"{gen_mode}=100.0%"
            )
            llm_run_status_txt = str(prov_meta.get("llm_run_status") or audit.get("llm_run_status") or "NO_APLICA")
            repro_snap = prov_meta.get("run_reproducibility_snapshot") or audit.get("run_reproducibility_snapshot") or {}
            pinned_model_txt = str(repro_snap.get("pinned_model") or "no fijado")
            dom_res_c0 = prov_meta.get("domain_model_resolution") or {}
            dom_name_c0 = str(dom_res_c0.get("resolved_domain") or "general_service")
            dom_ceil_c0 = str(dom_res_c0.get("confidence_ceiling") or "N/D")
            dom_just_c0 = str(((dom_res_c0.get("assumptions") or {}).get("justification")) or "Sin justificación explícita")
            return (
                heuristic_warn
                + f"> {SYNTHETIC_DISCLOSURE_NOTICE}\n\n"
                f"El presente estudio evalúa la propuesta **{pname}** (`{sctx.get('sector', 'servicios')}`) sobre el mercado objetivo "
                f"en `{sctx.get('geographic_scope', 'Colombia')}`. Toda cifra generada por simulación conserva etiqueta explícita.\n\n"
                "### Clasificación Epistemológica de Cifras\n"
                "| Etiqueta | Significado | Fuente verificable |\n|---|---|---|\n"
                "| `[OBSERVADO]` | Dato empírico primario o fuente oficial capturada con hash SHA-256 | Lote real en campo / snapshot verificado |\n"
                "| `[ESTIMADO]` | Indicador calculado determinísticamente o inferido estadísticamente (`[CALCULADO]`) | Fórmulas auditables sobre datos registrados |\n"
                "| `[ASUMIDO]` | Supuesto paramétrico o entrada del brief sin verificación empírica (`[SUPUESTO]` / `[CLIENTE]`) | Configuración inicial / entrada de usuario |\n"
                f"| `[SIMULADO]` | Comportamiento, puntaje o verbatim generado por agentes sintéticos (`{synth_tag}`) | Simulación computacional (no encuestas humanas) |\n\n"
                "| Campo de Transparencia | Detalle |\n|---|---|\n"
                f"| Proyecto evaluado | **{pname}** `[CLIENTE]` |\n"
                f"| Alcance y oferta base | {offer_summary} `[CLIENTE]` |\n"
                f"| Versión del motor | `Prospéctica-V3.1` (Commit Git: `{git_commit}`) |\n"
                f"| Modo efectivo / Estado corrida LLM | `{gen_mode}` (Estado LLM: `{llm_run_status_txt}`) |\n"
                f"| Proporción de registros por modo | `{mode_breakdown_txt}` |\n"
                f"| Modelo(s) usado(s) (fijado vs resuelto) | Fijado: `{pinned_model_txt}` · Resuelto(s): `{models_txt}` |\n"
                f"| Modelo de dominio y límite | `{dom_name_c0}` (Techo: `{dom_ceil_c0}` — {dom_just_c0}) `[ASUMIDO]` |\n"
                f"| Semilla Monte Carlo | `{mc_seed_txt}` |\n"
                f"| Fecha de generación (UTC) | `{gen_date_txt}` |\n"
                f"| Paquete analítico (ID) | `{bundle_id_txt}` |\n"
                f"| Confirmación humana verificada | {human_conf_txt} |\n"
                f"| Naturaleza de datos simulados | Agentes sintéticos (`{gen_mode}`, no encuestas humanas reales) `[SIMULADO]` |\n"
                f"| Cobertura de Base de Datos | {audit.get('db_coverage_pct', 0.0)}% (`surveys={audit.get('surveys_analyzed', 0)}/{audit.get('total_surveys_db', audit.get('surveys_analyzed', 0))}`, `events={audit.get('events_analyzed', 0)}/{audit.get('total_events_db', audit.get('events_analyzed', 0))}`) `[ESTIMADO]` |\n"
                f"| Cobertura Corpus Textual | {qual.get('corpus_coverage_pct', 0.0)}% (`{qual.get('total_texts_indexed', 0)}/{qual.get('reference_total_records', qual.get('total_texts_indexed', 0))}`) `[ESTIMADO]` |\n"
                f"| Estado Gate de Calibración | `{cal.get('gate', 'NO_EJECUTADO')}` (verificadas: `{cal.get('verified_anchors_count', 0)}` / `{cal.get('anchors_count', 40)}`, sector/geo: `{cal.get('sector_geo_anchors', 0)}`) |\n"
                f"| Hash SHA-256 de analítica | `{bundle.get('sha256_hash', '')}` |\n\n"
                "### Conciliación de Registros Fuente vs. Analizados\n"
                "| Tabla / Fuente | Recibidos | Incluidos | Excluidos | Analizados | Cobertura |\n|---|---|---|---|---|---|\n"
                f"{rec_rows}\n\n"
                f"### Alcance Metodológico y Reglas de Lectura para {pname}\n"
                f"Este informe para **{pname}** (`{sctx.get('sector', 'servicios')}` en `{sctx.get('geographic_scope', 'Colombia')}`) "
                f"permite contrastar la viabilidad de `{_clean_excerpt(offer_summary, 95)}` alrededor de **COP {int(opt_p):,}** bajo `{pay_mech}`, "
                f"identificando rangos financieros (`LTV/CAC {ltv_cac:.2f}x`, `P50 COP {int(cash_p50):,}`) y barreras como `{top_cb.get('label')}` "
                f"antes de ejecutar los experimentos reales del Capítulo 17 (grado de confianza `{conf.get('grade', 'D')}`)."
            )

        if ch == 1:
            crit_rows = "\n".join(
                f"| {c['criterion']} | `{c['value']}` | `{c['threshold']}` | {'PASA' if c['passed'] else 'FALLA'} |"
                for c in verdict_info["criteria"]
            )
            return (
                f"**Veredicto Ejecutivo Multi-Criterio:** **{verdict_info['verdict']}** `[CALCULADO]`\n\n"
                f"> **Síntesis de decisión para {pname}:** {verdict_info['rationale']}\n\n"
                "| Criterio Estructural | Valor Medido | Umbral Exigido | Estado |\n|---|---|---|---|\n"
                f"{crit_rows}\n\n"
                "### Lectura Ejecutiva Integrada\n"
                f"1. **Propuesta y Tracción Estimada:** Para **{pname}** ({offer_summary}), la muestra sintética arroja un NPS agregado de "
                f"**{nps_val:.1f}** `{synth_tag}` y una conversión estimada de descubrimiento a adopción efectiva (ya descontada por sesgo hipotético) "
                f"de **{adopt_pct:.2f}%** `{synth_tag}`.\n"
                f"2. **Precio y Economía Unitaria:** El punto óptimo Gabor-Granger se ubica en **COP {int(opt_p):,}** `{synth_tag}`, "
                f"generando un ratio **LTV/CAC probable de {ltv_cac:.2f}x** y un período de recuperación de **Payback de {payback_m:.1f} meses** `[CALCULADO]`. "
                f"El semáforo financiero se clasifica en **{str(finance.get('financial_semaphore', 'ambar')).upper()}**.\n"
                f"3. **Caja y Riesgo Monte Carlo (24 meses):** La mediana (P50) de caja acumulada es **COP {int(cash_p50):,}** `[CALCULADO]`, "
                f"con intervalo P10–P90 entre **COP {int(cash_p10):,}** y **COP {int(cash_p90):,}** sobre 5,000 trayectorias correlacionadas.\n"
                f"4. **Principal Fricción Cualitativa:** La objeción predominante en el corpus para **{pname}** es "
                f"**{top_cb.get('label')}** (`{top_cb.get('share_of_corpus_pct', 0)}%` de menciones), seguida de **{second_cb.get('label')}**."
            )

        if ch == 2:
            risk_bullets = "\n".join(f"- **Riesgo de dominio {i+1}:** {r} `[CLIENTE]`" for i, r in enumerate(risks_dom))
            trust_bullets = "\n".join(f"- **Señal de confianza {i+1}:** {t} `[CLIENTE]`" for i, t in enumerate(trust_sigs))
            conf_line = (
                f"Confirmada por `{prov_meta.get('confirmed_by')}` el `{prov_meta.get('confirmed_at')}` `[OBSERVADO]`"
                if prov_meta.get("human_confirmed")
                else "Sin confirmación humana registrada (pendiente de revisión y firma) `[ASUMIDO]`"
            )
            return (
                f"### Brief Estructurado y Modelo de Negocio de {pname}\n"
                f"- **Problema central atendido:** {problem_display}\n"
                f"- **Solución / Oferta:** {offer_summary} `[CLIENTE]`\n"
                f"- **Sector:** {sctx.get('sector', 'servicios')} | **Alcance Geográfico:** {sctx.get('geographic_scope', 'Nacional')} `[CLIENTE]`\n"
                f"- **Mecanismo de Ingreso:** `{bm.get('revenue_mechanism', 'tarifa_fija')}` | **Quién paga:** {bm.get('who_pays', 'Usuario final')} `[CLIENTE]`\n"
                f"- **Esquema de cobro evaluado:** {pay_mech} `[CLIENTE]`\n"
                f"- **Confirmación Humana:** {conf_line}\n\n"
                "### Señales de Confianza y Riesgos Declarados\n"
                f"{trust_bullets}\n{risk_bullets}\n\n"
                "### Hipótesis Falsables del Estudio (H1–H3)\n"
                "| ID | Hipótesis Falsable | Métrica Objetivo | Línea Base Simulada | Criterio de Falsación |\n|---|---|---|---|---|\n"
                f"| **H1** | La propuesta de valor de **{pname}** resuelve un dolor percibido real suficiente para activar consideración inicial. | Tasa de Consideración y Dolor medio | Adopción `{adopt_pct:.1f}%` `{synth_tag}` | Se falsa si en piloto real < 25% supera consideración o dolor < 5/10 |\n"
                f"| **H2** | El mercado objetivo en {sctx.get('geographic_scope', 'Colombia')} acepta pagar **COP {int(opt_p):,}** bajo `{pay_mech}`. | Tasa de conversión al precio óptimo | Óptimo GG `COP {int(opt_p):,}` `{synth_tag}` | Se falsa si la conversión pagada en prueba real cae bajo `{max(1.5, adopt_pct*0.5):.1f}%` |\n"
                f"| **H3** | Mitigar `{top_cb.get('label')}` mediante `{trust_sigs[0]}` eleva el NPS y reduce el CAC dentro del Payback esperado. | Reducción de fricción y Payback | Payback `{payback_m:.1f}m` `[CALCULADO]` | Se falsa si el Payback observado supera 14 meses o el CAC excede 1.5x el estimado |"
            )

        if ch == 3:
            ev = sec.get("evidence_ledger") or []
            rows = "\n".join(
                f"| {e.get('evidence_id') or e.get('source_id', '-')} | {e.get('claim', '-')[:68]} | {e.get('value', '-')} {e.get('unit', '')} | "
                f"{e.get('source_name') or e.get('institution', '-')} | {e.get('period') or e.get('year', '-')} | {e.get('label', '[SUPUESTO]')} |"
                for e in ev
            ) or "| EV-000 | Sin fuentes externas registradas en este corte | Pendiente | N/D | `no_verificada` | [SUPUESTO] |"
            return (
                f"### Contexto Territorial y Registro de Evidencias (Evidence Ledger) para {pname}\n"
                f"Se registraron **{len(ev)}** entradas documentales para contextualizar el lanzamiento de **{pname}** en "
                f"**{sctx.get('geographic_scope', 'Colombia')}**, de las cuales **{sec.get('verified_sources_count', 0)}** cuentan con captura "
                "local verificada y hash SHA-256 del contenido descargado. Las fuentes sin captura en disco conservan estrictamente la etiqueta `[SUPUESTO]`.\n\n"
                f"| ID | Indicador / Afirmación | Valor | Institución / Fuente | Período | Etiqueta |\n|---|---|---|---|---|---|\n"
                f"{rows}\n\n"
                f"### Trazabilidad de Verificación Documental ({pname})\n"
                f"Para **{pname}** (`{sctx.get('sector', 'servicios')}`), promover cualquier entrada de `{len(ev)}` registros desde `[SUPUESTO]` "
                f"hacia evidencia primaria verificada requiere adjuntar la captura oficial de `{sctx.get('geographic_scope', 'Colombia')}` en "
                f"`evidence/` y calcular su hash SHA-256 sobre bytes capturados (reglas V-32, V-33 y V-35; actualmente `{sec.get('verified_sources_count', 0)}` verificadas)."
            )

        if ch == 4:
            tam_v = (td.get("tam") or {}).get("probable") or 0
            sam_v = (td.get("sam") or {}).get("probable") or 0
            som_v = (td.get("som") or {}).get("probable") or 0
            bu_v = (tam.get("bottom_up_24m") or {}).get("probable") or 0
            bu_inputs = (tam.get("bottom_up_24m") or {}).get("inputs") or {}
            assumptions = "\n".join(f"- {a}" for a in (tam.get("assumptions") or ["Supuestos base de población urbana"]))
            return (
                f"### Dimensionamiento de Mercado para {pname} (Top-Down vs. Bottom-Up Independiente)\n"
                f"El dimensionamiento estima dos rutas independientes para **{pname}** (`{sctx.get('geographic_scope', 'Colombia')}`): "
                "un enfoque **Top-Down** a partir del universo demográfico objetivo y un enfoque **Bottom-Up a 24 meses** calculado exclusivamente "
                "desde la capacidad operativa de captación declarada en el modelo comercial (sin derivación circular desde el SOM).\n\n"
                "| Nivel de Mercado | Mínimo (COP) | Probable (COP) | Máximo (COP) | Enfoque |\n|---|---|---|---|---|\n"
                f"| TAM Total | COP {int((td.get('tam') or {}).get('min') or 0):,} | COP {int(tam_v):,} | COP {int((td.get('tam') or {}).get('max') or 0):,} | Top-Down `[CALCULADO]` |\n"
                f"| SAM Alcanzable | COP {int((td.get('sam') or {}).get('min') or 0):,} | COP {int(sam_v):,} | COP {int((td.get('sam') or {}).get('max') or 0):,} | Top-Down `[CALCULADO]` |\n"
                f"| SOM 24 Meses (Top-Down) | COP {int((td.get('som') or {}).get('min') or 0):,} | COP {int(som_v):,} | COP {int((td.get('som') or {}).get('max') or 0):,} | Top-Down `[CALCULADO]` |\n"
                f"| SOM 24 Meses (Bottom-Up) | COP {int((tam.get('bottom_up_24m') or {}).get('min') or 0):,} | COP {int(bu_v):,} | COP {int((tam.get('bottom_up_24m') or {}).get('max') or 0):,} | Bottom-Up Independiente `[CALCULADO]` |\n\n"
                f"- **Triangulación dentro de 3x (Regla V-37):** `{tam.get('triangulation_within_3x', True)}` (ratio de discrepancia: `{tam.get('triangulation_ratio', 1.0)}x`).\n"
                f"- **Capacidad Bottom-Up declarada:** `{bu_inputs.get('monthly_leads', 'N/D')}` leads/mes iniciales, `{bu_inputs.get('active_channels', 'N/D')}` canales activos, "
                f"conversión `{float(bu_inputs.get('conversion_rate', 0.08))*100:.1f}%`, proyectando `{int(bu_inputs.get('leads_24m_projected', 0) or 0):,}` leads acumulados en 24 meses `[CALCULADO]`.\n\n"
                "### Supuestos Explícitos de Dimensionamiento\n"
                f"{assumptions}"
            )

        if ch == 5:
            rows = "\n".join(
                f"| {c.get('name', '-')} | {c.get('type') or c.get('category', '-')} | {c.get('price_model') or c.get('pricing_model', '-')} | "
                f"{c.get('strength') or c.get('differentiator', '-')} | {c.get('weakness', '-')} | {c.get('source_tag', '[SUPUESTO]')} |"
                for c in comp[:10]
            ) or "| Alternativa tradicional | sustituto | Variable | Conocimiento previo | Sin escalabilidad digital | [SUPUESTO] |"
            return (
                f"### Panorama Competitivo y Sustitutos de {pname}\n"
                f"Frente al precio óptimo detectado para **{pname}** (**COP {int(opt_p):,}** `{synth_tag}`), el usuario colombiano evalúa "
                "alternativas formales, plataformas digitales y sustitutos informales de costo monetario aparente cero pero con mayor fricción operativa o riesgo.\n\n"
                "| Alternativa / Competidor | Categoría | Modelo de Precio | Fortaleza | Brecha / Debilidad | Fuente |\n|---|---|---|---|---|---|\n"
                f"{rows}\n\n"
                "### Posicionamiento Diferencial\n"
                f"La ventaja competitiva de **{pname}** frente a la alternativa de no contratar o usar mecanismos informales depende directamente "
                f"de evidenciar **{trust_sigs[0]}** y resolver **{problem_stmt[:120]}** sin superar la barrera psicológica detectada en `{int(opt_p):,}` COP."
            )

        if ch == 6:
            pd_info = bundle.get("persona_diversity") or {}
            return (
                f"### Diseño de Simulación y Gobernanza Metodológica ({pname})\n"
                f"La población sintética para **{pname}** (`{sctx.get('sector', 'servicios')}` en `{sctx.get('geographic_scope', 'Colombia')}`) "
                f"se construyó con `PersonaEngineV2` de 7 capas sobre `{audit.get('agents_analyzed', 0)}` agentes, balanceando estrato (E1–E6), ciudad DIVIPOLA, edad y sexo.\n\n"
                "| Parámetro de Gobernanza | Valor Auditado | Regla / Estándar |\n|---|---|---|\n"
                f"| Encuestas completadas analizadas | `{audit.get('surveys_analyzed', 0)}` `[CALCULADO]` | V-01 Cobertura muestral |\n"
                f"| Eventos multicanal indexados | `{audit.get('events_analyzed', 0)}` `[CALCULADO]` | R-10 Corpus multicanal |\n"
                f"| Agentes únicos en población | `{audit.get('agents_analyzed', 0)}` `[CALCULADO]` | 7 capas por individuo |\n"
                f"| Respaldo de microdatos DANE (GEIH/ECV) | `{pd_info.get('microdata_available', False)}` (techo `{pd_info.get('confidence_ceiling', 'C')}`) | R-09 Declaración explícita |\n"
                f"| Proporción de jerga regional | `{pd_info.get('slang_share', 0.25)}` | V-22 Tope <= 0.45 |\n"
                "| Imperfecciones humanas modeladas | Aquiescencia, deseabilidad social, umbral de fatiga, inconsistencia | Maestro §8.4 |\n\n"
                f"### Controles Anti-Sesgo para {pname}\n"
                f"Cada unidad agente-idea-precio de **{pname}** frente al precio de referencia `COP {int(opt_p):,}` y mecanismo `{pay_mech}` "
                f"se evalúa con semilla determinística auditada, controlando variedad léxica (`V-20`), variabilidad de fricción en `{best_channel.get('channel_name')}`/`{worst_channel.get('channel_name')}` (`V-21`) y ausencia de duplicados (`V-24`)."
            )

        if ch == 7:
            jtbd_list = cls._build_jtbd_for_study(sctx, str(top_cb.get("label") or "Fricción principal"))
            jtbd_rows = "\n".join(f"| {j['dimension']} | {j['job']} | {j['friction']} |" for j in jtbd_list)
            by_stratum = (stats.get("crosstabs") or {}).get("stratum_code", {})
            s_rows = "\n".join(
                f"| {k} | {v['n']} | {v['mean_pain']} | {v['mean_trust']} | {v['mean_nps']} |"
                for k, v in by_stratum.items()
            ) or "| Sin desagregación por segmento | 0 | `0.0%` | `0.0` | `0.0` |"
            by_city = (stats.get("crosstabs") or {}).get("city_name", {})
            c_rows = "\n".join(
                f"| {k} | {v['n']} | {v['mean_pain']} | {v['mean_trust']} | {v['mean_nps']} |"
                for k, v in by_city.items()
            ) or "| Alcance agregado | 0 | `0.0%` | `0.0` | `0.0` |"
            return (
                f"### Matriz Jobs-to-be-Done (JTBD) para {pname}\n"
                "| Dimensión JTBD | Trabajo por Hacer (Job Statement) | Fricción Observada |\n|---|---|---|\n"
                f"{jtbd_rows}\n\n"
                "### Segmentación por Estrato Socioeconómico\n"
                "| Estrato | N | Dolor medio (1-10) | Confianza media (1-10) | Promedio Recomendación (0-10) |\n|---|---|---|---|---|\n"
                f"{s_rows}\n\n"
                "### Segmentación Territorial por Ciudad (DIVIPOLA)\n"
                "| Ciudad | N | Dolor medio (1-10) | Confianza media (1-10) | Promedio Recomendación (0-10) |\n|---|---|---|---|---|\n"
                f"{c_rows}\n\n"
                "### Lectura Segmentada\n"
                f"Las diferencias entre estratos y ciudades determinan tanto la disposición marginal a pagar por **{pname}** "
                f"como la sensibilidad frente a **{top_cb.get('label')}**, permitiendo enfocar el piloto inicial en los segmentos con mejor combinación "
                "de dolor percibido y confianza institucional."
            )

        if ch == 8:
            nps = cx.get("nps") or {}
            pol = cx.get("polarization") or {}
            bim = cx.get("bimodality") or {}
            return (
                f"### Diagnóstico de Experiencia Esperada y Polarización — {pname}\n"
                f"Para **{pname}** (`{sctx.get('sector', 'servicios')}`), la recomendación neta sintética es **NPS = {nps.get('nps', 0.0)}** `{synth_tag}`, "
                f"compuesta por **{nps.get('promoters_pct', 0.0)}%** promotores, **{nps.get('passives_pct', 0.0)}%** pasivos y "
                f"**{nps.get('detractors_pct', 0.0)}%** detractores en `{sctx.get('geographic_scope', 'Colombia')}`.\n\n"
                "| Indicador CX / Polarización | Valor | Interpretación |\n|---|---|---|\n"
                f"| NPS Agregado | `{nps.get('nps', 0.0)}` `{synth_tag}` | Balance entre promotores (9-10) y detractores (0-6) |\n"
                f"| Promotores / Pasivos / Detractores | `{nps.get('promoters_pct', 0.0)}%` / `{nps.get('passives_pct', 0.0)}%` / `{nps.get('detractors_pct', 0.0)}%` | Distribución en escala Likert 0-10 |\n"
                f"| Consenso Tastle-Wierman | `{pol.get('consensus', 0.0)}` `[CALCULADO]` | Cercanía de opiniones entre 0 (dispersión) y 1 (consenso) |\n"
                f"| Polarización | `{pol.get('polarization', 0.0)}` `[CALCULADO]` | Intensidad de posturas encontradas en la muestra |\n"
                f"| Coeficiente de Bimodalidad (BC) | `{bim.get('bc', 0.0)}` (alerta=`{bim.get('bimodal_alert', False)}`) | Detecta si el mercado se divide en dos polos irreconciliables |\n"
                f"| Alerta anti-complacencia (V-25) | `{bool(cx.get('sycophancy_warning', False))}` | Verifica ausencia de sesgo positivo artificial |\n\n"
                f"### Implicación para Adopción Temprana de {pname}\n"
                f"Con `{nps.get('detractors_pct', 0.0)}%` de detractores y consenso `{pol.get('consensus', 0.0)}` para **{pname}**, "
                f"la comunicación previa a pauta debe responder directamente a `{top_cb.get('label')}` respaldada en `{trust_sigs[0]}`."
            )

        if ch == 9:
            rec = finance.get("reconciliation_table") or {}
            gg_pts = gg.get("points") or []
            gg_rows = "\n".join(
                f"| COP {int(pt.get('price', 0)):,} | {float(pt.get('demand_raw', pt.get('demand_monotonic', 0)))*100:.1f}% | "
                f"{float(pt.get('demand_monotonic', 0))*100:.1f}% | COP {int(pt.get('revenue_index', float(pt.get('price', 0))*float(pt.get('demand_monotonic', 0)))):,} |"
                for pt in gg_pts
            ) or f"| COP {int(opt_p):,} | 50.0% | 50.0% | COP {int(opt_p*0.5):,} |"
            return (
                f"### Econometría de Precios (Van Westendorp + Gabor-Granger + Conciliación) — {pname}\n"
                f"- **Rango de Precios Aceptables (RAP Van Westendorp):** entre **COP {int(vw.get('pmc') or 0):,}** (PMC) y **COP {int(vw.get('pme') or 0):,}** (PME), "
                f"con Punto de Precio Óptimo (OPP) en **COP {int(vw.get('opp') or 0):,}** y Punto de Indiferencia (IDP) en **COP {int(vw.get('idp') or 0):,}** `{synth_tag}`.\n"
                f"- **Óptimo Gabor-Granger (Ingreso Esperado):** **COP {int(opt_p):,}** `{synth_tag}` bajo mecanismo `{pricing.get('mechanism_evaluated', bm.get('revenue_mechanism', 'tarifa_fija'))}`.\n\n"
                "| Escalón Evaluado | Demanda Cruda | Demanda Monótona (PAV) | Índice de Ingreso Esperado |\n|---|---|---|---|\n"
                f"{gg_rows}\n\n"
                "### Tabla de Conciliación Unitaria (Regla V-05)\n"
                "| Concepto Unitario | Valor (COP) | Nota |\n|---|---|---|\n"
                f"| Precio oferta principal | COP {int(rec.get('primary_price_cop') or opt_p):,} | Anclado al óptimo evaluado `[CALCULADO]` |\n"
                f"| Ingreso combinado (blended) | COP {int(rec.get('blended_revenue_per_unit_cop') or opt_p):,} | {rec.get('mix_explanation', 'Sin mezcla adicional')} |\n"
                f"| Costo variable combinado | COP {int(rec.get('blended_variable_cost_per_unit_cop') or 0):,} | Costo directo unitario `[CALCULADO]` |\n"
                f"| Margen de contribución unitario | COP {int(rec.get('contribution_margin_cop') or 0):,} | Base para punto de equilibrio y LTV `[CALCULADO]` |"
            )

        if ch == 10:
            stage_rows = "\n".join(
                f"| {s.get('stage_es') or s.get('stage')} | {s.get('count', 0)} | {s.get('share_of_total_pct', 0)}% | "
                f"{round(float(s.get('step_conversion_rate', 0))*100, 1)}% | {round(float(s.get('drop_off_rate', 0))*100, 1)}% |"
                for s in stages
            ) or "| Descubrimiento | 0 | 0% | 0% | 0% |"
            cdj_rows = "\n".join(
                f"| {c.get('channel_name') or c.get('channel_id')} | {c.get('touchpoints', 0)} | {c.get('friction_events', 0)} | {round(float(c.get('friction_rate', 0))*100, 1)}% |"
                for c in cdj_loops
            ) or "| Canal principal | 0 | 0 | 0% |"
            disc = float(funnel.get("hypothetical_bias_discount", 0.50) or 0.50)
            return (
                f"### Embudo Emergente de 5 Etapas y Recorrido Circular (CDJ) — {pname}\n"
                f"El embudo de **{pname}** (`{adopt_pct:.2f}%` de adopción neta bajo `{pay_mech}`) aplica descuento por sesgo hipotético de "
                f"**{disc:.2f}** sobre decisiones individuales frente al precio óptimo `COP {int(opt_p):,}` en `{sctx.get('geographic_scope', 'Colombia')}`.\n\n"
                "| Etapa del Embudo | Prospectos | % del Total | Conversión Paso | Caída (Drop-off) |\n|---|---|---|---|---|\n"
                f"{stage_rows}\n\n"
                "### Desempeño y Fricción por Canal de Contacto (CDJ)\n"
                "| Canal | Puntos de Contacto | Eventos de Fricción | Tasa de Fricción |\n|---|---|---|---|\n"
                f"{cdj_rows}\n\n"
                f"- **Canal con menor fricción relativa:** `{best_channel.get('channel_name')}` ({round(float(best_channel.get('friction_rate', 0))*100, 1)}%).\n"
                f"- **Canal con mayor fricción relativa:** `{worst_channel.get('channel_name')}` ({round(float(worst_channel.get('friction_rate', 0))*100, 1)}%)."
            )

        if ch == 11:
            cb_rows = "\n".join(
                f"| {c.get('code')} | {c.get('label')} | {c.get('mentions')} | {c.get('share_of_corpus_pct', 0.0)}% |"
                for c in cb[:12]
            ) or "| SIN_CODIGOS | Sin menciones codificadas | 0 | 0% |"
            quotes_blocks: List[str] = []
            seen_quotes: set[str] = set()
            seen_tags: set[str] = set()
            for c in cb[:12]:
                for q in (c.get("sample_quotes") or []):
                    q_txt = str(q.get("quote") or "").strip()
                    q_tag = str(q.get("citation_tag") or "[Agente]").strip()
                    norm_q = q_txt.lower()
                    if not q_txt or norm_q in seen_quotes or q_tag in seen_tags:
                        continue
                    seen_quotes.add(norm_q)
                    seen_tags.add(q_tag)
                    quotes_blocks.append(f"> {q_tag} «{q_txt}» *(Código: `{c.get('code')}`)*")
                    if len(quotes_blocks) >= 8:
                        break
                if len(quotes_blocks) >= 8:
                    break
            quotes_md = "\n\n".join(quotes_blocks) or f"> Sin citas verbatim registradas para {pname}."
            qual_cov = qual.get("corpus_coverage_pct", 0.0)
            qual_ref = qual.get("reference_total_records", qual.get("total_texts_indexed", 0))
            qual_def = qual.get("text_definition") or "Unidad textual analizable = registro con texto no vacío."
            return (
                f"### Análisis Cualitativo del Corpus ({qual_cov}% de registros fuente) — {pname}\n"
                f"En **{pname}** (`{sctx.get('sector', 'servicios')}`) se indexaron **{qual.get('total_texts_indexed', 0)}** textos válidos "
                f"de **{qual_ref}** registros fuente (`corpus_coverage_pct = {qual_cov}%`; definición: *{qual_def}*), "
                f"emergiendo **{top_cb.get('label')}** (`{top_cb.get('share_of_corpus_pct', 0)}%`) y **{second_cb.get('label')}** como fricciones dominantes de `{offer_summary[:85]}`.\n\n"
                "| Código | Categoría Emergente | Menciones | % del Corpus |\n|---|---|---|---|\n"
                f"{cb_rows}\n\n"
                "### Citas Verbatim Trazables (Muestra Auditada)\n"
                f"{quotes_md}"
            )

        if ch == 12:
            m_rows = (finance.get("projection_24m") or {}).get("monthly_m1_m24") or []
            flow_rows = "\n".join(
                f"| M{int(r.get('month', 0)):02d} | {int(r.get('leads', 0)):,} | {int(r.get('cases_a', 0)):,} | "
                f"COP {int(r.get('revenue', 0)):,} | COP {int(r.get('marketing_spend', 0)):,} | "
                f"COP {int(r.get('ebitda', 0)):,} | COP {int(r.get('cumulative_cash', 0)):,} |"
                for r in m_rows[:24]
            ) or "| M01 | 0 | 0 | COP 0 | COP 0 | COP 0 | COP 0 |"
            cac_m = finance.get("cac_and_margin") or {}
            op_sum = finance.get("monthly_operating_flow_summary") or {}
            cum_sum = finance.get("cumulative_cash_summary") or {}
            be_sum = finance.get("break_even_summary") or {}
            prov_list = finance.get("assumptions_provenance") or []
            src_labels = {
                "user_input": "Dato del usuario",
                "observed_simulation": "Observado en simulación",
                "model_default": "Supuesto por defecto",
            }
            prov_rows = "\n".join(
                f"| `{p.get('parameter')}` | `{p.get('value')}` | {p.get('unit')} | `{src_labels.get(p.get('source_type'), p.get('source_type'))}` |"
                for p in prov_list
            ) or "| `precio_principal_cop` | `0` | COP | `Supuesto por defecto` |"
            be_units = be_sum.get("monthly_operating_units") or int((ue.get("break_even_cases") or {}).get("probable") or 0)
            be_units_unit = be_sum.get("monthly_operating_units_unit") or (ue.get("break_even_cases") or {}).get("unit") or "unidades/mes"
            be_op_m = be_sum.get("monthly_operating_break_even_month") or ue.get("break_even_month_base") or "No alcanzado (M1-M24)"
            be_cum_m = be_sum.get("cumulative_cash_break_even_month") or "No alcanzado (M1-M24)"
            return (
                f"### Economía Unitaria y Flujo Mensual Base (M1–M24) — {pname}\n"
                f"#### 1. Margen y Recuperación de CAC\n"
                f"- **Margen contribución 1.ª orden:** `COP {int(cac_m.get('first_order_contribution_margin_cop') or 0):,}` | "
                f"**Margen combinado:** `COP {int(cac_m.get('blended_contribution_margin_cop') or (ue.get('contribution_margin_blended') or {}).get('probable') or 0):,}` `[CALCULADO]`\n"
                f"- **LTV probable:** `COP {int((ue.get('ltv') or {}).get('probable') or 0):,}` | **CAC (CPA) probable:** `COP {int((ue.get('cpa') or {}).get('probable') or 0):,}` `[CALCULADO]`\n"
                f"- **LTV/CAC probable:** `{ltv_cac:.2f}x` | **Recuperación de CAC (Payback):** `{payback_m:.1f}` meses (`{cac_m.get('payback_definition') or 'CPA / margen recurrente mensual'}`) `[CALCULADO]`\n"
                f"- **Recurrencia / LTV:** `has_proven_recurrence={bool(finance.get('has_proven_recurrence'))}`; si CAC supera margen inicial, la recuperación depende de la retención multi-mes explicada.\n\n"
                f"#### 2. Flujo Operativo Mensual vs. Caja Acumulada vs. Punto de Equilibrio\n"
                f"- **Flujo Operativo Mensual (EBITDA):** M1 `COP {int(op_sum.get('m1_ebitda_cop') or 0):,}` · "
                f"M12 `COP {int(op_sum.get('m12_ebitda_cop') or 0):,}` · M24 `COP {int(op_sum.get('m24_ebitda_cop') or 0):,}` ({op_sum.get('unit', 'COP/mes')})\n"
                f"- **Caja Acumulada (Trayectoria Base P50):** M1 `COP {int(cum_sum.get('m1_cash_cop') or 0):,}` · "
                f"M12 `COP {int(cum_sum.get('m12_cash_cop') or 0):,}` · M24 `COP {int(cum_sum.get('m24_cash_cop') or 0):,}` "
                f"(valle máximo en Mes {cum_sum.get('min_cash_month', '-')}: `COP {int(cum_sum.get('min_cash_cop') or 0):,}`)\n"
                f"- **Equilibrio Operativo Mensual:** `{be_units}` `{be_units_unit}` (alcanzado en mes: `{be_op_m}`)\n"
                f"- **Equilibrio de Caja Acumulada:** mes `{be_cum_m}` (`{be_sum.get('cumulative_definition') or 'primer mes con saldo acumulado >= 0 sin recaída'}`)\n\n"
                "### Procedencia de Supuestos Financieros\n"
                "| Parámetro | Valor Base | Unidad | Origen |\n|---|---|---|---|\n"
                f"{prov_rows}\n\n"
                "### Flujo Mensual M1–M24 (Trayectoria Base P50 Monte Carlo)\n"
                "| Mes | Leads | Unidades Base | Ingresos | Marketing | EBITDA (Flujo Operativo) | Caja Acumulada |\n|---|---|---|---|---|---|---|\n"
                f"{flow_rows}"
            )

        if ch == 13:
            rev = mc.get("revenue_24m_percentiles") or {}
            cash = mc.get("ending_cash_percentiles") or {}
            prob_neg_mc = float(mc.get("prob_negative_ending_cash", mc.get("prob_negative_cash", 0.0)) or 0.0) * 100.0
            sens = finance.get("sensitivity_analysis") or []
            sens_rows = "\n".join(
                f"| {s.get('shock_name')} | {s.get('impact_factor')}x | COP {int(s.get('estimated_24m_cash', 0)):,} | {s.get('severity')} |"
                for s in sens
            ) or "| Sin choques | 1.0x | COP 0 | media |"
            scen_rows = "\n".join(
                f"| {sc.get('scenario')} (P{sc.get('percentile', '-')}, corrida #{sc.get('run_index', '-')}) | {sc.get('probability_pct', 0)}% | "
                f"COP {int(sc.get('total_revenue_24m', 0)):,} | COP {int(sc.get('ending_cumulative_cash', 0)):,} | {sc.get('break_even_month') or 'N/A'} | {sc.get('cumulative_break_even_month') or 'N/A'} |"
                for sc in (finance.get("scenarios") or [])
            )
            return (
                f"### Simulación Monte Carlo Multivariable y Análisis de Sensibilidad — {pname}\n"
                f"- **Corridas simuladas:** `{mc.get('runs', 5000)}` | **Semilla:** `{mc.get('seed', 42)}` `[CALCULADO]`\n"
                f"- **Variables muestreadas conjuntamente:** `{', '.join(mc.get('sampled_variables') or ['cpl', 'conv_rate', 'avg_ticket_cop', 'opex'])}`\n"
                f"- **Ingresos 24m (P10 / P50 / P90):** `COP {int(rev.get('p10', 0)):,}` / `COP {int(rev.get('p50', 0)):,}` / `COP {int(rev.get('p90', 0)):,}`\n"
                f"- **Caja final 24m (P10 / P50 / P90):** `COP {int(cash.get('p10', 0)):,}` / `COP {int(cash.get('p50', 0)):,}` / `COP {int(cash.get('p90', 0)):,}`\n"
                f"- **Probabilidad de caja final negativa (24m):** `{prob_neg_mc:.1f}%` `[CALCULADO]`\n"
                f"- **Necesidad máxima de capital de trabajo:** `COP {int(mc.get('funding_need_cop', 0)):,}` `[CALCULADO]`\n\n"
                "| Escenario (Percentil · Corrida MC) | Probabilidad | Ingresos 24m | Caja Acumulada 24m | Equil. Operativo (Mes) | Equil. Caja Acum. (Mes) |\n|---|---|---|---|---|---|\n"
                f"{scen_rows}\n\n"
                "### Sensibilidad Determinística (Desde Trayectoria Base P50)\n"
                "| Choque Aplicado | Factor | Caja Acumulada 24m Resultante | Severidad |\n|---|---|---|---|\n"
                f"{sens_rows}"
            )

        if ch == 14:
            real_section = (
                f"- **Estado:** Lote real cargado y trazado (`n={real_batch.get('real_trials')}`, conversiones=`{real_batch.get('real_conversions', 'N/D')}`, "
                f"tasa posterior=`{real_batch.get('posterior_rate')}`, fecha=`{real_batch.get('uploaded_at', 'registrada')}`) `[OBSERVADO]`."
                if real_batch
                else "- **Estado:** `0` encuestas reales cargadas en este corte (sin datos primarios `[OBSERVADO]` en campo aún)."
            )
            gen_mode_c14 = str(prov_meta.get("effective_mode") or bundle.get("generation_mode") or audit.get("generation_mode") or "heuristic")
            models_c14 = ", ".join(str(m) for m in (prov_meta.get("models_used") or audit.get("models_used") or ["none"]))
            mb_c14 = prov_meta.get("mode_breakdown") or audit.get("mode_breakdown") or {}
            mb_c14_txt = " · ".join(f"{m}={info.get('count', 0)} ({info.get('pct', 0.0)}%)" for m, info in mb_c14.items()) or gen_mode_c14
            llm_stat_c14 = str(prov_meta.get("llm_run_status") or audit.get("llm_run_status") or "NO_APLICA")
            checks = cal.get("checks") or []
            within_n = sum(1 for c in checks if c.get("within_tolerance") is True)
            out_n = sum(1 for c in checks if c.get("within_tolerance") is False)
            def _fmt_check_row(c: Dict[str, Any]) -> str:
                if c.get("unmeasured"):
                    sim_str = f"NO MEDIDA ({c.get('n', 0)})"
                    ci_str = "N/D"
                    gap_str = "N/D"
                    state_str = "NO_MEDIDA"
                else:
                    sim_str = str(c.get("simulated_value"))
                    lo_v = c.get("ci_95_low_pct")
                    hi_v = c.get("ci_95_high_pct")
                    ci_str = "N/D" if lo_v is None else f"[{lo_v}%, {hi_v}%] (n={c.get('n')})"
                    gap_v = c.get("gap_pp")
                    gap_str = "N/D" if gap_v is None else f"{gap_v} pp"
                    state_str = "DENTRO" if c.get("within_tolerance") else "FUERA"
                return (
                    f"| {c.get('anchor_id')} | {c.get('metric')} | {c.get('anchor_value')} | "
                    f"{sim_str} | {ci_str} | {gap_str} | {c.get('tolerance_pp', 'N/D')} pp | {state_str} |"
                )

            chk_rows = "\n".join(_fmt_check_row(c) for c in checks[:16]) or (
                "| ANC-000 | Gate cerrado o sin anclas verificadas con captura en disco | N/D | N/D | N/D | `PENDIENTE` | `N/D` | `NO_EJECUTADO` |"
            )
            return (
                f"### Calibración Empírica, Estabilidad de Réplicas y Datos Reales — {pname}\n"
                "#### 1. Separación Encuestas Reales vs. Respuestas Sintéticas\n"
                "**Resultados de Encuestas Reales (`[OBSERVADO]`):**\n"
                f"{real_section}\n\n"
                "**Resultados de Respuestas Sintéticas (`[SIMULADO]`):**\n"
                f"- **Muestra analizada:** `{audit.get('surveys_analyzed', 0)}` respuestas sintéticas y `{audit.get('events_analyzed', 0)}` eventos multicanal "
                f"(modo efectivo `{gen_mode_c14}`, estado corrida LLM `{llm_stat_c14}`, proporción `{mb_c14_txt}`, modelo(s) `{models_c14}`, `{synth_tag}`). No equivalen a encuestas humanas reales.\n\n"
                "#### 2. Calibración de Atributos Sintéticos (No Equivale a Validación Comercial)\n"
                "- **Alcance metodológico:** este gate mide fidelidad de atributos demográficos, laborales y digitales de los agentes sintéticos frente a estadísticas oficiales; **no valida demanda comercial ni disposición real de pago** (para ello se requiere `CommercialDemandValidator` con pilotos o encuestas reales en campo).\n"
                f"- **Estado del Gate:** **{cal.get('gate', 'NO_EJECUTADO')}**\n"
                f"- **Cobertura de anclas:** `{cal.get('verified_anchors_count', 0)}` verificadas de `{cal.get('anchors_count', 40)}` en banco "
                f"| **Pertinencia sector/geografía:** `{cal.get('sector_geo_anchors', 0)}` anclas pertinentes "
                f"| **No medidas:** `{cal.get('unmeasured_count', 0)}`.\n"
                f"- **Desempeño frente a tolerancias:** `{within_n}` dentro de tolerancia · `{out_n}` fuera de tolerancia "
                f"| **Brecha media absoluta:** `{cal.get('mean_absolute_gap_pp', 'N/D')} pp`.\n\n"
                "| ID Ancla | Indicador | Valor Real `[OBSERVADO]` | Medición Cohorte `[SIMULADO]` | IC 95% (n) | Brecha (pp) | Tolerancia (pp) | Estado |\n|---|---|---|---|---|---|---|---|\n"
                f"{chk_rows}"
            )

        if ch == 15:
            regs = cls._sector_regulatory_notes(sctx)
            reg_rows = "\n".join(
                f"| **{r['norm']}** | {r['scope']} | {r['detail']} | `{r['label']}` |"
                for r in regs
            )
            return (
                f"### Marco Legal y Regulatorio Aplicable a {pname} ({sctx.get('sector', 'servicios')})\n"
                f"Para **{pname}** en `{sctx.get('geographic_scope', 'Colombia')}` (`{pay_mech}`), las normas abajo resumidas requieren validación jurídica "
                f"antes de operar frente a `{risks_dom[0]}` (regla V-44).\n\n"
                "| Norma | Ámbito | Implicación Operativa | Etiqueta |\n|---|---|---|---|\n"
                f"{reg_rows}"
            )

        if ch == 16:
            return (
                f"### Matriz DOFA Cruzada Trazable — {pname}\n"
                f"Cruce operativo específico de **{pname}** en `{sctx.get('sector', 'servicios')}` (`{sctx.get('geographic_scope', 'Colombia')}`), "
                f"vinculando `NPS {nps_val:.1f}`, óptimo `COP {int(opt_p):,}` y objeción `{top_cb.get('label')}`.\n\n"
                "| Cuadrante | Estrategia Específica | Evidencia / Origen Trazable |\n|---|---|---|\n"
                f"| **FO (Ofensiva)** | Capitalizar `{trust_sigs[0]}` en `{best_channel.get('channel_name')}` impulsando el óptimo **COP {int(opt_p):,}** para el JTBD de {pname}. | Cap. 07 (JTBD), Cap. 09 (Óptimo GG), Cap. 10 ({best_channel.get('channel_name')}) |\n"
                f"| **FA (Defensiva)** | Neutralizar la objeción **{top_cb.get('label')}** (`{top_cb.get('share_of_corpus_pct', 0)}%`) mediante protocolo explícito de `{trust_sigs[-1]}` y cumplimiento sectorial. | Cap. 11 (Código `{top_cb.get('code')}`), Cap. 15 (Regulación) |\n"
                f"| **DO (Reorientación)** | Rediseñar la fricción de entrada en `{worst_channel.get('channel_name')}` ({round(float(worst_channel.get('friction_rate', 0))*100, 1)}% fricción) atendiendo `{second_cb.get('label')}`. | Cap. 10 (CDJ `{worst_channel.get('channel_id', 'canal')}`), Cap. 11 |\n"
                f"| **DA (Supervivencia)** | Ejecutar piloto acotado de bajo costo fijo manteniendo Payback <= 12m (actual `{payback_m:.1f}m`) y protegiendo la caja P10 (`COP {int(cash_p10):,}`). | Cap. 12 (Payback), Cap. 13 (Monte Carlo P10/P50) |\n\n"
                f"### Hoja de Ruta 90 Días para {pname} (Hitos SMART)\n"
                f"1. **Días 1–30:** Implementar mensajes y landing específicos de **{pname}** destacando `{trust_sigs[0]}` y prueba en `{best_channel.get('channel_name')}`.\n"
                f"2. **Días 31–60:** Medir elasticidad real alrededor de **COP {int(opt_p):,}** y resolver el cuello de **{top_cb.get('label')}**.\n"
                f"3. **Días 61–90:** Subir lote real `N >= 30` de `{sctx.get('sector', 'servicios')}` (`{pay_mech}`) para recalibrar descuento hipotético y validar `LTV/CAC {ltv_cac:.2f}x`."
            )

        # Capítulo 17: Plan de Validación Real (Anexo K) con umbrales ex-ante, autocrítica y firma
        target_conv_exp = round(max(3.0, adopt_pct * 0.8), 1)
        gen_mode_cap17 = str(bundle.get("generation_mode") or "heuristic")
        origin_desc = (
            "modelos lingüísticos y conductuales con registro de `prompt_hash`"
            if gen_mode_cap17 == "llm_agent"
            else "reglas paramétricas [SUPUESTO] sin invocación de LLM (simulación de referencia/sin modelo de dominio específico)"
        )
        return (
            f"### Plan de Validación Real en Campo (Anexo K) — {pname}\n"
            "Antes de comprometer capital estructural, deben ejecutarse cuatro experimentos con **umbrales ex-ante fijados antes de observar resultados**:\n\n"
            "| Experimento | Diseño Mínimo (N) | Canal Principal | Umbral de Aprobación (Go) | Umbral de Rechazo / Pivote |\n|---|---|---|---|---|\n"
            f"| **E1. Prueba de Humo / Landing** | 150 visitantes segmentados | `{best_channel.get('channel_name')}` | >= `{target_conv_exp}%` clics en intención de reserva a **COP {int(opt_p):,}** | < `{round(target_conv_exp*0.5, 1)}%` de intención |\n"
            f"| **E2. Entrevistas de Objeción** | 15 usuarios perfil objetivo | Campo / WhatsApp 1-a-1 | >= 70% valida que `{trust_sigs[0]}` mitiga `{top_cb.get('label')}` | > 50% persiste en rechazo pese a garantías |\n"
            f"| **E3. Piloto Pagado Controlado** | 30 transacciones reales | Flujo real bajo `{pay_mech}` | CAC observado <= `COP {int((ue.get('cpa') or {}).get('max') or opt_p):,}` y cero incidentes | CAC > 1.3x máximo o Payback > 14 meses |\n"
            "| **E4. Recalibración Bayesiana** | 1 lote `real_data_batch` | `/api/real-data/upload` | Brecha sintético vs. real <= 10 pp | Brecha > 20 pp sin convergencia tras ajuste |\n\n"
            "### Autocrítica Metodológica y Límites del Estudio\n"
            f"- **Naturaleza sintética:** Las reacciones provienen de {origin_desc} (`{gen_mode_cap17}`), no de humanos reales.\n"
            f"- **Estado de calibración:** Gate `{cal.get('gate', 'NO_EJECUTADO')}` con `{cal.get('verified_anchors_count', 0)}` anclas verificadas y `{sec.get('verified_sources_count', 0)}` fuentes secundarias con captura.\n"
            "- **Riesgos abiertos:** Cualquier cambio en tarifas competitivas, regulación sectorial o estacionalidad real requiere re-ejecución.\n\n"
            f"**Firma del Analista Responsable:** {sig or 'PENDIENTE DE FIRMA'} (`{datetime.now(timezone.utc).strftime('%Y-%m-%d')}`)\n"
        )

    @classmethod
    def _render_chapter_analytical_extension(cls, **kw: Any) -> str:
        """Genera extensión analítica contextualizada por capítulo (~190-240 palabras) para nivel N1 sin relleno genérico."""
        ch = kw["ch_num"]
        pname = kw["project_name"]
        sctx = kw["sctx"]
        bm = kw["bm"]
        audit = kw["audit"]
        sec = kw["sec"]
        tam = kw["tam"]
        comp = kw["comp"]
        stats = kw["stats"]
        cx = kw["cx"]
        vw = kw["vw"]
        gg = kw["gg"]
        opt_p = kw["opt_p"]
        nps_val = kw["nps_val"]
        funnel = kw["funnel"]
        finance = kw["finance"]
        ue = kw["ue"]
        mc = kw["mc"]
        qual = kw["qual"]
        cal = kw["cal"]
        verdict_info = kw["verdict_info"]
        bundle = kw["bundle"]
        synth_tag = kw.get("synth_tag", "[SINTÉTICO·DIRECCIONAL]")

        sector = str(sctx.get("sector") or "servicios")
        geo = str(sctx.get("geographic_scope") or "Colombia")
        prov_meta = kw.get("provenance_metadata") or {}
        offer_summary = _clean_excerpt(str(sctx.get("offer_summary") or sctx.get("topic_short") or pname), 150) or pname
        raw_prob_ext = str(sctx.get("problem_statement") or "").strip()
        problem_stmt = (
            _clean_excerpt(raw_prob_ext, 150)
            if raw_prob_ext
            else f"la fricción operativa principal declarada para {pname}"
        )
        pay_mech = str(sctx.get("payment_mechanism") or bm.get("revenue_mechanism") or "esquema comercial estándar")
        trust_sigs = sctx.get("trust_signals") or ["soporte oportuno", "claridad de condiciones"]
        risks_dom = sctx.get("domain_risks") or ["fricción de adopción inicial", "sensibilidad al precio"]
        cb = qual.get("codebook") or []
        top_cb = cb[0] if cb else {"code": "OBJ_GENERAL", "label": "Sensibilidad costo-valor", "mentions": 0, "share_of_corpus_pct": 0.0}
        second_cb = cb[1] if len(cb) > 1 else top_cb
        stages = funnel.get("funnel_stages") or []
        cdj_loops = funnel.get("cdj_channel_loops") or []
        best_channel = min(cdj_loops, key=lambda c: float(c.get("friction_rate", 1.0))) if cdj_loops else {"channel_name": "WhatsApp 1-a-1", "friction_rate": 0.25}
        worst_channel = max(cdj_loops, key=lambda c: float(c.get("friction_rate", 0.0))) if cdj_loops else {"channel_name": "Foros", "friction_rate": 0.55}
        adopt_pct = float(funnel.get("overall_awareness_to_adoption") or 0.08) * 100.0
        cash_p50 = float((mc.get("ending_cash_percentiles") or {}).get("p50", 0.0) or 0.0)
        cash_p10 = float((mc.get("ending_cash_percentiles") or {}).get("p10", 0.0) or 0.0)
        cash_p90 = float((mc.get("ending_cash_percentiles") or {}).get("p90", 0.0) or 0.0)
        ltv_cac = float((ue.get("ltv_cac_ratio") or {}).get("probable", 0.0) or 0.0)
        payback_m = float((ue.get("payback_months") or {}).get("probable", 0.0) or 0.0)
        prob_neg = float(mc.get("prob_negative_ending_cash", mc.get("prob_negative_cash", 0.0)) or 0.0) * 100.0
        m_rows = (finance.get("projection_24m") or {}).get("monthly_m1_m24") or finance.get("monthly_projection_24m") or []
        m24 = m_rows[-1] if m_rows else {"cumulative_cash": 0, "ebitda": 0, "revenue": 0, "cases_a": 0, "cases_b": 0}
        competitors = comp if isinstance(comp, list) else (comp.get("competitors") or [] if isinstance(comp, dict) else [])
        comp_names = ", ".join(str(c.get("name", "Competidor") if isinstance(c, dict) else c) for c in competitors[:3]) or "actores incumbentes del sector"
        top_seg = (cx.get("segments") or [None])[0]
        if not isinstance(top_seg, dict) or not top_seg:
            seg_ct = (stats.get("crosstabs") or {}).get("attitude_segment") or (stats.get("crosstabs") or {}).get("stratum_code") or {}
            total_seg_n = sum(int((v or {}).get("n", 0) or 0) for v in seg_ct.values())
            if seg_ct and total_seg_n > 0:
                best_k, best_v = max(seg_ct.items(), key=lambda kv: int((kv[1] or {}).get("n", 0) or 0))
                best_n = int((best_v or {}).get("n", 0) or 0)
                top_seg = {
                    "segment": str(best_k),
                    "n": best_n,
                    "share_pct": round(100.0 * best_n / total_seg_n, 1),
                }
            else:
                top_seg = {}
        wilson = dict(stats.get("wilson_high_nps_rate") or {})
        w_low = float(wilson.get("ci_95_low", wilson.get("ci_low", 0.0)) or 0.0)
        w_high = float(wilson.get("ci_95_high", wilson.get("ci_high", 0.0)) or 0.0)
        w_n = int(wilson.get("n") if wilson.get("n") is not None else (stats.get("n_completed") or audit.get("surveys_analyzed") or 0))

        analyses: Dict[int, str] = {
            0: (
                f"#### Lectura de Trazabilidad e Integridad Epistémica para {pname}\n"
                f"En la evaluación de **{pname}** dentro del sector `{sector}` ({geo}), la oferta `{offer_summary[:140]}` busca resolver el dolor "
                f"declarado (*{problem_stmt[:140]}*) bajo el esquema `{pay_mech}`. Cada cifra reportada conserva su etiqueta de procedencia hasta los "
                f"tableros de decisión de **{pname}**: toda hipótesis conductual marcada como `{synth_tag}` (hoy con `{audit.get('surveys_analyzed', 0)}` "
                f"encuestas y `{audit.get('events_analyzed', 0)}` eventos al óptimo `COP {int(opt_p):,}`) permanece condicionada al gate `{cal.get('gate', 'NO_EJECUTADO')}` "
                f"y al contraste real en campo del Anexo K antes de comprometer acuerdos bajo `{pay_mech}`. "
                f"Específicamente en `{geo}`, el registro de `{pname}` distingue entre datos aportados del cliente (`{pay_mech}`, señales `{', '.join(str(t) for t in trust_sigs[:2])}`), "
                f"parámetros calculados (`LTV/CAC {ltv_cac:.2f}x`, payback `{payback_m:.1f}` meses, caja `P50 COP {int(cash_p50):,}`) y alertas operativas sobre "
                f"`{', '.join(str(r) for r in risks_dom[:2])}` frente a `{comp_names}`. "
                f"Esta trazabilidad impide que decisiones de inversión sobre `{pname}` confundan simulaciones de `{best_channel.get('channel_name')}` con evidencia primaria de compra en `{geo}`."
            ),
            1: (
                f"#### Implicaciones Estratégicas del Veredicto Multi-Criterio para {pname}\n"
                f"El dictamen **{verdict_info['verdict']}** para **{pname}** (`{sector}`, `{geo}`) sintetiza la tracción del embudo (`{adopt_pct:.2f}%`), "
                f"eficiencia `LTV/CAC {ltv_cac:.2f}x`, recuperación en `{payback_m:.1f}` meses, resiliencia Monte Carlo (`P10 COP {int(cash_p10):,}`, déficit `{prob_neg:.1f}%`) "
                f"y `NPS neto {nps_val}` frente a un óptimo de `COP {int(opt_p):,}`. Para **{pname}**, priorizar `{trust_sigs[0]}` frente a los riesgos "
                f"`{', '.join(str(r) for r in risks_dom[:2])}` y contener la objeción `{top_cb.get('label')}` bajo `{pay_mech}` determina si conviene escalar "
                f"adquisición o ejecutar primero los pilotos acotados en `{geo}`. "
                f"Mientras el canal `{best_channel.get('channel_name')}` registra fricción de `{float(best_channel.get('friction_rate', 0.25))*100:.1f}%` "
                f"para `{offer_summary[:95]}`, el cuello observado en `{worst_channel.get('channel_name')}` (`{float(worst_channel.get('friction_rate', 0.55))*100:.1f}%`) "
                f"demuestra que **{pname}** debe validar conversión real a `COP {int(opt_p):,}` antes de competir frontalmente contra `{comp_names}`. "
                f"En consecuencia, cualquier ampliación de capital de **{pname}** hacia `{sector}` requiere corroborar retención y cobro efectivo bajo `{pay_mech}`."
            ),
            2: (
                f"#### Discusión de Hipótesis Falsables y Cobertura de Evidencia Secundaria para {pname}\n"
                f"Las hipótesis `H1`–`H4` articulan la tesis comercial de **{pname}** (`{sector}`, `{geo}`) contrastando `{sec.get('verified_sources_count', 0)}` "
                f"fuentes capturadas contra el panel sintético (`NPS {nps_val}`, adopción `{adopt_pct:.2f}%`). Si la hipótesis de precio (`COP {int(opt_p):,}`) "
                f"o la fricción en `{top_cb.get('label')}` muestran debilidad para `{offer_summary[:100]}`, el equipo debe ajustar `{pay_mech}` y validar "
                f"`{trust_sigs[0]}` en los experimentos reales E1–E4 antes de ampliar presupuesto en `{best_channel.get('channel_name')}`. "
                f"En concreto, la hipótesis operativa de **{pname}** frente al dolor *{problem_stmt[:100]}* exige observar qué proporción de usuarios en `{geo}` "
                f"acepta `{pay_mech}` sin desertar por `{second_cb.get('label')}` o `{risks_dom[0]}`, contrastando el margen unitario actual contra `COP {int(opt_p):,}` "
                f"y la oferta alternativa de `{comp_names}`. "
                f"Solo cuando esas pruebas refuten o confirmen la sensibilidad alrededor de `COP {int(vw.get('pmc', 0)):,}`–`COP {int(vw.get('pme', 0)):,}` podrá **{pname}** ajustar sus metas."
            ),
            3: (
                f"#### Criterios de Inclusión, Exclusión y Auditabilidad de Fuentes para {pname} ({sector})\n"
                f"La matriz de fuentes de **{pname}** en `{geo}` separa las `{sec.get('verified_sources_count', 0)}` capturas verificadas con hash `sha256` "
                f"de las referencias de `{sector}` marcadas como `[SUPUESTO]` (grado `{kw['conf'].get('grade', 'C')}`). Contrastar tarifas reales y regulación "
                f"frente a `{comp_names}` alrededor de `COP {int(opt_p):,}` fortalece directamente el caso de negocio de **{pname}** sin extrapolar cifras sin respaldo. "
                f"Para documentar la operación de `{offer_summary[:90]}` bajo `{pay_mech}`, conviene priorizar fuentes primarias de `{geo}` sobre hábitos asociados a "
                f"`{problem_stmt[:90]}` y costos verificables frente a `{top_cb.get('label')}` y `{risks_dom[0]}`. "
                f"Cualquier nueva fuente externa incorporada al expediente de **{pname}** deberá conservar URL exacta, fecha de consulta e integridad criptográfica antes de recalcular indicadores."
            ),
            4: (
                f"#### Interpretación Operativa de la Captura Realista (TAM / SAM / SOM) de {pname}\n"
                f"Dimensionar **{pname}** (`{sector}`, `{geo}`) exige aterrizar el `SOM` desde la capacidad real de adquisición bajo `{pay_mech}` y "
                f"conversión `{adopt_pct:.2f}%`, atendiendo objeciones sobre `{top_cb.get('label')}`. La captura estimada a 24 meses (`{int(m24.get('cases_a', 0))}` "
                f"unidades base a `COP {int(opt_p):,}`) acota el presupuesto comercial realizable frente a `{comp_names}`. "
                f"Con un ingreso mensual base de `COP {int(m24.get('revenue', 0)):,}` en el mes 24 para `{offer_summary[:90]}` y caja acumulada `P50 COP {int(cash_p50):,}`, "
                f"el techo alcanzable de **{pname}** en `{geo}` depende de mantener el ritmo de `{best_channel.get('channel_name')}` y contener la fuga de "
                f"`{worst_channel.get('channel_name')}` frente a `{second_cb.get('label')}`. "
                f"Asimismo, contrastar este volumen `SOM` de **{pname}** contra la capacidad operativa de entrega evitará cuellos de atención al cliente desde el primer trimestre."
            ),
            5: (
                f"#### Dinámica Competitiva y Diferenciación de {pname} frente a {comp_names}\n"
                f"Frente a `{comp_names}` en `{sector}` ({geo}), la propuesta de **{pname}** (`{offer_summary[:110]}`) debe resolver `{problem_stmt[:110]}` "
                f"activando `{', '.join(str(t) for t in trust_sigs[:3])}` y operando por `{best_channel.get('channel_name')}` "
                f"(fricción `{float(best_channel.get('friction_rate', 0.25))*100:.1f}%`) alrededor de `COP {int(opt_p):,}`. "
                f"A diferencia de `{comp_names}`, la posición competitiva de **{pname}** bajo `{pay_mech}` debe responder desde el primer contacto a "
                f"`{top_cb.get('label')}` (`{top_cb.get('share_of_corpus_pct', 0)}%`) y `{risks_dom[0]}`, protegiendo un payback de `{payback_m:.1f}` meses "
                f"y `NPS {nps_val}` sin caer en descuentos debajo de `COP {int(vw.get('pmc') or 0):,}`. "
                f"Esa claridad comparativa permite a **{pname}** justificar su propuesta de valor en `{geo}` sin mimetizarse con soluciones genéricas de `{sector}`."
            ),
            6: (
                f"#### Lectura Estadística de Heterogeneidad y Control de Riesgos para {pname}\n"
                f"El intervalo de Wilson 95% de **{pname}** (`[{w_low*100:.1f}%, {w_high*100:.1f}%]`, `n={w_n}`) "
                f"y los contrastes por `{top_seg.get('segment', 'segmentos prioritarios')}` en `{geo}` (`{sector}`, `{synth_tag}`) muestran que **{pname}** "
                f"debe focalizar mensajes en torno a `{trust_sigs[0]}` y `{top_cb.get('label')}` durante las entrevistas reales del Experimento E2. "
                f"Con `{audit.get('surveys_analyzed', 0)}` encuestas válidas y `{audit.get('events_analyzed', 0)}` interacciones sobre `{offer_summary[:85]}`, "
                f"la dispersión entre segmentos ante `COP {int(opt_p):,}` y `{pay_mech}` confirma si `{top_seg.get('segment', 'segmento líder')}` lidera la tracción de `{pname}`. "
                f"Vigilar la amplitud del intervalo en **{pname}** evita interpretar diferencias muestrales pequeñas dentro de `{sector}` como certezas comerciales."
            ),
            7: (
                f"#### Arquitectura Psicográfica y Priorización de Segmentos para {pname}\n"
                f"Frente a `{problem_stmt[:110]}` en `{sector}` ({geo}), el segmento `{top_seg.get('segment', 'principal')}` (`{top_seg.get('share_pct', 0)}%` "
                f"del panel de **{pname}**) responde mejor cuando `{offer_summary[:95]}` destaca `{trust_sigs[0]}` bajo `{pay_mech}` al precio `COP {int(opt_p):,}`. "
                f"En contraste, los subgrupos más sensibles a `{top_cb.get('label')}` y `{second_cb.get('label')}` en `{geo}` exigen validación presencial o pruebas "
                f"guiadas por `{best_channel.get('channel_name')}` antes de asumir adopción orgánica en `{pname}`. "
                f"Secuenciar los pilotos comerciales de **{pname}** empezando por `{top_seg.get('segment', 'segmento líder')}` optimiza el costo de adquisición y reduce fricción inicial."
            ),
            8: (
                f"#### Profundización en Experiencia Esperada, Fricciones y Retención de {pname}\n"
                f"El `NPS neto {nps_val}` de **{pname}** (`{sector}`, `{geo}`) refleja tensiones en `{offer_summary[:100]}` y `{pay_mech}` asociadas a "
                f"`{', '.join(str(r) for r in risks_dom[:2])}`. Mitigar `{top_cb.get('label')}` vía `{best_channel.get('channel_name')}` protege `LTV/CAC ({ltv_cac:.2f}x)`. "
                f"Además, reducir los puntos de abandono en `{worst_channel.get('channel_name')}` (`{float(worst_channel.get('friction_rate', 0.55))*100:.1f}%`) "
                f"y evidenciar `{trust_sigs[0]}` tras el cobro a `COP {int(opt_p):,}` mejora la recompra y acorta el payback de `{payback_m:.1f}` meses en **{pname}**. "
                f"Medir cada hito de experiencia temprana en **{pname}** asegurará que las promesas de onboarding coincidan con el servicio real en `{geo}`."
            ),
            9: (
                f"#### Estrategia de Monetización y Defensabilidad del Precio de {pname}\n"
                f"El óptimo sintético de **{pname}** en `COP {int(opt_p):,}` (rango `COP {int(vw.get('pmc', 0)):,}`–`COP {int(vw.get('pme', 0)):,}` en `{sector}`) "
                f"exige respaldar el valor percibido mediante `{trust_sigs[0]}` y `{pay_mech}` para neutralizar la objeción `{top_cb.get('label')}` en `{geo}`. "
                f"Frente a la estructura de costos y alternativas de `{comp_names}`, sostener `COP {int(opt_p):,}` con oferta clara de `{offer_summary[:90]}` "
                f"protege el margen unitario (`LTV/CAC {ltv_cac:.2f}x`) sin sacrificar la tasa de adopción `{adopt_pct:.2f}%` de **{pname}**. "
                f"Los experimentos de cobro real sobre `{pname}` determinarán si conviene mantener tarifa única o escalonar planes dentro de `{sector}`."
            ),
            10: (
                f"#### Ingeniería de Conversión en el Embudo AIDA de {pname} ({best_channel.get('channel_name')} vs. {worst_channel.get('channel_name')})\n"
                f"Con adopción neta `{adopt_pct:.2f}%` en **{pname}** (`{sector}`), priorizar `{best_channel.get('channel_name')}` (`{float(best_channel.get('friction_rate', 0.25))*100:.1f}%` fricción) "
                f"sobre `{worst_channel.get('channel_name')}` (`{float(worst_channel.get('friction_rate', 0.55))*100:.1f}%`) reduce dudas sobre `{top_cb.get('label')}` antes de cobrar bajo `{pay_mech}`. "
                f"Cada mejora en la transición hacia prueba paga a `COP {int(opt_p):,}` para `{offer_summary[:90]}` en `{geo}` impacta directamente el flujo acumulado "
                f"(`P50 COP {int(cash_p50):,}`) y atenúa el riesgo de `{second_cb.get('label')}` en **{pname}**. "
                f"Instrumentar eventos reales en cada etapa del embudo de **{pname}** permitirá auditar exactamente dónde desertan los prospectos de `{geo}`."
            ),
            11: (
                f"#### Sostenibilidad del Flujo de Caja a 24 Meses de {pname}\n"
                f"En el mes 24 base de **{pname}** (`{sector}`), el ingreso alcanza `COP {int(m24.get('revenue', 0)):,}` (EBITDA `COP {int(m24.get('ebitda', 0)):,}`, "
                f"caja acumulada `COP {int(m24.get('cumulative_cash', 0)):,}`) a `COP {int(opt_p):,}` bajo `{pay_mech}`, exigiendo control estricto de pauta en `{geo}`. "
                f"Cuidar los desembolsos fijos mientras `{best_channel.get('channel_name')}` consolida tracción a `{adopt_pct:.2f}%` previene tensiones de liquidez si "
                f"`{top_cb.get('label')}` o `{risks_dom[0]}` desaceleran la captación temprana de **{pname}**. "
                f"Revisar mensualmente la caja real de **{pname}** frente al escenario `P10` (`COP {int(cash_p10):,}`) activará frenos oportunos sobre gastos no esenciales."
            ),
            12: (
                f"#### Lectura Gerencial LTV/CAC y Payback de {pname}\n"
                f"Con `LTV/CAC {ltv_cac:.2f}x` y payback de `{payback_m:.1f}` meses en `{geo}`, la economía unitaria de **{pname}** (`{sector}`, `{pay_mech}`) "
                f"depende de sostener la conversión de `{best_channel.get('channel_name')}` y entregar `{offer_summary[:95]}` evitando churn por `{top_cb.get('label')}`. "
                f"Elevar la retención alrededor de `COP {int(opt_p):,}` respaldado en `{trust_sigs[0]}` frente a `{comp_names}` permite mejorar el margen neto de "
                f"**{pname}** sin depender de recortes agresivos en precio ni sobreinversión en `{worst_channel.get('channel_name')}`. "
                f"Cuando el costo de adquisición real de **{pname}** en `{geo}` baje del umbral proyectado, el retorno por cohorte consolidará sostenibilidad operativa."
            ),
            13: (
                f"#### Gestión Probabilística Monte Carlo ({mc.get('runs', 5000)} escenarios) para {pname}\n"
                f"Las `{mc.get('runs', 5000)}` trayectorias de **{pname}** (`{sector}`, `{geo}`) proyectan `P10 COP {int(cash_p10):,}`, `P50 COP {int(cash_p50):,}` "
                f"y `P90 COP {int(cash_p90):,}` con probabilidad de caja negativa `{prob_neg:.1f}%` alrededor de `COP {int(opt_p):,}` bajo `{pay_mech}`. "
                f"Este abanico cuantifica cómo la volatilidad simultánea de adquisición en `{best_channel.get('channel_name')}`, sensibilidad a `{top_cb.get('label')}` "
                f"y riesgo operativo `{risks_dom[0]}` condiciona el colchón de caja necesario para operar **{pname}** con prudencia. "
                f"Reservar capital acorde con la cola adversa de **{pname}** evita quedar expuesto a variaciones bruscas de demanda en `{geo}`."
            ),
            14: (
                f"#### Síntesis Discursiva de Objeciones de {pname} y Contramedidas\n"
                f"Las objeciones `{top_cb.get('label')}` (`{top_cb.get('share_of_corpus_pct', 0)}%`) y `{second_cb.get('label')}` (`{second_cb.get('share_of_corpus_pct', 0)}%`) "
                f"en **{pname}** (`{sector}`) exigen mostrar `{trust_sigs[0]}` y soporte por `{best_channel.get('channel_name')}` para resolver `{problem_stmt[:95]}` bajo `{pay_mech}`. "
                f"Convertir cada reparo del corpus (`{audit.get('events_analyzed', 0)}` eventos) en ajustes explícitos de onboarding a `COP {int(opt_p):,}` en `{geo}` "
                f"reduce la fricción percibida frente a `{comp_names}` y acelera el cierre comercial de **{pname}**. "
                f"Validar estas respuestas en guiones de venta reales de **{pname}** permitirá comprobar cuáles disuelven efectivamente el escepticismo en `{sector}`."
            ),
            15: (
                f"#### Implementación Práctica del Cumplimiento Legal de {pname} ({sector})\n"
                f"En `{geo}`, el marco legal de **{pname}** bajo `{pay_mech}` debe cubrir habeas data y riesgos propios (`{', '.join(str(r) for r in risks_dom[:2])}`) "
                f"para sostener legalmente la oferta `{offer_summary[:95]}` ante usuarios y aliados de `{sector}`. "
                f"Documentar autorización de datos, condiciones claras para el precio `COP {int(opt_p):,}` y protocolos ante `{top_cb.get('label')}` resguarda la operación "
                f"de **{pname}** desde el piloto inicial frente a incumplimientos normativos o reclamos de consumo. "
                f"Toda transferencia hacia terceros proveedores utilizados por **{pname}** deberá quedar formalizada con cláusulas explícitas de confidencialidad y propósito limitado."
            ),
            16: (
                f"#### De la Matriz DOFA a Decisiones de Posicionamiento para {pname}\n"
                f"Frente a `{comp_names}` en `{sector}`, **{pname}** debe alinear `{trust_sigs[0]}` con la adopción `{adopt_pct:.2f}%` en `{best_channel.get('channel_name')}`, "
                f"evitando escalar en `{worst_channel.get('channel_name')}` hasta mitigar `{top_cb.get('label')}` y validar `COP {int(opt_p):,}`. "
                f"Proteger el flujo `P10 COP {int(cash_p10):,}` mientras se resuelve `{problem_stmt[:90]}` bajo `{pay_mech}` en `{geo}` convierte la matriz DOFA "
                f"en prioridades operativas auditables semana a semana para **{pname}**. "
                f"Cada quincena el liderazgo de **{pname}** deberá revisar si las amenazas identificadas frente a `{comp_names}` cambiaron de probabilidad o impacto."
            ),
            17: (
                f"#### Disciplina de Validación en Campo y Recalibración de {pname}\n"
                f"Los experimentos E1–E4 de **{pname}** (`{sector}`, `{geo}`) validarán en usuarios reales la tasa `{adopt_pct:.2f}%` y tarifa `COP {int(opt_p):,}` "
                f"bajo `{pay_mech}`, permitiendo recalibrar vía `/api/real-data/upload` el modelo `{bundle.get('generation_mode', 'rules_domain')}`. "
                f"Contrastar en campo las objeciones `{top_cb.get('label')}` y `{second_cb.get('label')}` junto al respaldo `{trust_sigs[0]}` frente a `{comp_names}` "
                f"cerrará la brecha entre comportamiento sintético (`NPS {nps_val}`) y disposición real a pagar en **{pname}**. "
                f"Con esa evidencia acumulada, **{pname}** podrá comparar su pronóstico inicial frente a cohortes reales antes de autorizar expansión regional."
            ),
        }
        return analyses.get(ch, "")

