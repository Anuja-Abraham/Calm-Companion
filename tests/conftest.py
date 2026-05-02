"""Pytest setup: isolated SQLite DB, no rate limits, Gemini calls stubbed."""

from __future__ import annotations

import os
from pathlib import Path

import pytest


def pytest_configure() -> None:
    db_path = Path(__file__).resolve().parent / "_pytest_calm_companion.db"
    if db_path.exists():
        db_path.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["JWT_SECRET"] = "pytest-jwt-secret-minimum-32-characters-long!!"
    os.environ["RATE_LIMIT_ENABLED"] = "false"


@pytest.fixture(autouse=True)
def _stub_gemini(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(prompt: str) -> str:
        return "Stubbed Gemini response for tests."

    import calm_companion.api.chat as chat_mod
    import calm_companion.spiritual.explainer as ex_mod

    monkeypatch.setattr(chat_mod, "generate_response", fake)
    monkeypatch.setattr(ex_mod, "generate_response", fake)


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from calm_companion.main import app

    with TestClient(app) as c:
        yield c
