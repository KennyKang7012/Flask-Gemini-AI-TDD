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
    # S-2 修復：對外訊息通用化，不得暴露內部環境變數名稱
    assert body["error"]["message"] == "伺服器內部設定異常，請稍後再試。"


def test_review_api_gemini_failure_returns_503(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def broken_generate(self, prompt):
        raise ConnectionError("network down")

    # Gemini 呼叫層的例外應歸為 AI 服務錯誤（503），而非外洩細節
    monkeypatch.setattr(GeminiClient, "generate", broken_generate)

    res = client.post("/api/review", json={"code": "x"})
    assert res.status_code == 503
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "AI_SERVICE_ERROR"


# ---------- D-4：bugfix 錯誤路徑覆蓋 ----------


def test_bugfix_api_without_key_returns_500(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    res = client.post("/api/bugfix", json={"code": "x", "symptoms": "err"})
    assert res.status_code == 500
    body = res.get_json()
    assert body["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "GEMINI_API_KEY" not in body["error"]["message"]


def test_bugfix_api_gemini_failure_returns_503(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def broken_generate(self, prompt):
        raise ConnectionError("network down")

    monkeypatch.setattr(GeminiClient, "generate", broken_generate)
    res = client.post("/api/bugfix", json={"code": "x", "symptoms": "err"})
    assert res.status_code == 503
    assert res.get_json()["error"]["code"] == "AI_SERVICE_ERROR"


# ---------- 速率限制 ----------


def test_info_reports_configured_model(client, monkeypatch):
    """C-5 修復驗證：/api/info 應動態反映 GEMINI_MODEL。"""
    monkeypatch.setenv("GEMINI_MODEL", "info-model")
    res = client.get("/api/info")
    assert res.status_code == 200
    assert res.get_json()["data"]["model"] == "info-model"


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


def test_rate_limit_shared_across_endpoints(client):
    """C-1 修復驗證：/api/* 額度應跨端點共享（整體每分鐘 10 次，§15）。

    鑑別性設計：4 個端點輪流各請求 6 次（共 24 次，每端點僅 6 次）。
    - 舊實作（每端點各自 10 次）：任何端點都不會達到 10 次 → 永遠不會 429
    - 共享實作：第 11 次起觸發 429
    """
    endpoints = (
        "/api/health",
        "/api/info",
        "/api/review",  # POST {} 回 400，同樣計入速率額度
        "/api/bugfix",  # POST {} 回 400，同樣計入速率額度
    )
    statuses = []
    for _ in range(6):
        for path in endpoints:
            if path in ("/api/review", "/api/bugfix"):
                res = client.post(path, json={})
            else:
                res = client.get(path)
            statuses.append(res.status_code)

    assert all(s == 200 or s == 400 for s in statuses[:10]), (
        "共享額度的前 10 次請求不應觸發 429"
    )
    assert statuses[10] == 429, "第 11 次 /api/* 請求解必觸發共享 429"


# ---------- JSON 契約（C-2/A-1 修復驗證） ----------


def test_api_rejects_non_object_json_array(client):
    res = client.post("/api/review", json=[])
    assert res.status_code == 400
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_api_rejects_non_object_json_string(client):
    res = client.post("/api/review", json="abc")
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_api_rejects_non_object_json_number(client):
    res = client.post("/api/bugfix", json=123)
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_api_404_returns_json(client):
    res = client.get("/api/no-such-endpoint")
    assert res.status_code == 404
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"


def test_api_405_returns_json(client):
    res = client.get("/api/review")  # review 僅接受 POST
    assert res.status_code == 405
    body = res.get_json()
    assert body["error"]["code"] == "METHOD_NOT_ALLOWED"


# ---------- S-3：aspects 白名單 ----------


def test_review_api_rejects_unknown_aspect_element(client):
    res = client.post("/api/review", json={"code": "x", "aspects": ["security", "unknown"]})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_rejects_unknown_aspect_key(client):
    res = client.post(
        "/api/review", json={"code": "x", "aspects": {"security": True, "foo": True}}
    )
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_rejects_non_string_aspect_element(client):
    res = client.post("/api/review", json={"code": "x", "aspects": [123]})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


# ---------- S-4：請求體大小上限 ----------


def test_api_rejects_oversized_body(client):
    res = client.post("/api/review", json={"code": "x" * (1024 * 1024)})
    assert res.status_code == 413
    body = res.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "PAYLOAD_TOO_LARGE"


# ---------- C-3：bugfix 必填驗證與欄位整合標籤 ----------


def test_bugfix_api_rejects_environment_only(client):
    """僅送 environment/context 不得繞過必填驗證（C-3）。"""
    res = client.post(
        "/api/bugfix", json={"code": "x=1", "environment": "Python 3.11"}
    )
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_bugfix_api_rejects_context_only(client):
    res = client.post("/api/bugfix", json={"code": "x=1", "context": "背景說明"})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_bugfix_prompt_labels_sections(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = {}

    def fake_generate(self, prompt):
        calls["prompt"] = prompt
        return "ok"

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
    p = calls["prompt"]
    # 欄位須帶語意標籤，避免環境資訊被誤判為錯誤內容
    assert "症狀" in p
    assert "執行環境" in p
    assert "執行時出現除零例外" in p
    assert "Python 3.11" in p


# ---------- C-4：level 嚴格驗證 ----------


def test_review_api_rejects_numeric_level(client):
    res = client.post("/api/review", json={"code": "x", "level": 123})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_rejects_empty_level(client):
    res = client.post("/api/review", json={"code": "x", "level": ""})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_review_api_defaults_level_when_absent(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = {}

    def fake_generate(self, prompt):
        calls["prompt"] = prompt
        return "ok"

    monkeypatch.setattr(GeminiClient, "generate", fake_generate)
    res = client.post("/api/review", json={"code": "x=1"})
    assert res.status_code == 200
    assert "beginner" in calls["prompt"]
