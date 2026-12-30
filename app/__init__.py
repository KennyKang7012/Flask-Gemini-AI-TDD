"""Flask 應用程式工廠（MVP）。

Phase 1 最小配置：
- 建立 Flask 應用
- 載入 .env（python-dotenv）
- 基本錯誤處理（500 保底）

後續 Phase 會擴充：
- Phase 5.3: 註冊畫面路由 blueprint（web）
- Phase 7.1: flask-limiter 速率限制、API blueprint（api）與 429 處理
"""

from flask import Flask
from dotenv import load_dotenv


def create_app():
    app = Flask(__name__)

    # 讀取專案根目錄的 .env（供 GEMINI_API_KEY 等設定使用）
    load_dotenv()

    # Phase 5.3：註冊畫面路由（web blueprint）
    from .routes_web import web
    app.register_blueprint(web)

    @app.errorhandler(500)
    def handle_500(e):
        # Phase 1 基本保底：未捕捉例外回傳簡單錯誤頁
        # Phase 7 會另行實作 API 標準錯誤格式（error.code/message）
        app.logger.exception("Unhandled exception")
        return "Internal Server Error", 500

    return app
