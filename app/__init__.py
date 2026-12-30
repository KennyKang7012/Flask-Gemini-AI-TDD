"""Flask 應用程式工廠（MVP）。

- 建立 Flask 應用與速率限制（flask-limiter）
- 載入 .env（python-dotenv）
- Phase 5.3 註冊畫面路由（web）
- Phase 7.1 註冊 API 路由（api）與全域 429 處理
- 基本錯誤處理（500 保底）
"""

from flask import Flask, jsonify
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# 速率限制器：/api/* 的額度在各自端點以 shared_limit(scope="api") 計算，
# 避免一般畫面瀏覽也佔用 API 額度（design_zh.md §15）。
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://",
)


def create_app():
    app = Flask(__name__)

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

    @app.errorhandler(500)
    def handle_500(e):
        app.logger.exception("Unhandled exception")
        return "Internal Server Error", 500

    # Phase 5.3：畫面路由；Phase 7.1：API 路由
    from .routes_web import web
    from .routes_api import api
    app.register_blueprint(web)
    app.register_blueprint(api, url_prefix="/api")
    return app
