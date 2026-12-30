"""Phase 5.4 畫面路由測試：各頁面存在確認（GET 200）。"""

PAGE_PATHS = ("/", "/review", "/bugfix")


def test_pages_exist(client):
    for path in PAGE_PATHS:
        res = client.get(path)
        assert res.status_code == 200, f"GET {path} 應回傳 200"


def test_pages_render_expected_content(client):
    checks = {
        "/": "開始程式碼審查",
        "/review": "執行審查",
        "/bugfix": "開始診斷",
    }
    for path, keyword in checks.items():
        res = client.get(path)
        html = res.get_data(as_text=True)
        assert keyword in html, f"GET {path} 的 HTML 應包含「{keyword}」"
