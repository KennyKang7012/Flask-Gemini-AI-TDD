"""pytest 共用 fixtures 與測試環境隔離（D-1/D-2 修復）。"""

import pytest

from app import create_app
from app.services import gemini_client


@pytest.fixture(autouse=True)
def _isolate_gemini_env(monkeypatch):
    """D-1/D-2 修復：對「所有」測試強制使用測試設定，避免宿主環境汙染，
    並在每個測試前後重置 gemini_client 模組級快取。"""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    gemini_client.reset_client()
    yield
    # 測試結束後 monkeypatch 會自動還原環境；快取同樣重置
    gemini_client.reset_client()


@pytest.fixture
def app(_isolate_gemini_env):
    app = create_app()
    app.config.update(TESTING=True)
    app.limiter.reset()  # 每個測試重置速率限制計數，避免互相污染
    return app


@pytest.fixture
def client(app):
    return app.test_client()
