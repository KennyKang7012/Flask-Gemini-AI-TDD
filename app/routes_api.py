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

from flask import Blueprint, current_app, jsonify, request

from app import limiter
from app.domain.models import BugfixRequest, ReviewRequest
from app.services.gemini_client import (
    GeminiClient,
    GeminiConfigError,
    get_default_model,
)
from app.services.review_logic import (
    VALID_ASPECTS,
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


def _run_gemini(prompt):
    """呼叫 Gemini。

    C-6/S-2 修復：拆分「環境設定錯誤」與「SDK 呼叫錯誤」，兩者皆記錄日誌；
    對外僅回通用訊息，不把內部細節（如環境變數名稱）帶進 API 回應。
    """
    try:
        client = GeminiClient()
    except GeminiConfigError as e:
        current_app.logger.error("Gemini 設定錯誤：%s", e)
        raise InternalConfigError()
    except Exception:
        current_app.logger.exception("Gemini 客戶端初始化失敗")
        raise AiServiceError()
    try:
        return client.generate(prompt)
    except Exception:
        current_app.logger.exception("Gemini 呼叫失敗")
        raise AiServiceError()


class AiServiceError(Exception):
    pass


class InternalConfigError(Exception):
    pass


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
            "model": get_default_model(),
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
            "請求必須為 JSON 物件（application/json 格式）。", "VALIDATION_ERROR", 400
        )

    code = _extract_str(data, "code")

    # 分層驗證第 2 步：領域驗證（必填、長度、列舉、面向格式）
    if not code:
        return _error("code 為必填欄位。", "VALIDATION_ERROR", 400)
    if len(code) > MAX_INPUT_CHARS:
        return _error(
            f"程式碼長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )

    # C-4 修復：區分「未提供（預設 beginner）」與「提供了無效值（明確拒絕）」
    raw_level = data.get("level")
    if raw_level is None:
        level = "beginner"
    elif isinstance(raw_level, str) and raw_level.strip() in VALID_LEVELS:
        level = raw_level.strip()
    else:
        return _error(
            "level 必須為 beginner / intermediate / advanced。",
            "VALIDATION_ERROR",
            400,
        )

    # S-3 修復：aspects 限縮為白名單，阻擋任意字串注入 Prompt
    aspects = data.get("aspects")
    if aspects is None:
        aspects = {"best_practices": True}
    if isinstance(aspects, dict):
        selected = list(aspects.keys())
    elif isinstance(aspects, list):
        selected = list(aspects)
    else:
        return _error("aspects 必須為陣列或物件格式。", "VALIDATION_ERROR", 400)
    if not all(isinstance(k, str) for k in selected) or any(
        k not in VALID_ASPECTS for k in selected
    ):
        return _error("aspects 含未定義或格式錯誤的面向。", "VALIDATION_ERROR", 400)

    try:
        req = ReviewRequest(
            code=code, level=level, aspects=_normalize_aspects(aspects)
        )
        prompt = build_review_prompt(req)
        raw = _run_gemini(prompt)
    except InternalConfigError:
        return _error(
            "伺服器內部設定異常，請稍後再試。", "INTERNAL_SERVER_ERROR", 500
        )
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
            "請求必須為 JSON 物件（application/json 格式）。", "VALIDATION_ERROR", 400
        )

    code = _extract_str(data, "code")
    symptoms = _extract_str(data, "symptoms")
    error_message = _extract_str(data, "error_message")
    environment = _extract_str(data, "environment")
    context = _extract_str(data, "context")

    if not code:
        return _error("code 為必填欄位。", "VALIDATION_ERROR", 400)
    if len(code) > MAX_INPUT_CHARS:
        return _error(
            f"程式碼長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )

    # C-3 修復：明確要求 symptoms 或 error_message，environment/context 不得替代
    if not symptoms and not error_message:
        return _error(
            "symptoms 或 error_message 至少需提供一項。", "VALIDATION_ERROR", 400
        )

    # C-3 補強：長度上限以「實際內容」計算（不含語意標籤），避免恰好 20,000 字被標籤擠爆
    if (
        len(symptoms)
        + len(error_message)
        + len(environment)
        + len(context)
        > MAX_INPUT_CHARS
    ):
        return _error(
            f"錯誤訊息長度超出上限（{MAX_INPUT_CHARS} 字）。", "VALIDATION_ERROR", 400
        )

    # 帶語意標籤組裝，避免環境資訊被誤判為錯誤內容（C-3 第二點）
    sections = []
    if symptoms:
        sections.append(f"症狀（Symptoms）：\n{symptoms}")
    if error_message:
        sections.append(f"錯誤訊息（Error message）：\n{error_message}")
    if environment:
        sections.append(f"執行環境（Environment）：\n{environment}")
    if context:
        sections.append(f"補充資訊（Context）：\n{context}")
    composed = "\n\n".join(sections)

    try:
        req = BugfixRequest(code=code, error_message=composed)
        prompt = build_bugfix_prompt(req)
        raw = _run_gemini(prompt)
    except InternalConfigError:
        return _error(
            "伺服器內部設定異常，請稍後再試。", "INTERNAL_SERVER_ERROR", 500
        )
    except AiServiceError:
        return _error("AI 分析服務發生問題，請稍後再試。", "AI_SERVICE_ERROR", 503)

    return _success(
        {"raw_response": raw, "bugfix_text": raw}, "錯誤診斷已完成。"
    )
