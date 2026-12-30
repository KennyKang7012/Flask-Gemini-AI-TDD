"""Phase 8 API 整合測試。

與 design_zh.md §16 範例的差異說明：
§16 範例為舊版行為（BAD_REQUEST、平坦回應 summary/findings），
實作採 §5.1 的統一回應結構與正典錯誤碼
（VALIDATION_ERROR、data.raw_response/review_text/bugfix_text）。
"""

from app.services.gemini_client import GeminiClient


# ---------- 驗證錯誤（400 類） ----------


def test_review_api_requires_code(client):
    res = client.post("/api/review", json={})
    assert res.status_code == 400
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_rejects_invalid_level(client):
    res = client.post("/api/review", json={"code": "x", "level": "nope"})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_rejects_wrong_aspects_type(client):
    res = client.post(
        "/api/review", json={"code": "x", "aspects": "best_practices"}
    )
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_bugfix_api_requires_code(client):
    res = client.post("/api/bugfix", json={"symptoms": "err"})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_bugfix_api_requires_symptoms_or_error_message(client):
    res = client.post("/api/bugfix", json={"code": "x"})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_api_rejects_non_json_body(client):
    res = client.post("/api/review", data="not json", content_type="text/plain")
    assert res.status_code == 400


# ---------- Mock 環境下的正常情境測試 ----------


def test_review_api_ok_with_mock(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fake_generate(self, prompt):
        return "所見\n- 指出 A\n- 指出 B\n"

    monkeypatch.setattr(GeminiClient, "generate", fake_generate)

    payload = {
        "code": "print('hi')",
        "level": "beginner",
        "aspects": {"best_practices": True},
    }
    res = client.post("/api/review", json=payload)
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["data"]["raw_response"].startswith("所見")
    assert data["data"]["review_text"] == data["data"]["raw_response"]
    assert data["message"] == "程式碼審查已完成。"


def test_review_api_builds_prompt_from_request(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = {}

    def fake_generate(self, prompt):
        calls["prompt"] = prompt
        return "ok"

    monkeypatch.setattr(GeminiClient, "generate", fake_generate)
    res = client.post(
        "/api/review", json={"code": "x=1", "aspects": ["security"]}
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["raw_response"] == "ok"

    p = calls["prompt"]
    assert "x=1" in p                # 程式碼
    assert "beginner" in p           # 等級預設值
    assert "security" in p           # 已選面向
    assert "best_practices" not in p  # 未選面向不應出現


def test_bugfix_api_composes_error_message(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = {}

    def fake_generate(self, prompt):
        calls["prompt"] = prompt
        return "修復中"

    monkeypatch.setattr(GeminiClient, "generate", fake_generate)
    res = client.post(
        "/api/bugfix",
        json={
            "code": "print(1 / 0)",
            "symptoms": "執行時出現除零例外",
            "environment": "Python 3.11",
        },
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["success"] is True
    assert data["data"]["raw_response"] == "修復中"
    assert data["data"]["bugfix_text"] == "修復中"
    assert data["message"] == "錯誤診斷已完成。"

    p = calls["prompt"]
    assert "print(1 / 0)" in p
    assert "除零例外" in p            # symptoms 已整合
    assert "Python 3.11" in p         # environment 已整合


# ---------- 未設定金鑰時的例外處理 ----------


def test_review_api_without_key_returns_500(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.post("/api/review", json={"code": "x"})
    assert res.status_code == 500
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "GEMINI_API_KEY" in body["error"]["message"]


def test_review_api_gemini_failure_returns_503(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def broken_generate(self, prompt):
        raise RuntimeError("gemini connection lost")

    # RuntimeError 是 GeminiClient 內部呼叫層的例外型別，
    # 透過 routes 的分層處理應歸為 AI_SERVICE_ERROR（503）。
    monkeypatch.setattr(
        GeminiClient, "generate", lambda self, prompt: (_ for _ in ()).throw(
            ConnectionError("network down")
        )
    )

    res = client.post("/api/review", json={"code": "x"})
    assert res.status_code == 503
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "AI_SERVICE_ERROR"


# ---------- 速率限制 ----------


def test_rate_limit_health_exceeds(client):
    statuses = [client.get("/api/health").status_code for _ in range(12)]
    assert statuses[0] == 200
    assert 429 in statuses, "連續請求應觸發 429"

    res = client.get("/api/health")
    assert res.status_code == 429
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "RATE_LIMIT"
    assert body["error"]["message"] == "Too many requests"
