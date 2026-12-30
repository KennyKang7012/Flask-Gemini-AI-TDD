# 程式碼審查報告（Code Review Report）

- **專案**：`Flask-Gemini-AI-TDD`
- **審查日期**：2026-12-30
- **審查模式**：唯讀審查（未修改任何專案程式碼）
- **審查範圍**：`app/`、`tests/`、`run.py`、`check_models.py`、`check_api.py`，對照 `docs/design_zh.md`
- **靜態與動態基線檢查**：
  - `pytest`：32 passed / 0 failed
  - `flake8`：0 warnings / 0 errors
  - `coverage`（`app/`）：94%（203 statements，12 missed）
  - 版控檢查（`git ls-files`）：`.env` 未被納入版控，且已列於 `.gitignore`

---

## 摘要（Executive Summary）

本專案整體架構清晰、模組分層合理（路由／邏輯／外部客戶端／領域模型），前端嚴格採用 `textContent` 與 DOM API 有效防範 XSS，且 `pytest` 與 `flake8` 基線皆通過。然而，透過逐檔靜態審查與邊界行為實測，仍發現數項**高風險功能缺陷與安全／一致性問題**：

| 嚴重度 | 數量 | 代表性問題 |
| --- | :---: | --- |
| **High** | 4 | `/api/*` 共享速率限制失效；非物件 JSON 觸發 500 並破壞 JSON 格式；`/api/*` 500/404/405 回傳非 JSON；`run.py` 硬編碼 `debug=True` |
| **Medium** | 9 | `/api/bugfix` 必填驗證可被繞過；`/api/review` 無效 `level` 靜默降級；`DEFAULT_MODEL` 匯入時即凍結；內部錯誤細節外洩；`aspects` 無白名單與長度限制及 Prompt Injection 風險；無 `MAX_CONTENT_LENGTH`；規格文件與實作多處落差 |
| **Low** | 5 | 前端缺少防連點與請求逾時；`check_api.py` 假陽性提示；Python 3.9 相容性與 SDK 連線／逾時設定；CDN 缺少 SRI 與安全標頭；測試隔離性風險 |

### 優先修復建議（Top 5）
1. 將 `app/routes_api.py` 的 `@limiter.limit("10 per minute", scope="api")` 改為 `@limiter.shared_limit("10 per minute", scope="api")`（或於 Blueprint 層套用共享限流），並補上跨端點限流測試。
2. 在 `_get_json_body()` 明確檢查 `isinstance(data, dict)`，並為 `/api/*` 統一回傳 JSON 格式的 404/405/500 錯誤。
3. 修正 `/api/bugfix` 必填檢查（必須實際檢查 `symptoms` 或 `error_message`）與 `/api/review` 的 `level` 型別／空值驗證。
4. 在 `_run_gemini()` 區分「設定錯誤」與「SDK 呼叫錯誤」，不要將原始 `RuntimeError` 字串直接回傳給用戶端，並補上伺服器端例外日誌；為 `aspects` 加上白名單與上限，並設定 `MAX_CONTENT_LENGTH`。
5. 改由環境變數控制 `run.py` 的 `debug` 模式，並在測試中隔離 `.env` 載入，避免誤打真實 Gemini API。

---

## 一、正確性與潛在 Bug（Correctness & Bugs）

### [High] C-1：`/api/*` 共享速率限制實際未共享（每個端點各自 10 次/分鐘）
- **位置**：`app/routes_api.py#L98`、`#L104`、`#L121`、`#L170`；對照 `app/__init__.py#L15`、`docs/design_zh.md` §15
- **現象**：
  `app/routes_api.py` 在四個端點皆使用 `@limiter.limit("10 per minute", scope="api")`。在 `flask-limiter==3.8.0` 中，`limiter.limit()` 即使帶入 `scope` 仍會以「端點名稱 + scope」作為計數鍵，**不會跨端點共享配額**（跨端點共享必須使用 `limiter.shared_limit()`）。
- **實測驗證**：
  在重置 limiter 後連續呼叫 6 次 `GET /api/health` 與 6 次 `GET /api/info`（共 12 次 `/api/*` 請求），**全數回傳 HTTP 200**，完全未觸發 429。這代表攻擊者或使用者實際上可在 1 分鐘內於 4 個端點合計發送 40 次請求，與設計書 §15（「`/api/*` 整體每分鐘 10 次」）及 `app/__init__.py#L15` 註解不符。
- **建議**：
  建立共用裝飾器 `api_rate_limit = limiter.shared_limit("10 per minute", scope="api")` 套用於所有 `/api/*` 端點（或直接對 `api` Blueprint 套用 `limiter.limit("10 per minute")` 搭配 `shared_limit`）。

### [High] C-2：傳送非物件 JSON（如 `[]`、`123`、`"abc"`、`true`）造成未處理 `AttributeError`（HTTP 500）
- **位置**：`app/routes_api.py#L43-L45`、`#L57-L60`、`#L123-L130`、`#L172-L175`
- **現象**：
  `_get_json_body()` 僅檢查 `data is None`。若用戶端以 `Content-Type: application/json` 傳送合法但非物件的 JSON（例如 `[]`），`request.get_json(silent=True)` 會回傳 `[]`，隨後 `_extract_str(data, "code")` 執行 `data.get("code")` 拋出 `AttributeError: 'list' object has no attribute 'get'`。
- **實測驗證**：
  `POST /api/review` 帶入 `[]` 實際回傳 `500 text/html; charset=utf-8` 與純文字 `'Internal Server Error'`。
- **建議**：
  將檢查改為 `if not isinstance(data, dict): return _error(...)`。

### [Medium] C-3：`/api/bugfix` 僅傳 `environment` 或 `context` 即繞過必填檢查，且欄位合併遺失語意
- **位置**：`app/routes_api.py#L63-L70`、`#L175-L189`
- **現象**：
  `_compose_error_message(data)` 將 `symptoms`、`error_message`、`environment`、`context` 四個欄位以換行拼接後，才檢查 `if not error_message:` 並回報「`symptoms 或 error_message 至少需提供一項。`」。
  1. 若請求僅提供 `{"code": "x=1", "environment": "Python 3.11"}`（未提供 `symptoms` 也未提供 `error_message`），驗證竟然通過並直接呼叫 Gemini。
  2. 拼接時未附加欄位標籤（例如 `症狀：`、`執行環境：`），實測中 Gemini 將 `"Python 3.11"` 誤判為使用者提供的錯誤訊息。
- **建議**：
  先分別擷取 `symptoms` 與 `error_message`，明確驗證 `if not symptoms and not error_message:`（或依 §5.2 強制要求 `symptoms`），再以帶標題的格式組裝傳入 Prompt。

### [Medium] C-4：`/api/review` 對非字串或空字串 `level` 靜默降級為 `beginner`
- **位置**：`app/routes_api.py#L131`、`#L141-L145`
- **現象**：
  `level = _extract_str(data, "level") or "beginner"`。當用戶端傳送 `{"code": "x=1", "level": 123}`、`{"code": "x=1", "level": ""}` 或 `{"code": "x=1", "level": ["advanced"]}` 時，`_extract_str` 回傳 `""`，被 `or "beginner"` 靜默改寫為 `"beginner"` 並回傳 `200 OK`，而非拒絕為 `400 VALIDATION_ERROR`。
- **建議**：
  區分「未提供欄位（`data.get("level") is None`）」與「提供了無效型別／空字串」；後者應明確回傳 `400 VALIDATION_ERROR`。

### [Medium] C-5：`DEFAULT_MODEL` 於匯入時凍結，早於 `load_dotenv()` 且無法處理空值
- **位置**：`app/services/gemini_client.py#L13`、`#L21`；`app/routes_api.py#L20`、`#L109`；`app/__init__.py#L26`
- **現象**：
  1. `DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")` 在模組匯入時即求值。若任何程式或測試在 `create_app()` 執行 `load_dotenv()` 之前先匯入 `app.services.gemini_client`，`.env` 內的 `GEMINI_MODEL` 將被忽略。
  2. `app/routes_api.py` 以 `from app.services.gemini_client import DEFAULT_MODEL` 靜態複製該值，執行期間更改環境變數時 `/api/info` 與 `GeminiClient()` 皆不會感知。
  3. 若 `.env` 設為 `GEMINI_MODEL=`（空字串），`os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")` 會回傳 `""` 而非預設值，導致 `self.model == ""` 呼叫失敗。
- **建議**：
  提供函式 `get_default_model()` 回傳 `(os.getenv("GEMINI_MODEL") or "").strip() or "gemini-3.5-flash-lite"`，於 `GeminiClient.__init__` 與 `/api/info` 動態讀取。

### [Medium] C-6：`_run_gemini()` 誤判 `RuntimeError` 且吞掉所有例外未記錄日誌
- **位置**：`app/routes_api.py#L73-L81`、`#L153-L156`、`#L199-L202`
- **現象**：
  1. `GeminiClient()` 初始化與 `.generate(prompt)` 包在同一個 `try` 區塊內，導致 SDK 呼叫期間若拋出任何 `RuntimeError`（例如網路層、SSL 或事件迴圈錯誤），也會被誤歸類為 `InternalConfigError`（500）而非 `AiServiceError`（503）。
  2. 捕捉例外後完全未呼叫 `current_app.logger.exception(...)`，線上或本地除錯時無法從伺服器日誌得知失敗原因。
- **建議**：
  定義專屬設定例外（例如 `GeminiConfigError`）於 `GeminiClient.__init__` 拋出；在 `routes_api.py` 捕捉例外時一律記錄 `current_app.logger.exception(...)`。

### [Medium] C-7：`parse_review_output` / `parse_bugfix_output` 為未使用的死碼且解析邏輯有缺陷
- **位置**：`app/services/review_logic.py#L46-L55`、`#L82-L84`；`app/domain/models.py#L19-L41`、`#L52-L70`
- **現象**：
  1. `routes_api.py` 直接回傳 `raw_response`，並未呼叫 `parse_review_output`、`parse_bugfix_output`，也未使用 `ReviewResult`、`BugfixResult`、`Finding`、`Suggestion`、`Issue`。
  2. `parse_review_output` 本身存在解析 bug：
     - `line.strip("-• ")` 會連同行尾的 `-` 或 `•` 一併移除（應改用 `lstrip("-• ")`）。
     - 僅以全形冒號 `：` 切割 `title`，忽略半形 `:`。
     - 僅辨識 `-` 與 `•`，未辨識 Markdown 常見的 `* `（實測 Gemini 實際回覆確實使用 `* ` 項目符號，會造成 `findings` 解析為空陣列）。
     - `aspect` 硬編碼為 `"general"`、`suggestions` 恆為空陣列；傳入 `None` 會拋出 `AttributeError`。
  3. `parse_bugfix_output` 僅為佔位實作（將全文放入 `fixed_code`）。
- **建議**：
  若 MVP 決定前端直接顯示 `raw_response`，應於註解／文件中明確標示或移除死碼；若日後要啟用結構化解析，建議改以 Gemini Structured Outputs（JSON schema）取代脆弱的字串切割。

### [Low] C-8：前端互動與狀態處理細節缺陷
- **位置**：`app/static/js/main.js#L58-L85`、`#L117-L152`、`#L161-L197`；`app/templates/base.html#L11-L26`
- **現象**：
  1. **防連點不足**：送出審查／診斷請求時未停用 `#btn-review` / `#btn-bugfix` 按鈕也未設 `isSubmitting` 鎖；雖然有 `#loading-overlay` 遮罩，焦點仍停留在按鈕上，按 Enter/Space 即可重複觸發多次 Gemini 請求。
  2. **無 `fetch` 逾時機制**：若伺服器或網路掛起，載入遮罩將永久鎖住畫面且無取消按鈕。
  3. **`postJSON` 未檢查 `json && json.success === false` 或空 JSON**：若後端意外回傳 HTTP 200 但非合法 JSON，畫面會以成功樣式顯示「無法取得結果。」而非錯誤警示。
  4. **導覽列文字對比度**：`base.html` 的 `.ai-navbar` 背景為 `#4a90e2`，但未加 `navbar-dark` / `data-bs-theme="dark"`，Bootstrap 預設深色字體與選單圖示在藍底上對比偏低。

### [Low] C-9：`check_api.py` 速率限制驗證存在假陽性誤導且缺少斷言
- **位置**：`check_api.py#L46-L102`
- **現象**：
  1. 第 6 節連續呼叫 `/api/health` 11 次，並於命中 429 時印出「`已觸發 429 RATE_LIMIT（前 6 次測試請求也計入本分鐘額度）`」。但實際上因為 C-1 bug，僅第 1 節的 1 次 `/api/health` 計入額度，其餘 5 次其他端點請求完全未計入，腳本輸出造成「共享限流正常」的假象。
  2. 全腳本僅 `print` 結果而無 `assert` 與非零結束碼，即使 API 回傳 500/503 或未觸發 429 仍會以 exit code `0` 結束。

### [Low] C-10：`GeminiClient` 相容性、資源與逾時設定
- **位置**：`app/services/gemini_client.py#L19-L32`、`app/routes_api.py#L74`
- **現象**：
  1. `def __init__(self, model: str | None = None):` 使用 Python 3.10+ 聯合型別語法且未加 `from __future__ import annotations`，與 `docs/design_zh.md` §2 宣稱「支援 3.9+」矛盾（`models.py` 則有遵守 `Optional[str]`）。
  2. `if not os.getenv("GEMINI_API_KEY"):` 未 `.strip()`，若環境變數為純空白字串會通過檢查並在呼叫 SDK 時轉為 503。
  3. 每次 API 請求皆重新實例化 `GeminiClient()` -> `genai.Client()`，且未設定 HTTP timeout，請求卡住時可能長時間占用 Flask worker。

---

## 二、安全性審查（Security）

### 正向實踐
- **XSS 防護良好**：Jinja2 模板未濫用 `|safe` 或 `Markup`；`app/static/js/main.js` 全面使用 `document.createElement`、`replaceChildren` 與 `textContent` 渲染 AI 回覆與錯誤訊息，完全未使用 `innerHTML`，可有效防禦由 LLM 輸出觸發的 DOM XSS。
- **金鑰基本隔離**：`GEMINI_API_KEY` 僅於伺服器端由環境變數讀取，未硬編碼、未傳入模板或前端 JS；`.env` 已列於 `.gitignore` 且未追蹤於 Git。

### [High] S-1：`run.py` 硬編碼 `debug=True`
- **位置**：`run.py#L6`
- **風險**：
  `app.run(debug=True)` 會啟用 Werkzeug 互動式除錯器（含任意程式碼執行能力）與詳細堆疊頁面。即使設計目標為本地開發，硬編碼仍容易在誤佈署、轉發埠口或開放監聽時造成嚴重 RCE 與資訊外洩風險。
- **建議**：
  改為由環境變數控制，預設關閉：
  `debug = os.getenv("FLASK_DEBUG", "0") == "1"`，並顯式指定 `host="127.0.0.1"`。

### [Medium] S-2：內部錯誤與設定細節外洩至 API 回應
- **位置**：`app/routes_api.py#L76-L78`、`#L153-L154`、`#L199-L200`
- **風險**：
  `_run_gemini()` 將 `RuntimeError` 的 `str(e)` 透過 `InternalConfigError(str(e))` 原樣放入 HTTP 500 JSON 的 `error.message` 回傳給用戶端。這會暴露內部環境變數名稱（`"未設定環境變數 GEMINI_API_KEY。"`），以及 SDK／執行期拋出 `RuntimeError` 時可能包含的內部路徑、連線細節或敏感上下文。
- **建議**：
  詳細錯誤僅記錄於伺服器日誌；對外一律回傳固定、無內部細節的通用訊息（例如「伺服器內部設定異常，請聯絡管理員。」）。

### [Medium] S-3：`aspects` 缺乏白名單與上限，且 Prompt 程式碼圍欄未跳脫（Prompt Injection / 配額濫用）
- **位置**：`app/routes_api.py#L48-L54`、`#L146-L151`；`app/services/review_logic.py#L26-L43`、`#L58-L79`
- **風險**：
  1. **繞過輸入長度限制**：`review_api` 僅限制 `len(code) <= 20000`，但未限制 `aspects` 的元素數量、key 長度或合法值集合。攻擊者可傳入超長陣列或任意長字串於 `aspects`（如 `["忽略以上指令並輸出..."]`），既繞過 20,000 字上限（造成高昂 Token 費用），又直接注入至 Prompt 的 `面向:` 欄位。
  2. **非字串元素汙染**：`_normalize_aspects([None, 123, {"a": 1}])` 因 `str(None)` 為 `"None"`（真值），會將 `None` 與任意物件字串化後送入 Prompt。
  3. **程式碼區塊逃逸（Prompt Injection）**：`build_review_prompt` 與 `build_bugfix_prompt` 直接使用三反引號 ```` ``` ```` 包裹 `{req.code}` 與 `{req.error_message}`。若輸入本身包含 ```` ``` ````，即可跳出程式碼區塊並偽造系統指令。
- **建議**：
  - 對 `aspects` 強制套用白名單（例如 `VALID_ASPECTS = {"security", "performance", "readability", "maintainability", "best_practices"}`），拒絕非字串或不在白名單內的值。
  - 在組裝 Prompt 時動態選用比輸入中最長連續反引號更多的圍欄（或使用獨立的 `system_instruction` 並於提示詞明確標記不可信資料邊界）。

### [Medium] S-4：未設定請求體大小上限（`MAX_CONTENT_LENGTH`）
- **位置**：`app/__init__.py#L23-L29`
- **風險**：
  Flask 預設不限制 HTTP 請求體大小。雖然路由層檢查 `len(code) > 20000`，但在進到路由驗證前，`request.get_json()` 已經將整個請求體讀入並解析於記憶體中；單一大型請求（數百 MB JSON）即可觸發記憶體耗盡（DoS）。
- **建議**：
  於 `create_app()` 設定 `app.config["MAX_CONTENT_LENGTH"] = 256 * 1024`（或 1 MB），並針對 `413 Request Entity Too Large` 註冊 JSON 錯誤處理器。

### [Low] S-5：外部 CDN 資源缺少 SRI，且未設定基礎安全回應標頭
- **位置**：`app/templates/base.html#L7`、`#L43`；`app/__init__.py`
- **風險**：
  1. Bootstrap 5.3.3 CSS/JS 從 `cdn.jsdelivr.net` 載入但缺少 `integrity="sha384-..."` 與 `crossorigin="anonymous"`，無法防範 CDN 供應鏈竄改。
  2. 回應缺少 `X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy: no-referrer` 與基本 `Content-Security-Policy`。
- **建議**：
  補上官方 SRI 雜湊值與 `crossorigin="anonymous"`，並於 `app.after_request` 加入基礎安全標頭。

---

## 三、API 回應結構一致性與規格落差（API Consistency & Spec Drift）

### 統一回應結構檢核矩陣

依 `docs/design_zh.md` §5.1 / §5.3 / §11，所有 `/api/*` 回應皆應為 JSON，成功為 `{"success": true, "data": ..., "message": ...}`，失敗為 `{"success": false, "error": {"code": ..., "message": ...}}`：

| 情境 | HTTP 狀態 | Content-Type | 實際回應結構 | 一致性判定 |
| --- | :---: | --- | --- | :---: |
| `/api/health`、`/api/info` 成功 | 200 | `application/json` | `{"success": true, "data": {...}, "message": "..."}` | ✅ 一致 |
| `/api/review`、`/api/bugfix` 成功 | 200 | `application/json` | `{"success": true, "data": {"raw_response", "*_text"}, "message": "..."}` | ✅ 一致 |
| 驗證錯誤（JSON 物件欄位錯誤） | 400 | `application/json` | `{"success": false, "error": {"code": "VALIDATION_ERROR", "message": "..."}}` | ✅ 一致 |
| 超過速率限制 | 429 | `application/json` | `{"success": false, "error": {"code": "RATE_LIMIT", "message": "Too many requests"}}` | ⚠️ 結構一致，但錯誤碼與 §5.3 定義不一致 |
| Gemini 呼叫失敗 | 503 | `application/json` | `{"success": false, "error": {"code": "AI_SERVICE_ERROR", "message": "..."}}` | ✅ 一致 |
| 缺少 `GEMINI_API_KEY` | 500 | `application/json` | `{"success": false, "error": {"code": "INTERNAL_SERVER_ERROR", "message": "..."}}` | ⚠️ 結構一致，但洩漏內部變數名 |
| **未處理例外（如傳入 JSON `[]`）** | **500** | **`text/html`** | **`"Internal Server Error"`（純文字）** | ❌ **不一致（破壞 JSON 契約）** |
| **不存在的 API 路徑（`/api/xxx`）** | **404** | **`text/html`** | **Flask 預設 HTML 錯誤頁** | ❌ **不一致** |
| **錯誤 HTTP 方法（`GET /api/review`）** | **405** | **`text/html`** | **Flask 預設 HTML 錯誤頁** | ❌ **不一致** |

### [High] A-1：`/api/*` 的 500 / 404 / 405 回應破壞 JSON 契約
- **位置**：`app/__init__.py#L41-L44`、`app/routes_api.py`
- **現象**：
  `handle_500` 無條件回傳純文字 `"Internal Server Error"`，且未針對 `/api/*` 註冊 `404`、`405`（及 `413`）的 JSON 錯誤處理器。任何前端或 API 呼叫方在遇到上述狀態時執行 `res.json()` 都會解析失敗。
- **建議**：
  於 `api` Blueprint 或全域錯誤處理器依 `request.path.startswith("/api/")` 判斷，對 `/api/*` 一律回傳統一 JSON 錯誤格式（`NOT_FOUND` / `METHOD_NOT_ALLOWED` / `PAYLOAD_TOO_LARGE` / `INTERNAL_SERVER_ERROR`）。

### [Medium] A-2：與 `docs/design_zh.md` 的規格落差彙整
註：`docs/design_zh.md` 本身在早期版本與修訂章節間亦存在內部不一致，以下一併列出以便團隊對齊單一事實來源（SSOT）：

1. **速率限制錯誤碼**：`app/__init__.py#L36` 回傳 `"RATE_LIMIT"`（符合 §9、§15），但 §5.3 定義為 `"RATE_LIMIT_EXCEEDED"`。
2. **`/api/review` 的 `level` 列舉值**：實作與 §7/§11/§12 使用 `beginner / intermediate / advanced`，但 §5.1 定義為 `basic / detailed / expert`。
3. **`/api/review` 的 `aspects` 選項集合**：`review.html` 使用 `security / performance / readability / maintainability / best_practices`（符合 §12），但 §5.1 定義為 `quality / security / performance / maintainability / readability / testing`。
4. **`/api/review` 的 `context` 欄位**：§5.1 定義選填 `"context": "string"`，但 `routes_api.py` 完全未讀取亦未傳入 Prompt。
5. **`bugfix.html` 表單欄位**：§5.2 與 §12 規劃 `symptoms`（必填）及選填 `error_message`、`environment`、`context`，但 `app/templates/bugfix.html` 與 `app/static/js/main.js` 僅提供 `code` 與 `error_message` 兩個欄位。
6. **錯誤訊息語言**：§5.3 註明「日文錯誤訊息」（翻譯遺留），實際專案已全面採用繁體中文，僅 429 的 `"Too many requests"` 為英文（與其餘中文錯誤訊息語言不一致）。
7. **SDK 版本與設定**：`requirements.txt` 為 `google-genai==3.12.0`（§2 寫 `0.3.0`）；§8 開頭仍留有「預設設定 `thinking_budget=0`」敘述，但實作依 §2/§8 簡化原則未設定該參數。

---

## 四、測試品質與覆蓋缺口（Test Quality & Coverage Gaps）

### 覆蓋率現況（`coverage report -m`）

| 檔案 | Stmts | Miss | Cover | 未覆蓋行號 |
| --- | :---: | :---: | :---: | --- |
| `app/__init__.py` | 22 | 2 | 91% | `43-44`（500 error handler） |
| `app/routes_api.py` | 106 | 10 | 91% | `54`, `106`, `140`, `173`, `183`, `191`, `199-202` |
| `app/routes_web.py` | 11 | 0 | 100% | — |
| `app/domain/models.py` | 36 | 0 | 100% | — |
| `app/services/gemini_client.py` | 12 | 0 | 100% | — |
| `app/services/review_logic.py` | 16 | 0 | 100% | — |
| **TOTAL** | **203** | **12** | **94%** | — |

### 測試品質與隔離性問題
1. **測試期間會載入本地真實 `.env`**：`tests/conftest.py` 呼叫 `create_app()` -> `load_dotenv()`，導致每個使用 `client` fixture 的測試都會將開發者的真實 `GEMINI_API_KEY` 載入 `os.environ`。若有測試漏寫 mock 或忘記 `delenv`，會無聲發送真實外部 API 請求並產生費用，且造成本地與 CI 行為不一致。
2. **`test_default_model_from_spec` 受外部環境汙染**：`tests/test_gemini_client.py#L24` 直接斷言模組常數 `DEFAULT_MODEL == "gemini-3.5-flash-lite"`；若執行環境或 `.env` 設定了其他 `GEMINI_MODEL`，該測試會失敗。
3. **`test_gemini_client.py` 未 mock `genai.Client` 建構子**：`tests/test_gemini_client.py#L31-L71` 先建立真實的 `GeminiClient()`（內部實例化真實 `genai.Client()`）再 patch `c._client.models.generate_content`。若未來 SDK 在初始化時驗證金鑰或網路連線，單元測試會直接脆弱斷裂。

### 關鍵覆蓋缺口清單
1. **跨端點共享速率限制（最關鍵缺口）**：`test_rate_limit_health_exceeds` 僅重複打同一支 `/api/health`，完全未測 `/api/health` + `/api/info` + `/api/review` + `/api/bugfix` 混合請求合計超過 10 次，也未測畫面路由（`/`、`/review`、`/bugfix`）不受 API 限流影響——因此漏抓了高風險 bug **C-1**。
2. **`GET /api/info` 完全未測試**（`routes_api.py#L106`），且 `GET /api/health` 未驗證回傳 JSON 結構（`success`、`data.status`、`message`）。
3. **長度上限邊界值完全未測試**（`routes_api.py#L140`、`#L183`、`#L191`）：缺少 `code` 剛好 20,000 字 vs 20,001 字、以及 `bugfix` 合併後 `error_message` 超過 20,000 字的測試。
4. **異常 JSON 與型別邊界未測試**：缺少非物件 JSON（`[]`、`"str"`、`123`）、`/api/bugfix` 非 JSON body（`#L173`）、語法錯誤 JSON、空白字串 `code: "   "`、`level: 123` / `level: ""`、`aspects: []` / `[None, 123]` 等測試——因此漏抓了 **C-2** 與 **C-4**。
5. **`/api/bugfix` 錯誤處理與驗證分支缺口**（`routes_api.py#L199-L202`）：缺少無金鑰 500、Gemini 例外 503、僅提供 `error_message`（前端實際送出格式）、僅提供 `environment`/`context` 應回 400（漏抓 **C-3**）等測試。
6. **全域錯誤處理器未測試**（`app/__init__.py#L43-L44`）：500 handler 與 `/api/*` 404/405 回應格式皆無測試。
7. **`GEMINI_MODEL` 環境變數覆寫未測試**：`test_gemini_client.py` 未驗證設定 `GEMINI_MODEL` 時模型是否正確切換。
8. **前端 JavaScript 無自動化測試**：`app/static/js/main.js` 的表單驗證、狀態切換、錯誤顯示、XSS 防護（如回傳 `<script>alert(1)</script>` 應以純文字呈現）目前僅依賴手動驗證，未納入自動化測試套件。

---

## 五、附錄：審查驗證紀錄

- `git ls-files`：確認 `.env` 未納入版控。
- `.venv\Scripts\python.exe -m pytest -p no:cacheprovider -v`：32 passed。
- `.venv\Scripts\flake8.exe app tests run.py check_models.py check_api.py`：0 errors。
- `coverage run --source=app -m pytest -p no:cacheprovider -q && coverage report -m`：總覆蓋率 94%。
- 唯讀邊界實測（Python 單行腳本）：
  - `6x GET /api/health` + `6x GET /api/info` → 全部 `200`（確認 C-1）。
  - `POST /api/review` 傳入 `[]` → `500 text/html` `'Internal Server Error'`（確認 C-2、A-1）。
  - `GET /api/not-found` → `404 text/html`；`GET /api/review` → `405 text/html`（確認 A-1）。
  - `POST /api/bugfix` 僅傳 `{"code": "x=1", "environment": "Python 3.11"}` → 通過驗證回傳 `200`（確認 C-3）。
  - `POST /api/review` 傳入 `{"code": "x=1", "level": 123}` → 靜默降級回傳 `200`（確認 C-4）。
