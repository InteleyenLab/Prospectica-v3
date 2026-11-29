"""Framework de Backtesting: mide precisión de Prospéctica frente a casos históricos reales."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# Prohibido incluir casos históricos inventados en el código (R-03 / Ley 1480).
DEFAULT_BACKTEST_CASES: List[Dict[str, Any]] = []


class BacktestingEngine:
    """Evalúa predicciones sintéticas vs resultados observados en casos históricos reales verificados."""

    CASES_DIR = Path(__file__).resolve().parents[2] / "backtest_cases"

    @staticmethod
    def _parse_case_file(path: Path) -> Optional[Dict[str, Any]]:
        text = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json":
            return json.loads(text)
        try:
            import yaml  # type: ignore

            loaded = yaml.safe_load(text)
            return loaded if isinstance(loaded, dict) else None
        except Exception:
            return None

    @classmethod
    def load_verified_cases(cls, cases_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
        """Carga únicamente casos con procedencia real verificada (snapshot previo + fuente + firma)."""
        target_dir = Path(cases_dir) if cases_dir else cls.CASES_DIR
        if not target_dir.exists() or not target_dir.is_dir():
            return []

        verified: List[Dict[str, Any]] = []
        for fpath in sorted(target_dir.iterdir()):
            if fpath.suffix.lower() not in (".yaml", ".yml", ".json"):
                continue
            data = cls._parse_case_file(fpath)
            if not isinstance(data, dict):
                continue
            has_provenance = (
                bool(str(data.get("verified_by") or "").strip())
                and bool(str(data.get("outcome_source_url") or "").strip())
                and bool(str(data.get("public_inputs_snapshot") or "").strip())
            )
            if not has_provenance:
                continue
            snap_path = Path(str(data["public_inputs_snapshot"]))
            if not snap_path.is_absolute():
                snap_path = target_dir / snap_path
            if not snap_path.exists():
                continue
            verified.append(data)
        return verified

    @staticmethod
    def evaluate_case(
        case_name: str,
        predicted_conversion: float,
        actual_conversion: float,
        predicted_price_cop: float,
        actual_price_cop: float,
        predicted_go: bool,
        actual_success: bool,
    ) -> Dict[str, Any]:
        conv_ae = abs(float(predicted_conversion) - float(actual_conversion))
        price_ape = abs(float(predicted_price_cop) - float(actual_price_cop)) / max(1.0, float(actual_price_cop))
        decision_hit = bool(predicted_go) == bool(actual_success)
        return {
            "case_name": case_name,
            "conversion_abs_error_pp": round(conv_ae * 100.0, 2),
            "price_mape_pct": round(price_ape * 100.0, 2),
            "decision_hit": decision_hit,
        }

    @classmethod
    def run_benchmark_suite(cls, cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not cases:
            return {
                "status": "sin_casos_verificados",
                "n_cases": 0,
                "cases_count": 0,
                "message": "No hay evidencia de precisión publicable",
                "results": [],
            }
        evaluated = [cls.evaluate_case(**c) for c in cases]
        n = len(evaluated)
        return {
            "status": "ok",
            "n_cases": n,
            "cases_count": n,
            "mean_conversion_mae_pp": round(sum(r["conversion_abs_error_pp"] for r in evaluated) / n, 2),
            "mean_price_mape_pct": round(sum(r["price_mape_pct"] for r in evaluated) / n, 2),
            "decision_accuracy_pct": round(100.0 * sum(1 for r in evaluated if r["decision_hit"]) / n, 2),
            "results": evaluated,
        }

    @classmethod
    def get_dashboard_status(
        cls,
        cases: Optional[List[Dict[str, Any]]] = None,
        min_verified: int = 10,
    ) -> Dict[str, Any]:
        verified_cases = cases if cases is not None else cls.load_verified_cases()
        if len(verified_cases) < min_verified:
            return {
                "status": "sin_casos_verificados",
                "n_cases": len(verified_cases),
                "cases_count": len(verified_cases),
                "min_required": min_verified,
                "message": "No hay evidencia de precisión publicable",
            }
        return cls.run_benchmark_suite(verified_cases)
