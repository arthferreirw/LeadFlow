"""Shared pytest fixtures for LeadFlow backend tests."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL não definida; testes de integração com PostgreSQL pulados.")
    env = dict(os.environ, DATABASE_URL=url)
    subprocess.run([sys.executable, str(BACKEND_DIR / "migrate.py")], env=env, cwd=BACKEND_DIR, check=True)
    return url


@pytest.fixture()
def client(test_database_url: str, monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("DATABASE_URL", test_database_url)
    monkeypatch.setenv("INTEGRATION_KEY", "test-integration-key-1234567890")
    monkeypatch.setenv("CRM_USERNAME", "admin")
    monkeypatch.setenv("CRM_PASSWORD", "test-crm-pass-123456")
    monkeypatch.setenv("AUTO_REPLY_ENABLED", "false")

    from app.main import app

    return TestClient(app)
