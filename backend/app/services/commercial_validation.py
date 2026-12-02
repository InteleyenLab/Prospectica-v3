"""Validación Comercial Independiente de Demanda (separada de la calibración demográfica de atributos sintéticos)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from .analytics.weighting_and_stats import wilson_ci_95


class CommercialDemandValidator:
    """Evalúa métricas comerciales predichas frente a observaciones reales independientes y documentadas."""

    ALLOWED_OBSERVATION_SOURCES: frozenset[str] = frozenset(
        {
            "piloto_real",
            "encuesta_real_campo",
            "experimento_independiente",
            "fuente_documentada",
        }
    )

    @staticmethod
    def _is_synthetic_or_llm_source(obs: Dict[str, Any]) -> bool:
        if obs.get("is_synthetic_llm_output") is True:
            return True
        src_type = str(obs.get("source_type") or "").strip().lower()
        if not src_type or src_type not in CommercialDemandValidator.ALLOWED_OBSERVATION_SOURCES:
            return True
        for forbidden in ("llm", "sintet", "synthetic", "heuristic", "rules_domain"):
            if forbidden in src_type:
                return True
        return False

    def evaluate(
        self,
        *,
        predicted_metrics: Dict[str, float],
        real_observations: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Compara métricas de demanda (aceptación, conversión, precio) contra observaciones reales documentadas."""
        if not real_observations:
            return {
                "executed": False,
                "status": "SIN_OBSERVACIONES_REALES",
                "commercial_validation_passed": False,
                "reason": (
                    "No existen observaciones reales independientes (piloto, encuesta en campo o experimento); "
                    "la calibración demográfica de atributos sintéticos no valida la demanda comercial."
                ),
                "mae_pp": None,
                "checks": [],
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }

        synthetic_entries = [obs for obs in real_observations if self._is_synthetic_or_llm_source(obs)]
        if synthetic_entries:
            bad_sources = sorted({str(e.get("source_type") or "desconocido") for e in synthetic_entries})
            return {
                "executed": False,
                "status": "RECHAZADO_FUENTE_SINTETICA",
                "commercial_validation_passed": False,
                "reason": (
                    "Rechazado cerrado: las observaciones incluyen salidas sintéticas o de LLM "
                    f"({', '.join(bad_sources)}). Solo se aceptan piloto_real, encuesta_real_campo, "
                    "experimento_independiente o fuente_documentada."
                ),
                "mae_pp": None,
                "checks": [],
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }

        checks: List[Dict[str, Any]] = []
        gaps: List[float] = []
        within_count = 0
        for obs in real_observations:
            metric = str(obs.get("metric") or "").strip()
            doc_ref = str(obs.get("document_ref") or "").strip()
            obs_at = str(obs.get("observed_at") or "").strip()
            sample_n = int(obs.get("sample_size") or 0)
            successes = obs.get("successes")
            obs_pct_raw = obs.get("observed_value_pct")
            if not metric or not doc_ref or not obs_at or sample_n <= 0:
                return {
                    "executed": False,
                    "status": "DOCUMENTACION_INCOMPLETA",
                    "commercial_validation_passed": False,
                    "reason": (
                        f"Observación '{metric or 'sin_nombre'}' sin document_ref, observed_at o sample_size > 0."
                    ),
                    "mae_pp": None,
                    "checks": [],
                    "evaluated_at": datetime.now(timezone.utc).isoformat(),
                }

            if obs_pct_raw is not None:
                obs_pct = float(obs_pct_raw)
                k_succ = int(successes) if successes is not None else int(round((obs_pct / 100.0) * sample_n))
            elif successes is not None:
                k_succ = int(successes)
                obs_pct = round(100.0 * k_succ / sample_n, 2)
            else:
                return {
                    "executed": False,
                    "status": "DOCUMENTACION_INCOMPLETA",
                    "commercial_validation_passed": False,
                    "reason": f"Observación '{metric}' sin observed_value_pct ni successes.",
                    "mae_pp": None,
                    "checks": [],
                    "evaluated_at": datetime.now(timezone.utc).isoformat(),
                }

            ci_lo, ci_hi = wilson_ci_95(max(0, min(sample_n, k_succ)), sample_n)
            ci_lo_pct = round(ci_lo * 100.0, 2)
            ci_hi_pct = round(ci_hi * 100.0, 2)
            tol_pp = float(obs.get("tolerance_pp") or 10.0)
            pred_raw = predicted_metrics.get(metric)
            if pred_raw is None:
                checks.append(
                    {
                        "metric": metric,
                        "source_type": obs.get("source_type"),
                        "source_name": obs.get("source_name"),
                        "document_ref": doc_ref,
                        "observed_at": obs_at,
                        "sample_size": sample_n,
                        "observed_value_pct": round(obs_pct, 2),
                        "predicted_value_pct": None,
                        "ci_95_low_pct": ci_lo_pct,
                        "ci_95_high_pct": ci_hi_pct,
                        "gap_pp": None,
                        "tolerance_pp": tol_pp,
                        "within_tolerance": False,
                    }
                )
                continue

            pred_pct = float(pred_raw)
            gap_pp = round(abs(pred_pct - obs_pct), 2)
            gaps.append(gap_pp)
            passed = (gap_pp <= tol_pp) or (ci_lo_pct <= pred_pct <= ci_hi_pct)
            if passed:
                within_count += 1
            checks.append(
                {
                    "metric": metric,
                    "source_type": obs.get("source_type"),
                    "source_name": obs.get("source_name"),
                    "document_ref": doc_ref,
                    "observed_at": obs_at,
                    "sample_size": sample_n,
                    "observed_value_pct": round(obs_pct, 2),
                    "predicted_value_pct": round(pred_pct, 2),
                    "ci_95_low_pct": ci_lo_pct,
                    "ci_95_high_pct": ci_hi_pct,
                    "gap_pp": gap_pp,
                    "tolerance_pp": tol_pp,
                    "within_tolerance": passed,
                }
            )

        mae = round(sum(gaps) / len(gaps), 2) if gaps else None
        pass_ratio = within_count / max(1, len(checks))
        if mae is None or pass_ratio < 0.50:
            status = "NO_APROBADO"
        elif pass_ratio >= 0.80 and mae <= 10.0:
            status = "APROBADO"
        else:
            status = "PARCIAL"

        return {
            "executed": True,
            "status": status,
            "commercial_validation_passed": status == "APROBADO",
            "observations_count": len(checks),
            "within_tolerance_count": within_count,
            "mae_pp": mae,
            "checks": checks,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }
