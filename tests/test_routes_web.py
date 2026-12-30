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


def test_web_404_stays_html(client):
    """A-1 修復驗證：非 /api/ 路徑的 404 維持 Flask 預設 HTML 頁。"""
    res = client.get("/no-such-page")
    assert res.status_code == 404
    assert res.content_type.startswith("text/html")


def test_base_html_has_cdn_sri_hashes(client):
    """S-5 修復驗證：CDN 資源應附 integrity 與 crossorigin。"""
    html = client.get("/").get_data(as_text=True)
    assert html.count('integrity="sha384-') >= 2
    assert 'crossorigin="anonymous"' in html


def test_security_headers_are_set(client):
    """S-5 修復驗證：基礎安全回應標頭（畫面與 API 皆需）。"""
    res = client.get("/")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'self'" in res.headers["Content-Security-Policy"]

    api = client.get("/api/health")
    assert api.headers["X-Content-Type-Options"] == "nosniff"
    assert api.headers["X-Frame-Options"] == "DENY"
