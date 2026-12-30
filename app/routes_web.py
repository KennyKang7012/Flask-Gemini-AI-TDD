"""畫面路由（SSR）：首頁／程式碼審查／錯誤診斷。

Blueprint 名稱為「web」（對應 design_zh.md §10，並與
app/__init__.py 的 `from .routes_web import web` 一致）。
"""

from flask import Blueprint, render_template

web = Blueprint("web", __name__)


@web.get("/")
def index():
    return render_template("index.html")


@web.get("/review")
def review_page():
    return render_template("review.html")


@web.get("/bugfix")
def bugfix_page():
    return render_template("bugfix.html")
