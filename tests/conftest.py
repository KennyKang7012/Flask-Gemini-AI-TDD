"""pytest 共用 fixtures（Phase 5.4 起使用）。"""

import pytest

from app import create_app


@pytest.fixture
def app(monkeypatch):
    # 測試隔離：測試期間一律使用測試設定，避免 load_dotenv() 載入真實 .env
    # （曾發生紅階段測試打到真實 Gemini 的情況；handoff P1 亦列入）
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    app = create_app()
    app.config.update(TESTING=True)
    app.limiter.reset()  # 每個測試重置速率限制計數，避免互相污染
    return app


@pytest.fixture
def client(app):
    return app.test_client()
