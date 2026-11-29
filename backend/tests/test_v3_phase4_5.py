"""Pruebas de Fase 4 y Fase 5 (≥40 anclas Colombia, Dashboard Backtesting 15 casos y UI V3)."""

from __future__ import annotations

from app import create_app
from app.services.backtesting import DEFAULT_BACKTEST_CASES, BacktestingEngine
from app.services.calibration import COLOMBIA_ANCHORS


def test_p5_40_colombia_anchors_and_backtesting_dashboard(monkeypatch):
    from app.config import Config
    monkeypatch.setattr(Config, "SECRET_KEY", Config.SECRET_KEY or "test-secret")
    monkeypatch.setattr(Config, "API_KEY", Config.API_KEY or "test-api-key")
    headers = {"X-API-Key": Config.API_KEY}

    assert len(COLOMBIA_ANCHORS) >= 40
    assert len(DEFAULT_BACKTEST_CASES) == 0

    dash = BacktestingEngine.get_dashboard_status()
    assert dash["status"] == "sin_casos_verificados"
    assert dash["n_cases"] == 0

    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()
    r = client.get("/api/backtesting/dashboard", headers=headers)
    assert r.status_code == 200
    assert r.get_json()["data"]["status"] == "sin_casos_verificados"
    assert r.get_json()["data"]["n_cases"] == 0
