"""ReportBuilderV3: Motor Editorial de 18 Capítulos (V3 §4.1) con Veredicto Multi-Criterio y Trazabilidad Completa."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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
                f"Cobertura BD {audit.get('db_coverage_pct', 100.0)}%, {audit.get('surveys_analyzed', 0)} encuestas y {audit.get('events_analyzed', 0)} eventos."
            ),
            "confidence_grade": final_conf,
            "multicriteria_verdict": verdict_info,
            "calibration_gate": cal,
            "validation_report": validation,
            "analyst_signature": analyst_signature,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "analytics_sha256": bundle.get("sha256_hash", ""),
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

        offer_summary = str(sctx.get("offer_summary") or sctx.get("topic_short") or pname)
        problem_stmt = str(sctx.get("problem_statement") or f"Necesidad no resuelta atendida por {pname}")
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
            gen_mode = str(bundle.get("generation_mode") or audit.get("generation_mode") or "heuristic")
            git_commit = os.environ.get("GIT_COMMIT", "").strip()
            if not git_commit or git_commit == "unknown":
                try:
                    git_commit = subprocess.check_output(
                        ["git", "rev-parse", "--short", "HEAD"],
                        cwd=os.path.dirname(__file__),
                        stderr=subprocess.DEVNULL,
                        text=True,
                        timeout=2,
                    ).strip()
                except Exception:
                    git_commit = "unknown"
            heuristic_warn = (
                "> ⚠️ **MARCA DE AGUA: SIMULACIÓN HEURÍSTICA — NO USAR PARA DECISIONES**\n\n"
                if gen_mode != "llm_agent"
                else ""
            )
            return (
                heuristic_warn
                + f"> {SYNTHETIC_DISCLOSURE_NOTICE}\n\n"
                f"El presente estudio evalúa la propuesta **{pname}** (`{sctx.get('sector', 'servicios')}`) sobre el mercado objetivo "
                f"en `{sctx.get('geographic_scope', 'Colombia')}`. Toda cifra generada por los agentes sintéticos se marca explícitamente "
                f"como `{synth_tag}`, toda fórmula económica determinística como `[CALCULADO]`, toda estimación sin captura de origen como "
                "`[SUPUESTO]` y cualquier dato aportado por el cliente en el brief como `[CLIENTE]`.\n\n"
                "| Campo de Transparencia | Detalle |\n|---|---|\n"
                f"| Proyecto evaluado | **{pname}** `[CLIENTE]` |\n"
                f"| Alcance y oferta base | {offer_summary} `[CLIENTE]` |\n"
                f"| Versión del motor | `Prospéctica-V3.2-FaseD` (`{git_commit}`) |\n"
                f"| Modo de generación primaria | `{gen_mode}` |\n"
                f"| Naturaleza de datos simulados | Agentes sintéticos (`{gen_mode}`, no encuestas humanas reales) |\n"
                f"| Cobertura de Base de Datos | {audit.get('db_coverage_pct', 100.0)}% (`surveys={audit.get('surveys_analyzed', 0)}`, `events={audit.get('events_analyzed', 0)}`) `[CALCULADO]` |\n"
                f"| Estado Gate de Calibración | `{cal.get('gate', 'NO_EJECUTADO')}` (anclas verificadas: `{cal.get('verified_anchors_count', 0)}`) |\n"
                f"| Hash SHA-256 de analítica | `{bundle.get('sha256_hash', '')}` |\n\n"
                "### Alcance Metodológico y Reglas de Lectura\n"
                "Este documento sirve para identificar hipótesis críticas, dimensionar rangos financieros bajo incertidumbre, "
                "anticipar barreras de adopción por segmento y diseñar pruebas de campo reales antes de comprometer capital fijo. "
                "Los resultados numéricos aquí expuestos están condicionados al nivel de confianza indicado en el encabezado y deben "
                "contrastarse mediante los experimentos definidos en el Capítulo 17."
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
            return (
                f"### Brief Estructurado y Modelo de Negocio de {pname}\n"
                f"- **Problema central atendido:** {problem_stmt} `[CLIENTE]`\n"
                f"- **Solución / Oferta:** {offer_summary} `[CLIENTE]`\n"
                f"- **Sector:** {sctx.get('sector', 'servicios')} | **Alcance Geográfico:** {sctx.get('geographic_scope', 'Nacional')} `[CLIENTE]`\n"
                f"- **Mecanismo de Ingreso:** `{bm.get('revenue_mechanism', 'tarifa_fija')}` | **Quién paga:** {bm.get('who_pays', 'Usuario final')} `[CLIENTE]`\n"
                f"- **Esquema de cobro evaluado:** {pay_mech} `[CLIENTE]`\n"
                f"- **Confirmación Humana:** `{bool(sctx.get('confirmed', False))}` (confirmado por `{sctx.get('confirmed_by', 'pendiente')}`)\n\n"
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
                "| ID | Indicador / Afirmación | Valor | Institución / Fuente | Período | Etiqueta |\n|---|---|---|---|---|---|\n"
                f"{rows}\n\n"
                "### Trazabilidad de Verificación Documental\n"
                "Para promover cualquier entrada desde el estado de supuesto hasta evidencia primaria verificada, la arquitectura exige descargar o adjuntar la captura oficial "
                "correspondiente en la carpeta `evidence/` del proyecto y calcular el hash SHA-256 sobre los bytes capturados (reglas V-32, V-33 y V-35)."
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
                "La población sintética del estudio se construyó mediante el motor estratificado de **7 capas** (`PersonaEngineV2`), "
                "abandonando rasgos no respaldados y balanceando cuotas por estrato socioeconómico (E1–E6), ciudad DIVIPOLA, rango etario adulto (18–78 años) y sexo.\n\n"
                "| Parámetro de Gobernanza | Valor Auditado | Regla / Estándar |\n|---|---|---|\n"
                f"| Encuestas completadas analizadas | `{audit.get('surveys_analyzed', 0)}` `[CALCULADO]` | V-01 Cobertura muestral |\n"
                f"| Eventos multicanal indexados | `{audit.get('events_analyzed', 0)}` `[CALCULADO]` | R-10 Corpus multicanal |\n"
                f"| Agentes únicos en población | `{audit.get('agents_analyzed', 0)}` `[CALCULADO]` | 7 capas por individuo |\n"
                f"| Respaldo de microdatos DANE (GEIH/ECV) | `{pd_info.get('microdata_available', False)}` (techo `{pd_info.get('confidence_ceiling', 'C')}`) | R-09 Declaración explícita |\n"
                f"| Proporción de jerga regional | `{pd_info.get('slang_share', 0.25)}` | V-22 Tope <= 0.45 |\n"
                "| Imperfecciones humanas modeladas | Aquiescencia, deseabilidad social, umbral de fatiga, inconsistencia | Maestro §8.4 |\n\n"
                "### Controles Anti-Sesgo y Multi-Familia\n"
                "Cada unidad agente-idea-precio se evalúa con semilla individual determinística y rotación entre familias de modelos "
                "para prevenir convergencia artificial, exigiendo variedad de aperturas léxicas (`V-20`), variabilidad de fricción entre canales (`V-21`) "
                "y exclusión de frases plantilla repetitivas (`V-24`)."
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
                f"Se mide de forma separada la recomendación neta (**NPS = {nps.get('nps', 0.0)}** `{synth_tag}`), la distribución de promotores "
                f"({nps.get('promoters_pct', 0.0)}%), pasivos ({nps.get('passives_pct', 0.0)}%) y detractores ({nps.get('detractors_pct', 0.0)}%), "
                "evitando colapsar la escala 0–10 en un promedio ambiguo.\n\n"
                "| Indicador CX / Polarización | Valor | Interpretación |\n|---|---|---|\n"
                f"| NPS Agregado | `{nps.get('nps', 0.0)}` `{synth_tag}` | Balance entre promotores (9-10) y detractores (0-6) |\n"
                f"| Promotores / Pasivos / Detractores | `{nps.get('promoters_pct', 0.0)}%` / `{nps.get('passives_pct', 0.0)}%` / `{nps.get('detractors_pct', 0.0)}%` | Distribución en escala Likert 0-10 |\n"
                f"| Consenso Tastle-Wierman | `{pol.get('consensus', 0.0)}` `[CALCULADO]` | Cercanía de opiniones entre 0 (dispersión) y 1 (consenso) |\n"
                f"| Polarización | `{pol.get('polarization', 0.0)}` `[CALCULADO]` | Intensidad de posturas encontradas en la muestra |\n"
                f"| Coeficiente de Bimodalidad (BC) | `{bim.get('bc', 0.0)}` (alerta=`{bim.get('bimodal_alert', False)}`) | Detecta si el mercado se divide en dos polos irreconciliables |\n"
                f"| Alerta anti-complacencia (V-25) | `{bool(cx.get('sycophancy_warning', False))}` | Verifica ausencia de sesgo positivo artificial |\n\n"
                "### Implicación para Adopción Temprana\n"
                f"Cuando el porcentaje de detractores supera el 35% o el consenso es inferior a 0.55 para **{pname}**, "
                "la comunicación inicial debe centrarse en neutralizar la objeción líder antes de ampliar pauta masiva."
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
                f"Las tasas intermedias del embudo se miden a partir de las decisiones individuales de los agentes aplicándoles un factor de descuento "
                f"por sesgo hipotético de **{disc:.2f}** (para evitar sobreestimar la intención declarada frente a compra efectiva).\n\n"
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
            for c in cb[:4]:
                for q in (c.get("sample_quotes") or [])[:2]:
                    quotes_blocks.append(f"> {q.get('citation_tag', '[Agente]')} «{q.get('quote', '')}» *(Código: `{c.get('code')}`)*")
            quotes_md = "\n\n".join(quotes_blocks) or f"> Sin citas verbatim registradas para {pname}."
            return (
                f"### Análisis Cualitativo del 100% del Corpus — {pname}\n"
                f"Se indexaron **{qual.get('total_texts_indexed', 0)}** textos (`corpus_coverage_pct = {qual.get('corpus_coverage_pct', 100.0)}%`). "
                "Los códigos emergen directamente de las respuestas y eventos multicanal generados para esta idea.\n\n"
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
            return (
                f"### Economía Unitaria y Flujo Mensual Base (M1–M24) — {pname}\n"
                f"- **LTV probable:** `COP {int((ue.get('ltv') or {}).get('probable') or 0):,}` | **CAC (CPA) probable:** `COP {int((ue.get('cpa') or {}).get('probable') or 0):,}` `[CALCULADO]`\n"
                f"- **LTV/CAC probable:** `{ltv_cac:.2f}x` | **Payback probable:** `{payback_m:.1f}` meses | **Punto de equilibrio:** `{int((ue.get('break_even_cases') or {}).get('probable') or 0)}` unidades/mes `[CALCULADO]`\n"
                f"- **Recurrence / LTV:** `has_proven_recurrence={bool(finance.get('has_proven_recurrence'))}`; si CAC supera margen inicial, la recuperación depende de la retención multi-mes explicada.\n\n"
                "| Mes | Leads | Unidades Base | Ingresos | Marketing | EBITDA | Caja Acumulada |\n|---|---|---|---|---|---|---|\n"
                f"{flow_rows}"
            )

        if ch == 13:
            rev = mc.get("revenue_24m_percentiles") or {}
            cash = mc.get("ending_cash_percentiles") or {}
            sens = finance.get("sensitivity_analysis") or []
            sens_rows = "\n".join(
                f"| {s.get('shock_name')} | {s.get('impact_factor')}x | COP {int(s.get('estimated_24m_cash', 0)):,} | {s.get('severity')} |"
                for s in sens
            ) or "| Sin choques | 1.0x | COP 0 | media |"
            scen_rows = "\n".join(
                f"| {sc.get('scenario')} (P{sc.get('percentile', '-')}) | {sc.get('probability_pct', 0)}% | "
                f"COP {int(sc.get('total_revenue_24m', 0)):,} | COP {int(sc.get('ending_cumulative_cash', 0)):,} | {sc.get('break_even_month') or 'N/A'} |"
                for sc in (finance.get("scenarios") or [])
            )
            return (
                f"### Simulación Monte Carlo Multivariable y Análisis de Sensibilidad — {pname}\n"
                f"- **Corridas simuladas:** `{mc.get('runs', 5000)}` | **Semilla:** `{mc.get('seed', 42)}` `[CALCULADO]`\n"
                f"- **Variables muestreadas conjuntamente:** `{', '.join(mc.get('sampled_variables') or ['cpl', 'conv_rate', 'avg_ticket_cop', 'opex'])}`\n"
                f"- **Ingresos 24m (P10 / P50 / P90):** `COP {int(rev.get('p10', 0)):,}` / `COP {int(rev.get('p50', 0)):,}` / `COP {int(rev.get('p90', 0)):,}`\n"
                f"- **Caja final 24m (P10 / P50 / P90):** `COP {int(cash.get('p10', 0)):,}` / `COP {int(cash.get('p50', 0)):,}` / `COP {int(cash.get('p90', 0)):,}`\n"
                f"- **Necesidad máxima de capital de trabajo:** `COP {int(mc.get('funding_need_cop', 0)):,}` `[CALCULADO]`\n\n"
                "| Escenario | Probabilidad | Ingresos 24m | Caja Acumulada 24m | Mes Equilibrio |\n|---|---|---|---|---|\n"
                f"{scen_rows}\n\n"
                "### Sensibilidad Determinística (Reejecución Completa 24 Meses)\n"
                "| Choque Aplicado | Factor | Caja Acumulada 24m Resultante | Severidad |\n|---|---|---|---|\n"
                f"{sens_rows}"
            )

        if ch == 14:
            real_txt = (
                f"Datos reales cargados (`n={real_batch.get('real_trials')}`, tasa posterior `{real_batch.get('posterior_rate')}`) `[REAL]`."
                if real_batch
                else f"Sin lote real cargado aún; estimación sujeta a verificación de campo `{synth_tag}`."
            )
            checks = cal.get("checks") or []
            chk_rows = "\n".join(
                f"| {c.get('anchor_id')} | {c.get('metric')} | {c.get('anchor_value')} | {c.get('simulated_value')} | {c.get('gap_pp')} pp |"
                for c in checks[:15]
            ) or "| ANC-000 | Gate cerrado o sin anclas verificadas con captura en disco | N/D | N/D | `PENDIENTE` |"
            return (
                f"### Calibración Empírica, Estabilidad de Réplicas y Datos Reales — {pname}\n"
                f"- **Gate de Calibración Colombia:** **{cal.get('gate', 'NO_EJECUTADO')}** "
                f"(anclas en banco: `{cal.get('anchors_count', 40)}`, verificadas: `{cal.get('verified_anchors_count', 0)}`, sector/geo: `{cal.get('sector_geo_anchors', 0)}`)\n"
                f"- **Brecha media absoluta:** `{cal.get('mean_absolute_gap_pp', 'N/D')} pp`\n"
                f"- **Recalibración Bayesiana:** {real_txt}\n\n"
                "| ID Ancla | Indicador | Valor Real | Medición Cohorte | Brecha (pp) |\n|---|---|---|---|---|\n"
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
                "Las normas listadas corresponden a requisitos aplicables en Colombia para el sector del estudio y requieren validación jurídica "
                "previa al lanzamiento comercial (regla V-44).\n\n"
                "| Norma | Ámbito | Implicación Operativa | Etiqueta |\n|---|---|---|---|\n"
                f"{reg_rows}"
            )

        if ch == 16:
            return (
                f"### Matriz DOFA Cruzada Trazable — {pname}\n"
                f"Construida exclusivamente a partir de los hallazgos cuantitativos y cualitativos de **{pname}** (sin plantillas genéricas).\n\n"
                "| Cuadrante | Estrategia Específica | Evidencia / Origen Trazable |\n|---|---|---|\n"
                f"| **FO (Ofensiva)** | Capitalizar `{trust_sigs[0]}` en `{best_channel.get('channel_name')}` impulsando el óptimo **COP {int(opt_p):,}** para el JTBD de {pname}. | Cap. 07 (JTBD), Cap. 09 (Óptimo GG), Cap. 10 ({best_channel.get('channel_name')}) |\n"
                f"| **FA (Defensiva)** | Neutralizar la objeción **{top_cb.get('label')}** (`{top_cb.get('share_of_corpus_pct', 0)}%`) mediante protocolo explícito de `{trust_sigs[-1]}` y cumplimiento sectorial. | Cap. 11 (Código `{top_cb.get('code')}`), Cap. 15 (Regulación) |\n"
                f"| **DO (Reorientación)** | Rediseñar la fricción de entrada en `{worst_channel.get('channel_name')}` ({round(float(worst_channel.get('friction_rate', 0))*100, 1)}% fricción) atendiendo `{second_cb.get('label')}`. | Cap. 10 (CDJ `{worst_channel.get('channel_id', 'canal')}`), Cap. 11 |\n"
                f"| **DA (Supervivencia)** | Ejecutar piloto acotado de bajo costo fijo manteniendo Payback <= 12m (actual `{payback_m:.1f}m`) y protegiendo la caja P10 (`COP {int(cash_p10):,}`). | Cap. 12 (Payback), Cap. 13 (Monte Carlo P10/P50) |\n\n"
                "### Hoja de Ruta 90 Días (Hitos SMART)\n"
                f"1. **Días 1–30:** Implementar mensajes y landing específicos de **{pname}** destacando `{trust_sigs[0]}` y prueba en `{best_channel.get('channel_name')}`.\n"
                f"2. **Días 31–60:** Medir elasticidad real alrededor de **COP {int(opt_p):,}** y resolver el cuello de **{top_cb.get('label')}**.\n"
                f"3. **Días 61–90:** Subir lote real `N >= 30` a `/api/real-data/upload` para recalibrar descuento por sesgo hipotético y confirmar `LTV/CAC >= 3.0x`."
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
        offer_summary = str(sctx.get("offer_summary") or sctx.get("topic_short") or pname)
        problem_stmt = str(sctx.get("problem_statement") or f"Necesidad no resuelta atendida por {pname}")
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
        prob_neg = float(mc.get("prob_negative_cash") or 0.0) * 100.0
        m_rows = finance.get("monthly_projection_24m") or []
        m24 = m_rows[-1] if m_rows else {"cumulative_cash": 0, "ebitda": 0, "revenue": 0, "cases_a": 0, "cases_b": 0}
        competitors = comp if isinstance(comp, list) else (comp.get("competitors") or [] if isinstance(comp, dict) else [])
        comp_names = ", ".join(str(c.get("name", "Competidor") if isinstance(c, dict) else c) for c in competitors[:3]) or "actores incumbentes del sector"
        top_seg = (cx.get("segments") or [{}])[0]
        wilson = stats.get("wilson_high_nps_rate") or {}

        analyses: Dict[int, str] = {
            0: (
                f"#### Lectura de Trazabilidad e Integridad Epistémica para {pname}\n"
                f"En la evaluación de **{pname}** dentro del sector `{sector}` ({geo}), la separación estricta entre evidencia observada, cálculo determinístico "
                f"y respuesta sintética evita confundir verosimilitud narrativa con validación empírica. La propuesta analizada ({offer_summary[:160]}) responde al dolor "
                f"central identificado en el brief: *{problem_stmt[:160]}*. Por esta razón, cada cifra reportada arrastra su etiqueta de procedencia hasta los tableros de decisión "
                f"y exportables. Cualquier afirmación de precio, conversión o retención marcada como `{synth_tag}` debe interpretarse como una hipótesis conductual calibrada sobre "
                f"arquetipos del dominio `{sector}`, sujeta al contraste en campo establecido en el Anexo K. En particular, la trazabilidad exige revisar si la muestra de "
                f"`{audit.get('surveys_analyzed', 0)}` encuestas sintéticas y `{audit.get('events_analyzed', 0)}` eventos mantiene cobertura del 100% sobre la base almacenada "
                f"y conserva un estado de gate `{cal.get('gate', 'NO_EJECUTADO')}` antes de escalar pauta o comprometer acuerdos con terceros bajo el mecanismo `{pay_mech}`."
            ),
            1: (
                f"#### Implicaciones Estratégicas del Veredicto Multi-Criterio para {pname}\n"
                f"El dictamen **{verdict_info['verdict']}** para **{pname}** sintetiza cinco compuertas independientes: tracción sintética del embudo (`{adopt_pct:.2f}%`), "
                f"eficiencia de adquisición (`LTV/CAC {ltv_cac:.2f}x` frente al umbral mínimo de `3.0x`), recuperación de inversión comercial (`{payback_m:.1f}` meses), "
                f"resiliencia de tesorería en simulación Monte Carlo (`P10 COP {int(cash_p10):,}` y riesgo de déficit `{prob_neg:.1f}%`) y validez estadística del diferencial por "
                f"segmento (`NPS neto {nps_val}`). Cuando un proyecto falla alguna de estas compuertas, la recomendación ejecutiva no es escalar indiscriminadamente la inversión "
                f"en adquisición, sino aislar qué variable domina el cuello de botella. En el caso particular de {pname}, los mecanismos de confianza propuestos "
                f"(`{', '.join(str(t) for t in trust_sigs[:2])}`) y los riesgos operativos declarados (`{', '.join(str(r) for r in risks_dom[:2])}`) determinan si la fricción "
                f"es esencialmente de confianza inicial o de disposición a pagar bajo el esquema `{pay_mech}`. Superar el veredicto hacia un escenario de expansión exige cerrar "
                f"las brechas documentadas en la tabla de criterios estructurales mediante pilotos acotados en {geo}."
            ),
            2: (
                f"#### Discusión de Hipótesis Falsables y Cobertura de Evidencia Secundaria\n"
                f"Las cuatro hipótesis centrales (`H1`–`H4`) articulan la tesis comercial de **{pname}** frente al comportamiento observado del mercado `{sector}` en {geo}. "
                f"Una hipótesis se considera direccionalmente respaldada únicamente cuando converge la evidencia documental secundaria (`{sec.get('verified_sources_count', 0)}` fuentes "
                f"verificadas con captura y hash) con la respuesta cuantitativa de los arquetipos simulados. Cuando la hipótesis de precio (`H2`, anclada en `COP {int(opt_p):,}`) o la "
                f"hipótesis de objeción principal (`H3`, centrada en `{top_cb.get('label')}`) muestra debilidad o falta de significancia entre subgrupos, el equipo fundador debe "
                f"replantear el encuadre de la oferta ({offer_summary[:120]}) antes de invertir en desarrollo adicional. Asimismo, la presencia de hipótesis con estado `PENDIENTE_VERIFICAR` "
                f"o evidencia secundaria parcial indica puntos ciegos donde no existen anclas externas confirmadas. Documentar explícitamente las condiciones de refutación evita sesgos "
                f"de confirmación durante los experimentos E1–E4 con usuarios reales."
            ),
            3: (
                f"#### Criterios de Inclusión, Exclusión y Auditabilidad de Fuentes ({sector})\n"
                f"La matriz de fuentes secundarias para **{pname}** distingue rigurosamente entre documentos con captura verificada en disco y referencias pendientes de inspección. "
                f"En estudios de mercado enfocados en `{sector}` dentro de {geo}, los sesgos más frecuentes provienen de extrapolar estadísticas agregadas de otros países o confundir "
                f"comunicados promocionales con datos auditados de adopción o tarifas. Por ello, cada registro incorpora dominio de origen, título, fecha recuperada y huella criptográfica "
                f"`sha256` cuando hubo acceso directo al recurso. Si el conteo de fuentes verificadas es inferior al mínimo recomendado por la arquitectura de integridad, la lectura de "
                f"tamaño de mercado (Capítulo 4) y presión competitiva (Capítulo 5) debe mantenerse en grado de confianza conservador (`{kw['conf'].get('grade', 'C')}`). Para el equipo de "
                f"{pname}, enriquecer esta matriz con reportes oficiales regulatorios, pliegos públicos o tarifas verificadas de `{comp_names}` eleva directamente la solidez del caso de negocio."
            ),
            4: (
                f"#### Interpretación Operativa de la Captura Realista (TAM / SAM / SOM) de {pname}\n"
                f"Dimensionar el mercado de **{pname}** exige no detenerse en el universo total teórico (`TAM`), sino aterrizar la capacidad operativa real de captura (`SOM`) en {geo}. "
                f"Un error recurrente en iniciativas de `{sector}` consiste en proyectar cuotas porcentuales uniformes sobre todo el mercado potencial sin modelar la fricción del canal "
                f"ni la velocidad de respuesta del soporte comercial bajo `{pay_mech}`. Bajo la estructura de embudo estimada (`{adopt_pct:.2f}%` de conversión de conocimiento a adopción), "
                f"la porción servible accesible (`SAM`) queda acotada por la disponibilidad de medios de pago compatibles, el nivel de confianza digital de los arquetipos y la capacidad de "
                f"atender objeciones vinculadas a `{top_cb.get('label')}`. En consecuencia, la captura proyectada en el horizonte de 24 meses (`{int(m24.get('cases_a', 0))}` unidades en escenario "
                f"base frente a `{int(m24.get('cases_b', 0))}` en el optimista) representa el techo operativo coherente con el presupuesto de adquisición y la elasticidad observada en precios."
            ),
            5: (
                f"#### Dinámica Competitiva y Ventanas de Diferenciación frente a Incumbentes\n"
                f"El mapa competitivo de **{pname}** frente a `{comp_names}` revela que los usuarios en `{sector}` rara vez comparan soluciones únicamente por precio nominal; evalúan "
                f"el costo total de cambio, la certidumbre de cumplimiento y la respuesta ante reclamos. Cuando los incumbentes dominan el hábito cotidiano, una propuesta nueva enfocada "
                f"en `{offer_summary[:120]}` necesita una ventaja percibida clara en al menos dos atributos que resuelvan `{problem_stmt[:120]}`. Sin embargo, replicar guerras de precios contra "
                f"actores con economías de escala erosiona el margen antes de alcanzar masa crítica. La oportunidad defendible de {pname} reside en activar señales de respaldo concretas "
                f"(`{', '.join(str(t) for t in trust_sigs[:3])}`) y diseñar una experiencia de ingreso de baja fricción por `{best_channel.get('channel_name')}`, donde la tasa de abandono "
                f"estimada (`{float(best_channel.get('friction_rate', 0.25))*100:.1f}%`) ofrece mejor retorno sobre esfuerzo comercial que los canales saturados de los competidores."
            ),
            6: (
                f"#### Lectura Estadística de Heterogeneidad y Control de Riesgos Metodológicos\n"
                f"El análisis inferencial por segmentos para **{pname}** confirma que leer únicamente promedios globales oculta brechas críticas entre perfiles de clientes en {geo}. "
                f"La tasa de promotores estimada con intervalo de Wilson al 95% (`[{wilson.get('ci_low', 0)*100:.1f}%, {wilson.get('ci_high', 0)*100:.1f}%]` sobre `n={wilson.get('n', 0)}`) "
                f"delimita el rango razonable de entusiasmo bajo supuestos sintéticos `{synth_tag}`, mientras que las pruebas Kruskal-Wallis, Mann-Whitney U y Chi-cuadrado verifican si "
                f"las diferencias entre `{top_seg.get('segment', 'segmentos prioritarios')}` y el resto del universo responden a estructura real de preferencias o a varianza muestral. "
                f"Para decisiones de producto y mensajería, esto implica que {pname} debe segmentar su propuesta de valor y no dirigir un único argumento uniforme a toda la base. Cualquier "
                f"segmento con p-valor no significativo o muestra sintética reducida exige recolección focalizada durante la fase de entrevistas reales (Experimento E2)."
            ),
            7: (
                f"#### Arquitectura Psicográfica y Priorización de Segmentos para {pname}\n"
                f"La caracterización psicográfica de los segmentos frente a **{pname}** muestra cómo interactúan las tres dimensiones de trabajo por hacer (JTBD funcional, emocional y social) "
                f"con los frenos específicos del dominio `{sector}`. Aunque el problema funcional declarado (`{problem_stmt[:120]}`) motiva la exploración inicial de {offer_summary[:100]}, "
                f"la decisión final de prueba suele estar bloqueada por la dimensión emocional: el temor a perder dinero, exponer datos personales o quedar sin respaldo cuando surge un imprevisto. "
                f"En la simulación de arquetipos, el segmento `{top_seg.get('segment', 'principal')}` (`{top_seg.get('share_pct', 0)}%` del panel) concentra mayor apertura cuando la promesa de "
                f"valor enfatiza `{trust_sigs[0]}` y reduce pasos previos al primer uso bajo `{pay_mech}`. Priorizar este subgrupo como cabeza de playa inicial maximiza la velocidad de aprendizaje "
                f"y protege la tesorería respecto a intentar educar desde el día uno a los segmentos más escépticos."
            ),
            8: (
                f"#### Profundización en Experiencia Esperada, Fricciones de Servicio y Retención\n"
                f"Los indicadores de experiencia proyectada para **{pname}** (`NPS neto {nps_val}`) deben leerse como un termómetro temprano de fricción entre la expectativa comunicada "
                f"en el brief y la mecánica operativa real de `{offer_summary[:110]}`. En mercados de `{sector}` en {geo}, la mayor caída de recomendación no ocurre por ausencia de interés inicial, "
                f"sino por promesas percibidas como ambiguas en tiempos de respuesta, cargos inesperados o pasos engorrosos al operar `{pay_mech}`. Cada cohorte detractora identificada en el panel "
                f"sintético actúa como alerta temprana sobre riesgos del dominio (`{', '.join(str(r) for r in risks_dom[:2])}`). Corregir estos puntos antes del lanzamiento masivo —por ejemplo, "
                f"transparentando reglas desde el primer contacto y habilitando canales ágiles como `{best_channel.get('channel_name')}`— tiene un impacto multiplicador superior sobre el valor de "
                f"vida del cliente (`LTV`) que aumentar el gasto publicitario en etapas tempranas."
            ),
            9: (
                f"#### Estrategia de Monetización, Anclaje de Valor y Defensabilidad del Precio\n"
                f"La econometría conjunta de Van Westendorp y Gabor-Granger sitúa el punto óptimo sintético de **{pname}** en **COP {int(opt_p):,}**, flanqueado por un piso de escepticismo en "
                f"`COP {int(vw.get('pmc', 0)):,}` y un techo de resistencia en `COP {int(vw.get('pme', 0)):,}`. Fijar una tarifa por debajo del rango aceptable (`COP {int(vw.get('range_low', 0)):,}`) "
                f"no necesariamente acelera la adopción en `{sector}`: frecuentemente activa sospechas sobre calidad, solvencia o costos ocultos, agravando la objeción `{top_cb.get('label')}`. "
                f"Por el contrario, acercarse al límite superior (`COP {int(vw.get('range_high', 0)):,}`) exige que la comunicación haga tangible el retorno económico y las garantías de "
                f"`{trust_sigs[0]}` desde la primera interacción. La elasticidad observada en la curva Gabor-Granger recomienda estructurar una oferta de entrada alineada con `{pay_mech}` en "
                f"torno a `COP {int(opt_p):,}` e incorporar escalamiento por uso o beneficios verificables solo después de consolidar la primera transacción."
            ),
            10: (
                f"#### Ingeniería de Conversión en el Embudo AIDA y Mitigación de Fricción por Canal\n"
                f"Desagregar el recorrido de conversión de **{pname}** desde la exposición inicial hasta la adopción efectiva (`{adopt_pct:.2f}%`) muestra en qué transición se destruye mayor "
                f"cantidad de demanda calificada. Mientras los canales de alta confianza o trato directo como `{best_channel.get('channel_name')}` contienen la fricción en "
                f"`{float(best_channel.get('friction_rate', 0.25))*100:.1f}%`, los puntos de contacto fríos o impersonales como `{worst_channel.get('channel_name')}` elevan el abandono hasta "
                f"`{float(worst_channel.get('friction_rate', 0.55))*100:.1f}%`. Para optimizar el presupuesto de adquisición en `{sector}` ({geo}), el diseño operativo debe redirigir tráfico desde "
                f"los canales de mayor caída hacia secuencias conversacionales cortas que resuelvan dudas sobre `{top_cb.get('label')}` antes de solicitar compromisos financieros bajo `{pay_mech}`. "
                f"Cada punto porcentual recuperado en el paso de consideración a intención reduce proporcionalmente el costo de adquisición (`CAC`) y acerca el payback a la zona meta."
            ),
            11: (
                f"#### Sostenibilidad del Flujo de Caja a 24 Meses y Umbrales de Equilibrio Operativo\n"
                f"La proyección determinística a 24 meses de **{pname}** evalúa si el ritmo de adquisición esperado logra absorber los costos fijos y variables sin asfixiar la liquidez temprana. "
                f"Al cierre del mes 24 en el escenario base, el flujo de ingresos mensuales proyectado alcanza `COP {int(m24.get('revenue', 0)):,}` con un EBITDA mensual de `COP {int(m24.get('ebitda', 0)):,}` "
                f"y caja acumulada de `COP {int(m24.get('cumulative_cash', 0)):,}` bajo la regla de precios `{opt_p:,.0f}` COP. Incluso cuando el resultado final del año dos muestra recuperación, "
                f"el valle de tesorería durante los primeros trimestres constituye la zona de mayor vulnerabilidad para operaciones de `{sector}` que financian crecimiento con capital propio. "
                f"Controlar la pauta mensual en proporción estricta al cumplimiento de hitos de conversión reales (y evitar compromisos fijos irreversibles antes de confirmar retención bajo "
                f"`{pay_mech}`) permite extender la pista de caja y proteger el proyecto frente a demoras en la curva de adopción."
            ),
            12: (
                f"#### Lectura Gerencial de Economía Unitaria: Sensibilidad LTV/CAC y Payback\n"
                f"Los indicadores unitarios de **{pname}** (`LTV/CAC probable {ltv_cac:.2f}x` y recuperación de `CAC` en `{payback_m:.1f}` meses) resumen la salud microeconómica de cada cliente "
                f"incorporado en `{geo}`. Una relación superior a `3.0x` con payback inferior a `12` meses sugiere que cada cohorte adquirida puede autofinanciar la expansión comercial posterior; "
                f"por debajo de ese umbral, crecer más rápido acelera el consumo de caja en lugar de generar valor. El escenario pesimista resulta especialmente revelador: mide qué ocurre cuando "
                f"el costo por clic sube, la tasa de cierre en `{best_channel.get('channel_name')}` cae o aumentan las bajas tempranas por objeciones ligadas a `{top_cb.get('label')}`. En consecuencia, "
                f"las palancas prioritarias de gestión antes de escalar pauta consisten en elevar el margen de contribución neto por usuario, disminuir el abandono del onboarding bajo `{pay_mech}` y "
                f"reforzar el uso recurrente mediante entregables percibidos de `{offer_summary[:100]}`."
            ),
            13: (
                f"#### Gestión Probabilística de Riesgo: Interpretación de Percentiles Monte Carlo\n"
                f"A diferencia de un presupuesto estático de una sola línea, la simulación de `10,000` escenarios Monte Carlo aplicada a **{pname}** captura la interacción simultánea de volatilidad "
                f"en conversión, elasticidad en tarifas (`COP {int(opt_p):,}`), costo de adquisición y deserción en `{sector}`. El diferencial entre el percentil adverso (`P10 COP {int(cash_p10):,}`), "
                f"el escenario central (`P50 COP {int(cash_p50):,}`) y el percentil favorable (`P90 COP {int(cash_p90):,}`) cuantifica la amplitud de resultados posibles sin recurrir a falsas promesas de "
                f"certeza. Una probabilidad de cierre con caja negativa de `{prob_neg:.1f}%` indica el nivel de capital de reserva o línea de contingencia necesaria para no interrumpir operaciones "
                f"frente a trimestres de menor tracción en {geo}. Si dicha probabilidad supera el umbral prudencial del 20%, el plan de acción exige recortar gastos fijos de arranque y condicionar "
                f"nuevas contrataciones o inversión tecnológica a la validación empírica previa del Embudo en el Experimento E1."
            ),
            14: (
                f"#### Síntesis Discursiva de Objeciones y Diseño de Contramedidas de Producto\n"
                f"La codificación cualitativa del corpus sintético generado para **{pname}** evidencia que las barreras psicológicas y operativas se concentran en torno a `{top_cb.get('label')}` "
                f"(`{top_cb.get('share_of_corpus_pct', 0)}%` de menciones) y `{second_cb.get('label')}` (`{second_cb.get('share_of_corpus_pct', 0)}%`). Estas objeciones no deben tratarse únicamente como "
                f"argumentos de venta para responder en un guion comercial; reflejan requisitos de producto y de confianza que el usuario de `{sector}` exige verificar antes de entregar sus datos o "
                f"realizar un pago mediante `{pay_mech}`. Traducir cada código de objeción en cambios concretos —como demostraciones sin registro previo, políticas explícitas de reverso o "
                f"acompañamiento humano mediante `{best_channel.get('channel_name')}` apalancado en `{trust_sigs[0]}`— ataca directamente la causa raíz de deserción descrita en el problema base "
                f"(`{problem_stmt[:100]}`) y reduce la dependencia de descuentos agresivos para cerrar ventas."
            ),
            15: (
                f"#### Implementación Práctica del Cumplimiento Regulatorio y Riesgos del Dominio\n"
                f"El encuadre regulatorio específico del sector `{sector}` en `{geo}` no constituye un trámite posterior al lanzamiento de **{pname}**, sino un determinante directo de viabilidad "
                f"y confianza del usuario final. Tanto el manejo de datos personales (autorización expresa y finalidad específica) como las reglas propias de `{pay_mech}` y la prevención de riesgos "
                f"sectoriales (`{', '.join(str(r) for r in risks_dom[:2])}`) inciden en la disposición de los clientes y aliados institucionales a operar con la plataforma. Integrar avisos transparentes "
                f"en el flujo de registro, conservar trazabilidad de consentimientos y auditar la arquitectura técnica —incluyendo control de secretos y permisos mínimos en repositorios— mitiga la "
                f"exposición a sanciones administrativas o suspensiones operativas. Asimismo, revisar tempranamente los términos de contratación con proveedores tecnológicos y pasarelas garantiza que la "
                f"promesa descrita en `{offer_summary[:100]}` pueda ejecutarse sin interrupciones legales al escalar el volumen transaccional."
            ),
            16: (
                f"#### De la Matriz DOFA a Decisiones Concretas de Ejecución y Posicionamiento\n"
                f"El cruce de fortalezas internas y vulnerabilidades externas para **{pname}** conecta directamente los hallazgos cuantitativos del embudo y pricing con las tensiones cualitativas "
                f"observadas frente a `{comp_names}`. Las fortalezas estructurales derivadas de `{offer_summary[:110]}` y las señales de respaldo `{trust_sigs[0]}` solo generan ventaja sostenible si "
                f"se despliegan en una secuencia disciplinada: primero resolviendo la debilidad asociada a la tasa de adopción inicial (`{adopt_pct:.2f}%`) y a la objeción `{top_cb.get('label')}`, "
                f"antes de intentar capturar segmentos periféricos de alto costo de adquisición. En paralelo, las amenazas identificadas en `{sector}` —incluyendo reacciones defensivas de incumbentes "
                f"o cambios normativos en `{geo}`— obligan a mantener flexibilidad en la estructura de costos y evitar amarrarse a canales de alta fricción como `{worst_channel.get('channel_name')}`. "
                f"Cada cuadrante de la matriz debe traducirse en responsables y entregables medibles durante las próximas ocho semanas."
            ),
            17: (
                f"#### Disciplina de Validación en Campo y Protocolo de Recalibración Continua\n"
                f"El cierre del ciclo analítico de **{pname}** marca el inicio obligatorio de la verificación con humanos reales en `{geo}`, dado que todo modelo sintético (`{bundle.get('generation_mode', 'llm_agent')}`) "
                f"puede sobrestimar la intención declarada frente a la fricción real de sacar dinero o compartir información sensible bajo `{pay_mech}`. Fijar los umbrales de éxito y rechazo de los "
                f"experimentos E1–E4 antes de recolectar la primera respuesta protege al equipo contra racionalizaciones posteriores si la conversión real resulta inferior al `{adopt_pct:.2f}%` simulado. "
                f"Una vez capturados los lotes piloto con consentimiento verificado y anonimización estricta, su carga en `/api/real-data/upload` ejecutará la actualización bayesiana Beta-Binomial, "
                f"ajustando automáticamente los priors de sesgo hipotético, sensibilidad al precio (`COP {int(opt_p):,}`) y aquiescencia para el dominio `{sector}`, convirtiendo este informe en un "
                f"sistema vivo de aprendizaje continuo y no en un documento estático."
            ),
        }
        return analyses.get(ch, "")

