"""Configuración compartida de pytest para entorno hermético en backend/tests."""

from __future__ import annotations

import os

os.environ.setdefault("SECRET_KEY", "ci-hermetic-secret-key")
os.environ.setdefault("API_KEY", "ci-hermetic-api-key")
os.environ.setdefault("ADMIN_API_KEY", "ci-hermetic-admin-key")
os.environ.setdefault("ZEP_REQUIRED", "False")

from app.config import Config  # noqa: E402

if not Config.SECRET_KEY:
    Config.SECRET_KEY = os.environ["SECRET_KEY"]
if not Config.API_KEY:
    Config.API_KEY = os.environ["API_KEY"]
if not Config.ADMIN_API_KEY:
    Config.ADMIN_API_KEY = os.environ["ADMIN_API_KEY"]
