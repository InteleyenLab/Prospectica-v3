"""Módulo de Investigación Secundaria, Evidence Ledger, TAM/SAM/SOM y Competencia (§7 V3)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx
import yaml

from ..utils.logger import get_logger
from .live_web_researcher import LiveWebResearcher

logger = get_logger("prospectica.secondary_research")


def _load_baseline_facts_yaml() -> List[Dict[str, Any]]:
    yaml_path = Path(__file__).resolve().parents[2] / "country_packs" / "co" / "baseline_facts.yaml"
    if not yaml_path.exists():
        return []
    try:
        loaded = yaml.safe_load(yaml_path.read_text(encoding="utf-8")) or []
        if isinstance(loaded, list):
            return loaded
    except Exception:
        pass
    return []


# Cargado desde country_packs/co/baseline_facts.yaml (todos con verified: false por defecto — BK-26)
COLOMBIA_BASELINE_SOURCES: List[Dict[str, Any]] = _load_baseline_facts_yaml()


class EvidenceLedger:
    """Registro auditable de evidencias secundarias con hash SHA-256 (§7.7)."""

    def __init__(self, project_dir: Optional[Path] = None):
        self.project_dir = Path(project_dir) if project_dir else None
        self.entries: List[Dict[str, Any]] = []
        if self.project_dir and (self.project_dir / "evidence_ledger.json").exists():
            try:
                self.entries = json.loads((self.project_dir / "evidence_ledger.json").read_text(encoding="utf-8"))
            except Exception:
                self.entries = []

    def add_entry(
        self,
        claim: str,
        value: Any,
        unit: str,
        period: str,
        source_name: str,
        source_url: str,
        source_type: str = "oficial",
        reliability: int = 4,
        used_in: Optional[List[str]] = None,
        snapshot_path: str = "",
        content_bytes: Optional[bytes] = None,
        verified: bool = False,
    ) -> Dict[str, Any]:
        retrieved_at = datetime.now(timezone.utc).isoformat()
        snap_exists = bool(snapshot_path) and Path(snapshot_path).exists()
        is_verified = bool(verified) and snap_exists
        if is_verified:
            payload_bytes = content_bytes if content_bytes is not None else Path(snapshot_path).read_bytes()
            content_hash = hashlib.sha256(payload_bytes).hexdigest()
            label = "[VERIFICADO]"
        else:
            raw_sig = f"{claim}|{value}|{unit}|{period}|{source_name}|{source_url}"
            content_hash = hashlib.sha256(raw_sig.encode("utf-8")).hexdigest()
            label = "[SUPUESTO]"
        eid = f"EV-{len(self.entries) + 1:03d}"
        entry = {
            "evidence_id": eid,
            "claim": claim,
            "value": value,
            "unit": unit,
            "period": period,
            "source_name": source_name,
            "source_url": source_url,
            "retrieved_at": retrieved_at if is_verified else "",
            "content_hash": content_hash,
            "snapshot_path": str(snapshot_path) if is_verified else "",
            "verified": is_verified,
            "label": label,
            "source_type": source_type,
            "reliability": max(1, min(5, int(reliability))),
            "used_in": used_in or ["cap_04", "cap_05"],
        }
        self.entries.append(entry)
        return entry

    def save(self) -> Optional[Path]:
        if not self.project_dir:
            return None
        self.project_dir.mkdir(parents=True, exist_ok=True)
        out = self.project_dir / "evidence_ledger.json"
        out.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")
        return out


class SecondaryResearchEngine:
    """Construye Evidence Ledger, TAM/SAM/SOM (top-down + bottom-up) y matriz competitiva (§7)."""

    def run(
        self,
        study_context: Dict[str, Any],
        quant_indicators: Optional[List[Dict[str, Any]]] = None,
        project_dir: Optional[Path] = None,
        live_fetcher: Optional[Callable[[str], Dict[str, Any]]] = None,
        enable_live_fetch: bool = False,
    ) -> Dict[str, Any]:
        ledger = EvidenceLedger(project_dir=project_dir)
        ledger.entries = []  # Reconstrucción limpia por estudio

        fetcher = live_fetcher
        if fetcher is None and enable_live_fetch:
            fetcher = self._default_robots_fetcher

        evidence_dir = (Path(project_dir) / "evidence") if project_dir else None
        baseline_items = _load_baseline_facts_yaml() or COLOMBIA_BASELINE_SOURCES

        for idx, item in enumerate(baseline_items, start=1):
            snap_path = str(item.get("snapshot_path") or "")
            raw_bytes: Optional[bytes] = None
            verified_flag = bool(item.get("verified", False))
            url = str(item.get("source_url") or "")

            if fetcher is not None and url:
                try:
                    fetched = fetcher(url) or {}
                    if fetched.get("ok") and fetched.get("content_bytes"):
                        raw_bytes = bytes(fetched["content_bytes"])
                        if evidence_dir is not None:
                            evidence_dir.mkdir(parents=True, exist_ok=True)
                            target_file = evidence_dir / f"{item.get('fact_id') or f'BF-{idx:03d}'}.html"
                            target_file.write_bytes(raw_bytes)
                            snap_path = str(target_file)
                            verified_flag = True
                except Exception as exc:  # noqa: BLE001
                    logger.info(f"Descarga no disponible para {url}: {exc}")

            ledger.add_entry(
                claim=item["claim"],
                value=item["value"],
                unit=item["unit"],
                period=item["period"],
                source_name=item["source_name"],
                source_url=url,
                source_type=item["source_type"],
                reliability=item["reliability"],
                used_in=["cap_04", "cap_05", "cap_08", "cap_14"],
                verified=verified_flag,
                snapshot_path=snap_path,
                content_bytes=raw_bytes,
            )

        if enable_live_fetch and live_fetcher is None and evidence_dir is not None:
            try:
                researcher = LiveWebResearcher(timeout_seconds=6.0)
                q_res = researcher.research(
                    simulation_requirement=str(study_context.get("topic_short") or study_context.get("project_name") or ""),
                    country_name="Colombia",
                )
                for widx, hit in enumerate(q_res.get("findings") or [], start=1):
                    h_url = str(hit.get("url") or "")
                    if not h_url:
                        continue
                    fetched = self._default_robots_fetcher(h_url)
                    if fetched.get("ok") and fetched.get("content_bytes"):
                        raw_b = bytes(fetched["content_bytes"])
                        evidence_dir.mkdir(parents=True, exist_ok=True)
                        tfile = evidence_dir / f"WEB-{widx:03d}.html"
                        tfile.write_bytes(raw_b)
                        ledger.add_entry(
                            claim=str(hit.get("snippet") or hit.get("title") or "Hallazgo web"),
                            value=hit.get("title", "web"),
                            unit="fuente_web",
                            period=str(datetime.now(timezone.utc).year),
                            source_name=str(hit.get("title") or "Fuente Web"),
                            source_url=h_url,
                            source_type="web",
                            reliability=3,
                            used_in=["cap_04", "cap_08"],
                            snapshot_path=str(tfile),
                            content_bytes=raw_b,
                            verified=True,
                        )
            except Exception as exc:  # noqa: BLE001
                logger.info(f"LiveWebResearcher omitido: {exc}")

        for q in (quant_indicators or [])[:12]:
            if isinstance(q, dict) and q.get("metric_key"):
                ledger.add_entry(
                    claim=f"Indicador territorial {q.get('metric_key')} ({q.get('scope', 'CO')})",
                    value=q.get("value_num") if q.get("value_num") is not None else q.get("value_text", ""),
                    unit=str(q.get("unit") or ""),
                    period=str(q.get("observed_at") or "2026"),
                    source_name=str(q.get("source_authority") or "Fuente oficial"),
                    source_url="https://www.datos.gov.co/",
                    source_type="oficial",
                    reliability=5 if q.get("source_tier") == "A" else 3,
                    used_in=["cap_04", "cap_08"],
                )

        tam_sam_som = self._compute_tam_sam_som(study_context)
        competitors_matrix = self._build_competitors_matrix(study_context)
        ledger.save()

        return {
            "evidence_count": len(ledger.entries),
            "verified_sources_count": sum(1 for e in ledger.entries if e.get("verified") is True),
            "evidence_ledger": ledger.entries,
            "sources_count": len(ledger.entries),
            "tam_sam_som": tam_sam_som,
            "competitor_matrix": competitors_matrix,
            "competitors_matrix": competitors_matrix,
        }

    @staticmethod
    def _default_robots_fetcher(url: str) -> Dict[str, Any]:
        """Descarga URL respetando robots.txt y sin lanzar excepciones ante fallos de red."""
        if not LiveWebResearcher.check_robots_allowed(url):
            return {"ok": False, "url": url, "error": "disallowed_by_robots"}
        try:
            with httpx.Client(timeout=8.0, follow_redirects=True) as client:
                resp = client.get(url, headers={"User-Agent": "ProspecticaResearchBot/1.0"})
                resp.raise_for_status()
                return {
                    "ok": True,
                    "url": str(resp.url),
                    "status_code": resp.status_code,
                    "content_bytes": resp.content,
                }
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "url": url, "error": str(exc)}

    @staticmethod
    def _compute_tam_sam_som(study_context: Dict[str, Any]) -> Dict[str, Any]:
        geo = str(study_context.get("geographic_scope") or "Nacional")
        ref_price = float(study_context.get("reference_price_cop") or 50_000.0)
        bm_raw = study_context.get("business_model_template") or study_context.get("business_model")
        bm = bm_raw if isinstance(bm_raw, dict) else {}
        rev_mech = str(bm.get("revenue_mechanism") or "tarifa_fija")

        # Población objetivo top-down según alcance geográfico
        if "barrio" in geo.lower() or "local" in geo.lower():
            pop_target = 180_000
            sam_share = 0.25
            som_share = 0.04
            annual_freq = 6.0
        elif "ciudad" in geo.lower():
            pop_target = 2_400_000
            sam_share = 0.20
            som_share = 0.015
            annual_freq = 3.0
        else:
            pop_target = 14_500_000
            sam_share = 0.22
            som_share = 0.008
            annual_freq = 2.5

        unit_rev = ref_price
        if rev_mech == "comision_pct":
            take_rate = float(bm.get("commission_pct") or 0.035)
            avg_ticket = float(bm.get("avg_gmv_ticket_cop") or max(45_000.0, ref_price * 2.0))
            unit_rev = max(1_500.0, avg_ticket * take_rate)

        tam_prob = pop_target * annual_freq * unit_rev
        sam_prob = tam_prob * sam_share
        som_prob = sam_prob * som_share

        # Bottom-up (24 meses) INDEPENDIENTE del SOM: desde capacidad de canales, leads y conversión del brief
        monthly_leads = float(bm.get("monthly_leads") or (250.0 if "barrio" in geo.lower() else 550.0))
        conv_rate = float(bm.get("conversion_rate") or 0.08)
        active_channels = int(bm.get("active_channels") or 3)
        monthly_growth = float(bm.get("monthly_growth") or 0.06)
        avg_tx_24m = float(bm.get("avg_transactions_24m") or 12.0)

        leads_24m = sum(monthly_leads * ((1.0 + monthly_growth) ** m) for m in range(24)) * (0.65 + 0.15 * active_channels)
        bu_clients_24m = leads_24m * conv_rate
        bu_prob = round(bu_clients_24m * avg_tx_24m * unit_rev, 0)
        ratio = round(max(som_prob, bu_prob) / max(1.0, min(som_prob, bu_prob)), 2)

        return {
            "currency": "COP",
            "top_down": {
                "tam": {"min": round(tam_prob * 0.70, 0), "probable": round(tam_prob, 0), "max": round(tam_prob * 1.35, 0), "tag": "[CALCULADO]"},
                "sam": {"min": round(sam_prob * 0.70, 0), "probable": round(sam_prob, 0), "max": round(sam_prob * 1.35, 0), "tag": "[CALCULADO]"},
                "som": {"min": round(som_prob * 0.65, 0), "probable": round(som_prob, 0), "max": round(som_prob * 1.40, 0), "tag": "[CALCULADO]"},
            },
            "bottom_up_24m": {
                "min": round(bu_prob * 0.60, 0),
                "probable": round(bu_prob, 0),
                "max": round(bu_prob * 1.45, 0),
                "tag": "[CALCULADO]",
                "inputs": {
                    "monthly_leads": monthly_leads,
                    "conversion_rate": conv_rate,
                    "active_channels": active_channels,
                    "leads_24m_projected": round(leads_24m, 0),
                },
            },
            "triangulation_ratio": ratio,
            "triangulation_within_3x": ratio <= 3.0,
            "assumptions": [
                f"Población objetivo estimada ({geo}): {pop_target:,} personas/comercios [SUPUESTO]",
                f"Frecuencia anual estimada: {annual_freq} usos/año [SUPUESTO]",
                f"Capacidad bottom-up 24m independiente: {int(monthly_leads)} leads/mes x {active_channels} canales x {conv_rate*100:.1f}% conv [CALCULADO]",
                f"Ingreso unitario base ({rev_mech}): COP {int(unit_rev):,} [CALCULADO]",
            ],
        }

    @staticmethod
    def _build_competitors_matrix(study_context: Dict[str, Any]) -> List[Dict[str, Any]]:
        raw_comps = list(study_context.get("competitors") or [])
        sector = str(study_context.get("sector") or "general")
        sec_low = sector.lower()
        is_fintech = any(tok in sec_low for tok in ("fintech", "pago", "banca", "wallet", "billetera", "recarga", "financ"))
        if is_fintech:
            defaults = [
                {"name": "Alternativa informal / No hacer nada", "type": "sustituto", "price_model": "COP 0 (asume riesgo o tiempo)", "strength": "Cero fricción inicial", "weakness": "Sin respaldo ni trazabilidad"},
                {"name": "Transferencia directa (Nequi / Daviplata)", "type": "indirecto", "price_model": "COP 0", "strength": "Adopción masiva", "weakness": "Sin custodia ni protección ante incumplimiento"},
                {"name": "Marketplace tradicional (Mercado Libre / Marketplace FB)", "type": "directo", "price_model": "Comisión 10%-16% o gratis", "strength": "Tráfico alto", "weakness": "No cubre ventas directas en chat privado"},
                {"name": "Pasarelas de pago (Mercado Pago / PSE / PayU / Wompi)", "type": "indirecto", "price_model": "2.99%-3.49% + COP 900", "strength": "Infraestructura regulada", "weakness": "No organiza acuerdos de entrega paso a paso"},
                {"name": "Comercio presencial o tienda de barrio", "type": "sustituto", "price_model": "Precio mostrador", "strength": "Confianza física inmediata", "weakness": "Horario y cobertura geográfica limitada"},
                {"name": "Referidos por WhatsApp / Voz a voz", "type": "sustituto", "price_model": "Sin tarifa plataforma", "strength": "Alta confianza interpersonal", "weakness": "No escalable fuera del círculo cercano"},
                {"name": "Redes sociales directas (Instagram / TikTok Shop informal)", "type": "indirecto", "price_model": "Pauta opcional", "strength": "Descubrimiento rápido", "weakness": "Alta percepción de fraude"},
                {"name": "Solución especializada líder del sector", "type": "directo", "price_model": f"Tarifa estándar sector {sector}", "strength": "Marca posicionada", "weakness": "Menor adaptación hiperlocal o alto costo"},
            ]
        else:
            defaults = [
                {"name": "Alternativa informal / No hacer nada", "type": "sustituto", "price_model": "Sin costo de plataforma", "strength": "Cero fricción inicial", "weakness": "Sin respaldo ni trazabilidad"},
                {"name": "Solución especializada líder del sector", "type": "directo", "price_model": f"Tarifa estándar sector {sector}", "strength": "Marca posicionada", "weakness": "Menor adaptación hiperlocal o alto costo"},
                {"name": "Plataforma digital de servicios bajo demanda", "type": "directo", "price_model": "Tarifa variable por servicio", "strength": "Cobertura digital rápida", "weakness": "Menor personalización y control de calidad"},
                {"name": "Comercio presencial o proveedor local", "type": "sustituto", "price_model": "Tarifa mostrador o por hora", "strength": "Trato cercano inmediato", "weakness": "Disponibilidad limitada y poca visibilidad"},
                {"name": "Referidos por WhatsApp / Voz a voz", "type": "sustituto", "price_model": "Acuerdo directo", "strength": "Alta confianza interpersonal", "weakness": "No escalable ni con cobertura garantizada"},
                {"name": "Redes sociales directas (Instagram / Facebook)", "type": "indirecto", "price_model": "Contacto directo sin estándar", "strength": "Descubrimiento rápido", "weakness": "Baja verificabilidad del proveedor"},
                {"name": "Directorios y clasificados locales", "type": "indirecto", "price_model": "Por contacto o suscripción", "strength": "Amplio catálogo", "weakness": "No garantiza cumplimiento ni seguimiento"},
                {"name": "Agencia o intermediario tradicional del sector", "type": "directo", "price_model": "Comisión o paquete mensual", "strength": "Estructura operativa formal", "weakness": "Mayor costo y rigidez contractual"},
            ]
        matrix: List[Dict[str, Any]] = []
        seen = set()
        for cname in raw_comps:
            c_clean = str(cname).strip()
            if not c_clean or c_clean.lower() in seen:
                continue
            seen.add(c_clean.lower())
            matrix.append({
                "name": c_clean,
                "type": "directo" if "no hacer" not in c_clean.lower() else "sustituto",
                "value_proposition": f"Competidor identificado en el estudio de {study_context.get('project_name', 'proyecto')}",
                "price_model": "Según oferta pública vigente [SUPUESTO]",
                "segment": study_context.get("geographic_scope", "Colombia"),
                "strength": "Presencia actual en el mercado",
                "weakness": "Brecha frente a la propuesta evaluada",
                "source_tag": "[CLIENTE]",
            })
        for d in defaults:
            if len(matrix) >= 8:
                break
            if d["name"].lower() not in seen:
                seen.add(d["name"].lower())
                matrix.append({
                    "name": d["name"],
                    "type": d["type"],
                    "value_proposition": d["strength"],
                    "price_model": d["price_model"],
                    "segment": "Colombia",
                    "strength": d["strength"],
                    "weakness": d["weakness"],
                    "source_tag": "[SUPUESTO]",
                })
        return matrix
