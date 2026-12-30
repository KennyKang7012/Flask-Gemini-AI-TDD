import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    # S-1 修復：debug 由環境變數控制（FLASK_DEBUG=1 才開啟），
    # 避免硬編碼 True 時因誤部署暴露 Werkzeug 除錯器（RCE 風險）
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1", host="127.0.0.1")
