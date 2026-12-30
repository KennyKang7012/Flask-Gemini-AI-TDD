"""pytest 共用 fixtures（Phase 5.4 起使用）。"""

import pytest

from app import create_app


@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True)
    app.limiter.reset()  # 每個測試重置速率限制計數，避免互相污染
    return app


@pytest.fixture
def client(app):
    return app.test_client()
