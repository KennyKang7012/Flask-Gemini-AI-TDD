"""Flask 應用程式工廠（MVP）。

- 建立 Flask 應用與速率限制（flask-limiter）
- 載入 .env（python-dotenv）
- Phase 5.3 註冊畫面路由（web）
- Phase 7.1 註冊 API 路由（api）與全域 429 處理
- 基本錯誤處理（500 保底）
"""

from flask import Flask, jsonify, request
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.exceptions import HTTPException

# 速率限制器：/api/* 的額度在各自端點以 shared_limit(scope="api") 計算，
# 避免一般畫面瀏覽也佔用 API 額度（design_zh.md §15）。
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
)


def create_app():
    app = Flask(__name__)
    # S-4 修復：限制請求體大小（1 MB），超額由 HTTPException 處理器回 413 JSON
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

    # 讀取專案根目錄的 .env（供 GEMINI_API_KEY 等設定使用）
    load_dotenv()
    limiter.init_app(app)
    app.limiter = limiter  # 依設計：Limiter 儲存為 app.limiter

    @app.errorhandler(429)
    def ratelimit_handler(e):
        # 超過速率限制（design_zh.md §9/§15）
        return jsonify(
            {
                "success": False,
                "error": {"code": "RATE_LIMIT", "message": "Too many requests"},
            }
        ), 429

    @app.after_request
    def set_security_headers(resp):
        # S-5 修復：基礎安全回應標頭
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault(
            "Content-Security-Policy",
            (
                "default-src 'self'; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "script-src 'self' https://cdn.jsdelivr.net; "
                "img-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; frame-ancestors 'none'; "
                "base-uri 'self'; form-action 'self'"
            ),
        )
        return resp

    @app.errorhandler(HTTPException)
    def handle_http_exception(e):
        # A-1 修復：/api/* 一律回傳統一 JSON 錯誤格式；
        # 其他路徑（畫面路由）保留 Flask 預設 HTML 錯誤頁。
        if request.path.startswith("/api/"):
            code_map = {
                404: "NOT_FOUND",
                405: "METHOD_NOT_ALLOWED",
                413: "PAYLOAD_TOO_LARGE",
            }
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": code_map.get(e.code, "HTTP_ERROR"),
                        "message": e.name,
                    },
                }
            ), e.code
        return e

    @app.errorhandler(500)
    def handle_500(e):
        app.logger.exception("Unhandled exception")
        if request.path.startswith("/api/"):
            # A-1 修復：API 路徑的未處理例外也回傳 JSON，維持 JSON 契約
            return jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "INTERNAL_SERVER_ERROR",
                        "message": "伺服器內部錯誤，請稍後再試。",
                    },
                }
            ), 500
        return "Internal Server Error", 500

    # Phase 5.3：畫面路由；Phase 7.1：API 路由
    from .routes_web import web
    from .routes_api import api
    app.register_blueprint(web)
    app.register_blueprint(api, url_prefix="/api")
    return app
