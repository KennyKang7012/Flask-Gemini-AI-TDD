"""Phase 4 Gemini 客戶端測試（TDD：先紅後綠）。

- 未設定 GEMINI_API_KEY 時建構子必須拋出 RuntimeError
- generate() 的行為以 mock 驗證（不呼叫真實 API）
"""

from types import SimpleNamespace

import pytest

from app.services.gemini_client import (
    DEFAULT_MODEL,
    GeminiClient,
    get_default_model,
)


# ---------- 建構子：環境變數檢查 ----------


def test_gemini_client_requires_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        GeminiClient()


def test_default_model_from_spec():
    # 規格升級後的預設模型（gemini-2.5-flash 已棄置）
    assert DEFAULT_MODEL == "gemini-3.5-flash-lite"


# ---------- C-5：DEFAULT_MODEL 動態讀取 ----------


def test_get_default_model_falls_back_when_env_empty(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "   ")
    assert get_default_model() == "gemini-3.5-flash-lite"


def test_get_default_model_reads_env_dynamically(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "custom-model-x")
    assert get_default_model() == "custom-model-x"


def test_client_uses_dynamic_default_model(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "dynamic-model")
    c = GeminiClient()
    assert c.model == "dynamic-model"


# ---------- C-10：底層客戶端重用 ----------


def test_underlying_client_is_reused(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    c1 = GeminiClient()
    c2 = GeminiClient()
    assert c1._client is c2._client


# ---------- D-1：金鑰輪替時重建客戶端 ----------


def test_client_rebuilt_when_key_changes(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "key-a")
    first = GeminiClient()._client

    monkeypatch.setenv("GEMINI_API_KEY", "key-b")
    second = GeminiClient()._client

    assert first is not second  # D-1：金鑰異動必須重建，不得沿用舊金鑰

    third = GeminiClient()._client
    assert second is third  # 相同金鑰則重用


def test_explicit_model_overrides_default(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    c = GeminiClient(model="custom-model")
    assert c.model == "custom-model"


# ---------- generate()：以 Mock 驗證 ----------


def test_generate_uses_mocked_backend(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    c = GeminiClient()

    def fake_generate_content(*args, **kwargs):
        return SimpleNamespace(text="AI 回應（mock）")

    monkeypatch.setattr(c._client.models, "generate_content", fake_generate_content)
    assert c.generate("提示詞") == "AI 回應（mock）"


def test_generate_returns_empty_when_text_none(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    c = GeminiClient()
    monkeypatch.setattr(
        c._client.models,
        "generate_content",
        lambda *args, **kwargs: SimpleNamespace(text=None),
    )
    assert c.generate("x") == ""


def test_generate_passes_model_and_prompt(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    c = GeminiClient()
    captured = {}

    def fake_generate_content(*args, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(text="ok")

    monkeypatch.setattr(c._client.models, "generate_content", fake_generate_content)
    c.generate("檢查這段程式碼")
    assert captured["model"] == "gemini-3.5-flash-lite"
    assert captured["contents"] == "檢查這段程式碼"
