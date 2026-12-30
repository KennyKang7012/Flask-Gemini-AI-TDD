"""API 路由（/api/*）。

Phase 7（design_zh.md §5/§11/§14/§15）：
- POST /api/review、POST /api/bugfix（統一回應結構）
- GET /api/health、GET /api/info（§5.4 追加端點）
- /api/* 共享速率限制：每分鐘 10 次（flask-limiter scope 共享額度）
- 錯誤碼：VALIDATION_ERROR(400) / RATE_LIMIT(429) /
  AI_SERVICE_ERROR(503) / INTERNAL_SERVER_ERROR(500)
- 依設計使用絕對匯入（相對匯入在 run.py 執行時會出錯）

統一回應結構：
- 成功：{"success": True, "data": {"raw_response": ...,
  "review_text"/"bugfix_text": ...}, "message": ...}
- 失敗：{"success": False, "error": {"code": ..., "message": ...}}
"""

from flask import Blueprint, jsonify, request

from app import limiter
from app.domain.models import BugfixRequest, ReviewRequest
from app.services.gemini_client import DEFAULT_MODEL, GeminiClient
from app.services.review_logic import (
    build_bugfix_prompt,
    build_review_prompt,
)

api = Blueprint("api", __name__)

# C-1 修復：以 shared_limit 讓 /api/* 四個端點共享配額（§15：整體每分鐘 10 次）；
# limiter.limit(..., scope=...) 在 flask-limiter 3.8 是「每端點各自計數」。
API_RATE_LIMIT = limiter.shared_limit("10 per minute", scope="api")

MAX_INPUT_CHARS = 20000
VALID_LEVELS = ("beginner", "intermediate", "advanced")


def _success(data, message):
    return jsonify({"success": True, "data": data, "message": message})


def _error(message, code, status):
    return jsonify(
        {"success": False, "error": {"code": code, "message": message}}
    ), status


def _get_json_body():
    # 分層驗證第 1 步：JSON 格式與 Content-Type（design_zh.md §5.3）
    # C-2 修復：必須為 JSON 物件；非物件（陣列/字串/數字）一律以驗證錯誤拒絕，
    # 避免 data.get 觸發 AttributeError 讓 /api/* 回傳非 JSON 的 500
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _normalize_aspects(value):
    """aspects 以陣列接收轉為 dict（§5.1）；同時相容 dict 形式。"""
    if isinstance(value, dict):
        return {str(k): bool(v) for k, v in value.items() if str(k)}
    if isinstance(value, list):
        return {str(k): True for k in value if str(k)}
    return {}


def _extract_str(data, key):
    value = data.get(key)
    if not isinstance(value, str):
        return ""
    return value.strip()


def _compose_error_message(data):
    """把 bugfix 的多個輸入欄位整合為 error_message（§5.2）。"""
    parts = []
    for key in ("symptoms", "error_message", "environment", "context"):
        text = _extract_str(data, key)
        if text:
            parts.append(text)
    return "\n".join(parts)


def _run_gemini(prompt):
    """呼叫 Gemini。RuntimeError（環境設定）歸 500；其餘歸 AI 服務錯誤 503。"""
    try:
        return GeminiClient().generate(prompt)
    except RuntimeError as e:
        # 例：未設定 GEMINI_API_KEY → 系統設定錯誤
        raise InternalConfigError(str(e))
    except Exception:
        raise AiServiceError()


class AiServiceError(Exception):
    pass


class InternalConfigError(Exception):
    def __init__(self, detail):
        super().__init__(detail)
        self.detail = detail


@api.get("/health")
@API_RATE_LIMIT
def health_api():
    """健康檢查（§5.4）。"""
    return _success({"status": "ok"}, "服務正常。")


@api.get("/info")
@API_RATE_LIMIT
def info_api():
    """API 資訊（§5.4）。"""
    return _success(
        {
            "app": "AI 程式碼審查工具",
            "model": DEFAULT_MODEL,
            "endpoints": {
                "/api/review": "POST 程式碼審查",
                "/api/bugfix": "POST 錯誤診斷",
                "/api/health": "GET 健康檢查",
                "/api/info": "GET API 資訊",
            },
        },
        "API 資訊。",
    )


@api.post("/review")
@API_RATE_LIMIT
def review_api():
    data = _get_json_body()
    if data is None:
        return _error(
            "請求必須為 application/json 格式。", "VALIDATION_ERROR", 400
        )

    code = _extract_str(data, "code")
    level = _extract_str(data, "level") or "beginner"
    aspects = data.get("aspects")
    if aspects is None:
        aspects = {"best_practices": True}

    # 分層驗證第 2 步：領域驗證（必填、長度、列舉、面向格式）
    if not code:
        return _error("code 為必填欄位。", "VALIDATION_ERROR", 400)
    if len(code) > MAX_INPUT_CHARS:
        return _error(
            f"程式碼長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )
    if level not in VALID_LEVELS:
        return _error(
            "level 必須為 beginner / intermediate / advanced。",
            "VALIDATION_ERROR",
            400,
        )
    if not isinstance(aspects, (dict, list)):
        return _error("aspects 必須為陣列或物件格式。", "VALIDATION_ERROR", 400)

    try:
        req = ReviewRequest(
            code=code, level=level, aspects=_normalize_aspects(aspects)
        )
        prompt = build_review_prompt(req)
        raw = _run_gemini(prompt)
    except InternalConfigError as e:
        return _error(e.detail, "INTERNAL_SERVER_ERROR", 500)
    except AiServiceError:
        return _error("AI 分析服務發生問題，請稍後再試。", "AI_SERVICE_ERROR", 503)

    return _success(
        {"raw_response": raw, "review_text": raw}, "程式碼審查已完成。"
    )


@api.post("/bugfix")
@API_RATE_LIMIT
def bugfix_api():
    data = _get_json_body()
    if data is None:
        return _error(
            "請求必須為 application/json 格式。", "VALIDATION_ERROR", 400
        )

    code = _extract_str(data, "code")
    error_message = _compose_error_message(data)

    if not code:
        return _error("code 為必填欄位。", "VALIDATION_ERROR", 400)
    if len(code) > MAX_INPUT_CHARS:
        return _error(
            f"程式碼長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )
    if not error_message:
        return _error(
            "symptoms 或 error_message 至少需提供一項。", "VALIDATION_ERROR", 400
        )
    if len(error_message) > MAX_INPUT_CHARS:
        return _error(
            f"錯誤訊息長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )

    try:
        req = BugfixRequest(code=code, error_message=error_message)
        prompt = build_bugfix_prompt(req)
        raw = _run_gemini(prompt)
    except InternalConfigError as e:
        return _error(e.detail, "INTERNAL_SERVER_ERROR", 500)
    except AiServiceError:
        return _error("AI 分析服務發生問題，請稍後再試。", "AI_SERVICE_ERROR", 503)

    return _success(
        {"raw_response": raw, "bugfix_text": raw}, "錯誤診斷已完成。"
    )
