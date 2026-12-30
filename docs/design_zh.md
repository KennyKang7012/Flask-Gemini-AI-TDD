# 自動化程式碼審查應用 設計書（MVP・僅限本地・TDD）

## 1. 目標

* 畫面：首頁（模式選擇）／程式碼審查／錯誤診斷（使用 Bootstrap 最小化 UI）
* 伺服器：Flask（Jinja2 模板）
* AI：Gemini（google-genai 官方 SDK，模型 `gemini-3.5-flash-lite`）
* 必備功能：
  1. 程式碼審查（等級：初學者/中級/進階，面向切換）
  2. 錯誤修復支援（問題點/修復步驟/修復程式碼/預防措施）
  3. 結果的易讀顯示
  4. API 金鑰管理（`GEMINI_API_KEY` 環境變數）
  5. 基本錯誤處理
  6. 速率限制（每分鐘 10 次）

---

## 2. 技術棧 / 套件

* 建議 Python 3.11（支援 3.9+）
* Flask 3.x / Jinja2
* Bootstrap 5（CDN）
* google-genai（官方 SDK）**※ 建議簡單實作：不使用進階設定功能，僅使用基本 API**
* python-dotenv（本地讀取 `.env`）
* flask-limiter（速率限制）
* pytest / pytest-flask / coverage / flake8

### requirements.txt

```
Flask==3.0.3
python-dotenv==1.0.1
flask-limiter==3.8.0
google-genai==0.3.0
pytest==8.3.2
pytest-flask==1.3.0
coverage==7.6.1
flake8==7.1.1
```

### 🎯 簡化原則（實作教訓）

**MVP 思想**: 重視確定性而非複雜性
- ✅ 從 **可運作的最小限度** 開始
- ✅ 僅使用 **實際存在的功能**（必須確認 SDK 實體）
- ✅ **直覺的 API 設計**（避免過於技術性的命名）
- ❌ 假設不存在的功能（例如：ThinkingConfig）
- ❌ 添加過多的設定參數
- ❌ 理想化但未經驗證的實作

**設計→實作原則**:
1. 確認 SDK 文件的實體
2. 以最小限度的 API 呼叫確認運作
3. 根據需要添加功能
4. 最後才考慮複雜性

---

## 3. 目錄結構

```
project_root/
├─ app/
│  ├─ __init__.py            # create_app(), limiter, error handlers
│  ├─ routes_web.py          # 畫面路由（SSR）
│  ├─ routes_api.py          # API 路由（/api/*）
│  ├─ services/
│  │   ├─ gemini_client.py   # Gemini SDK 呼叫
│  │   └─ review_logic.py    # 提示詞生成/輸出解析（純函式）
│  ├─ domain/
│  │   └─ models.py          # dataclass 輸入輸出模型
│  ├─ templates/
│  │   ├─ base.html
│  │   ├─ index.html         # 首頁
│  │   ├─ review.html        # 程式碼審查畫面
│  │   └─ bugfix.html        # 錯誤診斷畫面
│  └─ static/
│      ├─ css/style.css
│      └─ js/main.js
├─ tests/
│  ├─ conftest.py
│  ├─ test_routes_web.py
│  ├─ test_routes_api.py
│  ├─ test_review_logic.py
│  └─ test_gemini_client.py
├─ .env.example              # GEMINI_API_KEY=（保持空白提交）
├─ .gitignore
├─ run.py                    # 本地啟動
└─ README.md
```

---

## 4. 畫面/UI 方針（Bootstrap）

* 由共通頁首（導覽列）、容器、卡片組成。
* 配色方案盡可能將需求顏色覆寫至 Bootstrap（style.css）。
  * 主色：#4A90E2、強調（成功）：#5CB85C、錯誤：#D9534F
* 首頁：中央卡片包含 2 個按鈕（審查／錯誤診斷）
* 審查：程式碼區域、單選（等級）、開關（面向）→「執行審查」
* 錯誤診斷：左（程式碼・錯誤訊息）／右（結果卡片）→「分析問題」
* 載入中：遮罩＋旋轉圖示（Bootstrap spinner）
* 警示：使用 `alert-danger` / `alert-success`

---

## 5. API 規格（JSON）

### 共通

* Base path: `/api`
* 標頭：`Content-Type: application/json`
* 速率限制：每分鐘 10 次（429 時回傳標準錯誤）
* 錯誤格式：

```json
{ "error": { "code": "ERROR_CODE", "message": "說明" } }
```

### 5.1 POST `/api/review`

**Request**

```json
{
  "code": "string",                                 // 必填
  "level": "basic" | "detailed" | "expert",        // 必填（由 beginner/intermediate/advanced 變更）
  "aspects": ["quality", "security", "performance", "maintainability", "readability", "testing"], // 必填（陣列格式）
  "context": "string"                               // 選填（追加資訊・上下文）
}
```

**實作注意**: aspects 以陣列接收，在 ReviewRequest 領域物件中會轉換為字典格式（aspect: True）。

**Response**

**🚨 重要: API 回應結構（初級工程師必讀）**

所有 API 回傳統一的回應結構：

**成功時的回應結構:**
```json
{
  "success": true,
  "data": {
    "raw_response": "來自 Gemini API 的原始回應（直接顯示）",
    "review_text": "為了相容性的別名（內容與 raw_response 相同）"
  },
  "message": "程式碼審查已完成。"
}
```

**錯誤時的回應結構:**
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "日文錯誤訊息"
  }
}
```

**⚠️ 前端實作注意事項:**
- 存取成功資料: `result.data.raw_response` 或 `result.data.review_text`
- 存取錯誤訊息: `result.error.message`
- **❌ 錯誤**: `result.raw_response` （直接存取）
- **✅ 正確**: `result.data.raw_response` （嵌套結構）

### 5.2 POST `/api/bugfix`

**Request**

```json
{
  "code": "string",            // 必填
  "symptoms": "string",        // 必填（發生的問題・症狀）
  "error_message": "string",   // 選填（具體的錯誤訊息）
  "environment": "string",     // 選填（執行環境・語言）
  "context": "string"          // 選填（追加資訊・背景）
}
```

**實作注意**: API 接收多個欄位，並整合至 BugfixRequest 領域物件的 error_message 中傳遞。

**Response**

**統一的回應結構（與 review 相同）:**
```json
{
  "success": true,
  "data": {
    "raw_response": "來自 Gemini API 的原始回應（直接顯示）",
    "bugfix_text": "為了相容性的別名（內容與 raw_response 相同）"
  },
  "message": "錯誤診斷已完成。"
}
```

**⚠️ 前端實作注意事項:**
- 存取成功資料: `result.data.raw_response` 或 `result.data.bugfix_text`
- **❌ 錯誤**: `result.raw_response` （直接存取）
- **✅ 正確**: `result.data.raw_response` （嵌套結構）

### 5.3 錯誤處理設計

**實作中發現的重要模式**:

#### HTTP 狀態碼體系
- **400 Bad Request**: 驗證錯誤（缺少必填欄位、格式錯誤等）
- **429 Too Many Requests**: 超過速率限制（每分鐘 10 次）
- **503 Service Unavailable**: AI_SERVICE_ERROR（Gemini API 問題）
- **500 Internal Server Error**: 系統錯誤

#### 分層錯誤處理
1. **JSON 驗證**: Content-Type、JSON 格式、必填欄位
2. **領域驗證**: 程式碼長度限制、等級選擇、面向選擇
3. **AI 呼叫錯誤**: Gemini API 連線問題、回應解析錯誤
4. **系統錯誤**: 預期之外的例外

#### 錯誤回應格式
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR" | "RATE_LIMIT_EXCEEDED" | "AI_SERVICE_ERROR" | "INTERNAL_SERVER_ERROR",
    "message": "日文錯誤訊息"
  }
}
```

### 5.4 追加端點

**GET `/api/health`**: 健康檢查
**GET `/api/info`**: API 資訊

---

## 6. 領域模型（`app/domain/models.py`）

```python
from dataclasses import dataclass
from typing import List, Optional, Dict

@dataclass
class ReviewRequest:
    code: str
    level: str
    aspects: Dict[str, bool]

@dataclass
class Finding:
    aspect: str
    title: str
    detail: str

@dataclass
class Suggestion:
    title: str
    code: Optional[str] = None

@dataclass
class ReviewResult:
    summary: str
    findings: List[Finding]
    suggestions: List[Suggestion]

@dataclass
class BugfixRequest:
    code: str
    error_message: str

@dataclass
class Issue:
    location: str
    cause: str
    explain: str

@dataclass
class BugfixResult:
    issues: List[Issue]
    fix_steps: List[str]
    fixed_code: str
    prevention_tips: List[str]
```

---

## 7. 邏輯層（`app/services/review_logic.py`）

* 提示詞生成與輸出解析採用**純函式**，以便於測試。

```python
from app.domain.models import (
    ReviewRequest, ReviewResult, Finding, Suggestion,
    BugfixRequest, BugfixResult
)

LEVEL_TEXT = {
    "beginner": "請避免使用專業術語，並親切地進行說明。",
    "intermediate": "請適度使用專業術語，並高效地說明要點。",
    "advanced": "請僅輸出簡潔且精確的指出事項。"
}

def build_review_prompt(req: ReviewRequest) -> str:
    selected = [k for k, v in req.aspects.items() if v]
    aspects_str = ", ".join(selected) if selected else "best_practices"
    return f"""
您是一位資深程式碼審查員。
審查等級: {req.level}（{LEVEL_TEXT.get(req.level, '')}）
面向: {aspects_str}
對象程式碼:
```

{req.code}

```
輸出格式:
1) 整體所見（1〜2 句）
2) 指出事項（含面向的項目符號）
3) 改善建議（如有需要請提供程式碼範例）
"""

def parse_review_output(text: str) -> ReviewResult:
    s = text.strip()
    summary = s.splitlines()[0][:200] if s else "解析結果為空。"
    findings = [
        Finding(aspect="general",
                title=line.strip("-• ").split("：")[0],
                detail=line.strip())
        for line in s.splitlines() if line.strip().startswith(("-", "•"))
    ]
    suggestions: list[Suggestion] = []
    return ReviewResult(summary=summary, findings=findings, suggestions=suggestions)

def build_bugfix_prompt(req: BugfixRequest) -> str:
    return f"""
您是一位經驗豐富的除錯員。請分析以下程式碼與錯誤。
程式碼:
```

{req.code}

```
錯誤訊息:
```

{req.error_message}

```
輸出格式:
1) 識別問題點（項目符號：位置/原因/說明）
2) 修復步驟（逐步進行）
3) 修復後的程式碼（程式碼區塊）
4) 預防措施（項目符號）
"""

def parse_bugfix_output(text: str) -> BugfixResult:
    # MVP 階段簡單地將全文存入 fixed_code（未來強化）
    return BugfixResult(issues=[], fix_steps=[], fixed_code=text, prevention_tips=[])
```

---

## 8. Gemini 客戶端（`app/services/gemini_client.py`）

* 使用官方 SDK（`google-genai`），API 金鑰由 SDK 從環境變數自動取得。
* 為了速度/成本優先，預設設定 **thinking_budget=0**。

```python
import os
from google import genai
from google.genai import types

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

class GeminiClient:
    def __init__(self, model: str | None = None):
        # 簡單實作：刪除不必要的參數
        self.model = model or DEFAULT_MODEL
        if not os.getenv("GEMINI_API_KEY"):
            raise RuntimeError("未設定環境變數 GEMINI_API_KEY。")
        self._client = genai.Client()  # API 金鑰從環境變數自動取得

    def generate(self, prompt: str) -> str:
        # 簡單實作：不使用進階設定，僅使用基本 API
        resp = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return resp.text or ""
```

---

## 9. 應用程式生成（`app/__init__.py`）

```python
from flask import Flask, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

def create_app():
    app = Flask(__name__)

    limiter = Limiter(get_remote_address, app=app, default_limits=["10 per minute"])

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify(error={"code": "RATE_LIMIT", "message": "Too many requests"}), 429

    from .routes_web import web
    from .routes_api import api
    app.register_blueprint(web)
    app.register_blueprint(api, url_prefix="/api")
    return app
```

**實作注意**: Blueprint 名稱為 web/api，Limiter 儲存為 app.limiter。

---

## 10. 畫面路由（`app/routes_web.py`）

```python
from flask import Blueprint, render_template

web_bp = Blueprint("web", __name__)

@web_bp.get("/")
def index():
    return render_template("index.html")

@web_bp.get("/review")
def review_page():
    return render_template("review.html")

@web_bp.get("/bugfix")
def bugfix_page():
    return render_template("bugfix.html")
```

---

## 11. API 路由（`app/routes_api.py`）

**🚨 重要實作注意事項（初級工程師必讀）**

### 匯入策略
API 路由必須使用**絕對匯入**。相對匯入在透過 `run.py` 執行時會導致 `attempted relative import beyond top-level package` 錯誤。

### 回應結構的統一
**必須**: 所有 API 端點回傳統一的回應結構：

**成功時:**
```python
return jsonify({
    'success': True,
    'data': {
        'raw_response': raw_response,
        'review_text': raw_response  # 或 'bugfix_text': raw_response
    },
    'message': '處理已完成。'
}), 200
```

**錯誤時:**
```python
return jsonify({
    'success': False,
    'error': {
        'code': 'ERROR_CODE',
        'message': '錯誤訊息'
    }
}), status_code
```

### 動作確認必備步驟
1. 使用 curl 進行 API 單體測試
2. **重要**: 在瀏覽器進行實際的表單送出測試
3. 確認回應結構（開發者工具的 Network 分頁）

### 實作範例: 正確的回應生成模式

```python
@api.route('/review', methods=['POST'])
def review_code():
    try:
        # 驗證・處理...
        raw_response = gemini_client.generate(prompt)

        # ✅ 正確的統一回應結構
        result_data = {
            'raw_response': raw_response,
            'review_text': raw_response  # 為了相容性
        }

        return create_success_response(
            data=result_data,
            message='程式碼審查已完成。'
        )
    except Exception as e:
        # ✅ 正確的統一錯誤回應
        return create_error_response(
            message='AI 分析服務發生問題。',
            code='AI_SERVICE_ERROR',
            status_code=503
        )
```

**重要**: 使用 `create_success_response()` 與 `create_error_response()` 輔助函式，以保持所有 API 結構統一。

```python
# ✅ 正確：絕對匯入（必須）
from flask import Blueprint, request, jsonify
from app.domain.models import ReviewRequest, BugfixRequest
from app.services.gemini_client import GeminiClient
from app.services.review_logic import (
    build_review_prompt, parse_review_output,
    build_bugfix_prompt, parse_bugfix_output
)

# ❌ 錯誤：相對匯入（導致執行時錯誤）
# from ..domain.models import ReviewRequest, BugfixRequest
# from ..services.gemini_client import GeminiClient

api_bp = Blueprint("api", __name__)

def _json_error(code, message, status=400):
    return jsonify(error={"code": code, "message": message}), status

@api_bp.post("/review")
def review_api():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    level = (data.get("level") or "beginner").strip()
    aspects = data.get("aspects") or {"best_practices": True}

    if not code:
        return _json_error("BAD_REQUEST", "code is required")
    if level not in ("beginner", "intermediate", "advanced"):
        return _json_error("BAD_REQUEST", "level is invalid")

    try:
        req = ReviewRequest(code=code, level=level, aspects=aspects)
        prompt = build_review_prompt(req)
        text = GeminiClient().generate(prompt)
        result = parse_review_output(text)
        return jsonify(
            summary=result.summary,
            findings=[f.__dict__ for f in result.findings],
            suggestions=[s.__dict__ for s in result.suggestions],
        )
    except RuntimeError as e:
        return _json_error("CONFIG_ERROR", str(e), 500)
    except Exception:
        return _json_error("BACKEND_ERROR", "AI backend error", 500)

@api_bp.post("/bugfix")
def bugfix_api():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip()
    msg = (data.get("error_message") or "").strip()

    if not code or not msg:
        return _json_error("BAD_REQUEST", "code and error_message are required")

    try:
        req = BugfixRequest(code=code, error_message=msg)
        prompt = build_bugfix_prompt(req)
        text = GeminiClient().generate(prompt)
        result = parse_bugfix_output(text)
        return jsonify(
            issues=[i.__dict__ for i in result.issues],
            fix_steps=result.fix_steps,
            fixed_code=result.fixed_code,
            prevention_tips=result.prevention_tips,
        )
    except RuntimeError as e:
        return _json_error("CONFIG_ERROR", str(e), 500)
    except Exception:
        return _json_error("BACKEND_ERROR", "AI backend error", 500)
```

---

## 12. 模板骨架

* `base.html`：Bootstrap5 CDN、共通導覽、容器、讀取 `main.js`
* `index.html`：中央卡片＋2 個按鈕（「程式碼審查」「錯誤診斷」）
* `review.html`：
  * `textarea[name="code"]`
  * 等級（單選：beginner/intermediate/advanced）
  * 面向（開關：security/performance/readability/maintainability/best_practices）
  * 「執行審查」→ `fetch` 至 `/api/review`
  * 結果卡片：summary / findings / suggestions
* `bugfix.html`：
  * 左：`textarea[name="code"]`、`textarea[name="symptoms"]` + 選填輸入欄位
  * 右：初始訊息→結果卡片
  * 「開始診斷」→ `fetch` 至 `/api/bugfix`

**🚨 重要: 模板實作的統一模式（初級工程師必讀）**

所有頁面必須使用以下統一模式：

1. **JavaScript 整合**: 在 `{% block scripts %}` 內實作專用處理
2. **API 呼叫**: `postJSON('/api/endpoint', requestData)` 模式
3. **回應處理**: 透過 `result.data?.raw_response` 存取嵌套結構
4. **狀態管理**: `hideAllStates()` → `showLoading()` → `showResult()` 流程
5. **錯誤處理**: 透過 `showError()` 顯示錯誤

**❌ 錯誤模式**: 虛擬回應、`simulateApiCall()`、放置階段性實作不管
**✅ 正確模式**: 實際 API 整合、統一的回應處理、完整的實作

---

## 13. 前端 JS（`static/js/main.js`）要點

**🚨 重要: 前端實作模式（初級工程師必讀）**

### 基本結構
* 使用 `postJSON(url, body)` 輔助函式進行 `fetch` POST
* 發送時顯示載入中（遮罩＋旋轉圖示）
* 成功時：建構結果卡片並替換
* 失敗時：透過 `alert-danger` 顯示 `error.message`
* 基本上使用 **innerText** 而非 innerHTML 以避免 XSS（程式碼區塊使用 `textContent`）。

### ⚠️ API 回應處理的正確模式

**❌ 錯誤實作:**
```javascript
// 直接存取 API 成功回應（這將無法運作）
const reviewText = result.raw_response || '錯誤';

// 直接存取 API 失敗回應（這將無法運作）
const errorMessage = result.message || '錯誤';
```

**✅ 正確實作:**
```javascript
// API 成功回應: 存取嵌套的 data 結構
const reviewText = result.data?.raw_response || result.data?.review_text || '無法取得結果。';

// API 失敗回應: 存取嵌套的 error 結構
const errorMessage = result.error?.message || result.message || '發生錯誤。';
```

### 動作確認要求
* API 整合後務必在瀏覽器進行實際動作確認
* 僅使用 curl 確認 API 動作是不夠的（需要確認回應結構）
* 測試錯誤案例：驗證錯誤、AI 服務錯誤、網路錯誤

### ⚠️ 階段性實作中的重要注意事項

**問題案例**: 錯誤診斷頁面發生「無法取得錯誤診斷結果」錯誤

**原因**: 階段性實作中的預留程式碼殘留，實際 API 整合未完成

**對策模式**:
1. **徹底完成實作**: 務必刪除虛擬回應或 `simulateApiCall()` 等臨時程式碼
2. **統一的 API 整合**: 所有頁面使用相同的回應處理模式
3. **階段完成確認**: 每個階段完成時進行全功能動作確認
4. **殘留程式碼檢查**: 確認是否有被註解掉的 API 呼叫

**實作完成判定基準**:
- ✅ 已實作實際的 API 呼叫（`postJSON('/api/endpoint', data)`）
- ✅ 回應處理已統一（`result.data?.raw_response`）
- ✅ 預留程式碼已完全刪除
- ✅ 已在瀏覽器完成端對端 (E2E) 動作確認

---

## 14. 驗證/安全性

* 伺服器端必填檢查（空字串、等級值）
* 輸入長度上限（例如：程式碼與錯誤訊息各約 20,000 字）
* 顯示時進行轉義（Jinja 預設轉義，JS 使用 textContent）
* API 金鑰僅在伺服器端使用（不外洩給客戶端）

---

## 15. 速率限制

* `/api/*` 整體每分鐘 10 次
* 429 時回傳 `{ "error": { "code": "RATE_LIMIT", "message": "Too many requests" } }`

---

## 16. 測試（TDD 步驟與範例）

### 進行方式

1. 畫面路由存在測試（GET 200）
2. API 4xx 類（驗證）測試
3. 邏輯單體測試（提示詞生成/解析）
4. GeminiClient 前提測試（未設定 API 金鑰→例外）
5. API 整合測試（模擬 GeminiClient.generate）

### tests/conftest.py

```python
import pytest
from app import create_app

@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True)
    return app

@pytest.fixture
def client(app):
    return app.test_client()
```

### tests/test_routes_web.py

```python
def test_pages_exist(client):
    for path in ("/", "/review", "/bugfix"):
        res = client.get(path)
        assert res.status_code == 200
```

### tests/test_routes_api.py

```python
def test_review_bad_request(client):
    res = client.post("/api/review", json={})
    assert res.status_code == 400
    assert res.get_json()["error"]["code"] == "BAD_REQUEST"

def test_review_ok_with_mock(client, monkeypatch):
    from app.services.gemini_client import GeminiClient
    monkeypatch.setenv("GEMINI_API_KEY", "x")  # 需要金鑰
    def fake_generate(self, prompt):
        return "所見\n- 指出 A\n- 指出 B\n"
    monkeypatch.setattr(GeminiClient, "generate", fake_generate)

    payload = {"code": "print('hi')", "level": "beginner", "aspects": {"best_practices": True}}
    res = client.post("/api/review", json=payload)
    data = res.get_json()
    assert res.status_code == 200
    assert data["summary"].startswith("所見")
    assert len(data["findings"]) >= 2
```

### tests/test_review_logic.py

```python
from app.domain.models import ReviewRequest, BugfixRequest
from app.services.review_logic import (
    build_review_prompt, parse_review_output,
    build_bugfix_prompt, parse_bugfix_output
)

def test_build_review_prompt_contains_level_aspects():
    req = ReviewRequest(code="x=1", level="beginner", aspects={"best_practices": True})
    p = build_review_prompt(req)
    assert "beginner" in p and "best_practices" in p and "x=1" in p

def test_parse_review_output_bullets():
    text = "所見\n- 關於 A\n- 關於 B\n"
    r = parse_review_output(text)
    assert r.summary.startswith("所見")
    assert len(r.findings) == 2

def test_build_bugfix_prompt_contains_error():
    b = BugfixRequest(code="x", error_message="TypeError")
    p = build_bugfix_prompt(b)
    assert "TypeError" in p

def test_parse_bugfix_output_simple():
    t = "fixed code"
    r = parse_bugfix_output(t)
    assert "fixed" in r.fixed_code
```

### tests/test_gemini_client.py

```python
import pytest
from app.services.gemini_client import GeminiClient

def test_gemini_client_requires_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        GeminiClient()
```

---

## 17. 設定/啟動

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# 開啟 .env 並設定 GEMINI_API_KEY= <取得的金鑰>

pytest -q
python run.py
```

`run.py`

```python
from app import create_app
app = create_app()
if __name__ == "__main__":
    app.run(debug=True)
```

---

## 18. 編碼規範（要點）

* 函式採單一職責（分離 HTTP、提示詞生成、解析、外部呼叫）
* 變數/函式使用蛇形命名法 (snake_case)，類別使用帕斯卡命名法 (PascalCase)
* 註解以「為什麼」為中心（「做什麼」應在程式碼中明確表達）
