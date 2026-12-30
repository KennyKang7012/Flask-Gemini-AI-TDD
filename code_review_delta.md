# 增量程式碼審查報告（Code Review Delta）

- **專案**：`Flask-Gemini-AI-TDD`
- **基線報告**：`code_review_report.md`（共 18 項：4 High / 9 Medium / 5 Low）
- **審查範圍**：三批次修復提交
  - `fix/review-highs`：`126a080`（附註：`72727ef` 為報告與 handoff 文件提交，位於 `126a080` 之後，故本次同步檢視 `126a080` 與 `72727ef..HEAD` 的 `5c07f4d`、`7bfe03b`、`80c0b73`，以完整涵蓋三批次）
  - `fix/review-mediums`：`5c07f4d`、`7bfe03b`
  - `fix/review-smalls`：`80c0b73`（`HEAD`）
- **審查模式**：唯讀審查（未修改專案既有檔案；未執行 `check_api.py` 以避免消耗真實配額）
- **自動化基線驗證**：
  - `pytest`：**58 passed / 0 failed**（+26 tests）
  - `flake8`（`app tests run.py check_models.py check_api.py`）：**0 errors / 0 warnings**
  - `coverage`（`app/`）：**94%**（268 statements，17 missed）
  - 環境汙染測試（`GEMINI_MODEL=env-override-model pytest tests/test_gemini_client.py`）：**1 failed**（見重點 2）

---

## 總體結論

三批次修復整體品質良好，原 4 項 High 風險（C-1、C-2、A-1、S-1）與主要安全／驗證缺陷（C-3、C-4、C-5、C-6/S-2、S-3、S-4、S-5）均已有效落地且未造成主流程回歸。惟本次增量審查發現 **2 項 Medium 邊界缺陷**（皆位於 `gemini_client` 單例／測試隔離）與 **數項 Low 細節／殘留問題**（`check_api.py` 假陽性與多餘請求、部分錯誤路徑未覆蓋等），建議收尾補強。

---

## 一、各項修復逐項核對

| 編號 | 修復項目 | 位置 | 判定 | 摘要與殘留觀察 |
| :---: | --- | --- | :---: | --- |
| **C-1** | `shared_limit` 跨端點限流 | `app/routes_api.py#L31` | ✅ 通過 | 改用 `limiter.shared_limit("10 per minute", scope="api")`，4 端點輪流 ×6 測試具鑑別力；畫面路由不受影響。 |
| **C-2** | 非物件 JSON 防護 | `app/routes_api.py#L51-L59` | ✅ 通過 | `not isinstance(data, dict)` 統一回 `400 VALIDATION_ERROR`。極小瑕疵：錯誤訊息固定為「須為 application/json」，傳入合法 JSON 陣列 `[]` 時語意略不精確。 |
| **A-1** | `/api/*` JSON 契約 | `app/__init__.py#L61-L97` | ✅ 通過 | `HTTPException`（404/405/413）與 `500` 在 `/api/*` 一律回 JSON，畫面維持 HTML（實測 `TESTING=False` 時 `/api/boom` 正確回 `500 JSON`）。微項：`GET /api`（無尾斜線）回 HTML 404；`handle_500`（`#L84-L96`）尚無單元測試覆蓋。 |
| **S-1** | `run.py` 除錯模式 | `run.py#L10` | ✅ 通過 | 預設關閉 `debug`，由 `FLASK_DEBUG=1` 控制並顯式綁定 `127.0.0.1`。 |
| **C-3** | `/api/bugfix` 必填與標籤 | `app/routes_api.py#L208-L241` | ✅ 通過 | 嚴格驗證 `symptoms` 或 `error_message` 至少一項，並以中英雙語標籤組裝。微項：長度上限檢查 `len(composed) > 20000` 計入標籤字數，剛好 20,000 字的 `error_message` 會因標籤超出 22 字而被拒。 |
| **C-4** | `/api/review` `level` 驗證 | `app/routes_api.py#L152-L163` | ✅ 通過 | 區分未提供（預設 `beginner`）與無效值（數字/布林/空字串回 400）；前後空白自動 `strip`。 |
| **C-6 / S-2** | 例外分流、日誌與通用訊息 | `app/routes_api.py#L78-L105`, `gemini_client.py#L22-L23` | ✅ 通過 | 獨立 `GeminiConfigError(RuntimeError)` 拆分設定錯誤（500）與 SDK 錯誤（503），皆有 `logger.error/exception`，對外訊息不再洩漏 `GEMINI_API_KEY`。微項：`/api/bugfix` 的 500/503 分支（`#L246-L251`）與客戶端非設定初始化失敗（`#L89-L91`）仍未覆蓋。 |
| **C-5** | `get_default_model()` 動態化 | `app/services/gemini_client.py#L26-L28`, `routes_api.py#L121` | ⚠️ 條件通過 | 執行期動態讀取 `GEMINI_MODEL` 且空白回落預設值正確；但因 `test_gemini_client.py` 未套用環境隔離，新增了對外部 `GEMINI_MODEL` 敏感的測試失敗風險（見重點 2）。 |
| **S-3** | `aspects` 白名單與圍欄加長 | `app/routes_api.py#L165-L178`, `review_logic.py#L26-L46` | ✅ 通過 | 白名單與 `review.html` 一致，阻擋非字串與未定義面向，空陣列 `[]` 仍正常回落 `best_practices`；圍欄邏輯詳見重點 3。 |
| **S-4** | `MAX_CONTENT_LENGTH` | `app/__init__.py#L27` | ✅ 通過 | 設為 `1 MB`，超額由 Werkzeug 提前阻斷並透過 `HTTPException` 處理器回 `413 PAYLOAD_TOO_LARGE` JSON。 |
| **C-8** | 前端防連點與 `fetch` 逾時 | `app/static/js/main.js#L59-L80`, `#L152-L170`, `#L197-L215` | ✅ 通過 | 送出時 `btn.disabled = true` 並於 `finally` 還原；`AbortController` 120 秒逾時（高於後端 60 秒 timeout，對齊良好）。殘留微項：原 C-8 第 3/4 子項（`res.ok` 但空 JSON / `success: false` 檢查、導覽列對比度 `navbar-dark`）未納入本次修復。 |
| **C-9** | `check_api.py` 斷言與結束碼 | `check_api.py` | ⚠️ 有微缺陷 | 已加入 `check()` 與失敗時 `sys.exit(1)`；但存在 3 項小問題（見「新發現與殘留問題」L-1）。 |
| **C-10** | `GeminiClient` 單例／timeout／3.9 相容 | `app/services/gemini_client.py` | ⚠️ 有邊界風險 | `from __future__ import annotations` 與 `HttpOptions(timeout=60000)`（已確認 `google-genai==3.12.0` 單位確為毫秒）皆正確；但模組級 `_client` 單例存在金鑰變更失效與測試隔離邊界問題（見重點 2）。 |
| **S-5** | CDN SRI 與安全回應標頭 | `app/templates/base.html`, `app/__init__.py#L44-L59` | ✅ 通過 | 兩組 Bootstrap 5.3.3 `sha384` SRI 與官方 jsDelivr 完全一致且皆含 `crossorigin="anonymous"`；安全標頭與 CSP 不會擋掉正常功能（見重點 4）。 |

---

## 二、重點專項檢視

### 重點 2：`gemini_client` 單例與測試隔離的邊界

1. **[Medium] 單例永久綁定首次初始化的 `GEMINI_API_KEY`，金鑰變更與跨測試隔離皆有盲區**
   - **位置**：`app/services/gemini_client.py#L19, #L31-L38, #L43-L50`、`tests/conftest.py#L9-L17`
   - **實測驗證**：
     ```
     Singleton key-A -> key-B: key-A -> key-A same_obj: True
     ```
   - **問題成因**：
     - `_get_client()` 僅以 `if _client is None:` 決定是否建立 `genai.Client`，未以金鑰為鍵（或於金鑰異動時重建），也沒有 `reset_client()` 機制；`tests/conftest.py` 亦未在每個測試間重置 `_client`。
     - **執行期影響**：若行程內輪替或晚載入 `GEMINI_API_KEY`，既有單例仍持續使用舊金鑰。
     - **測試隔離風險**：`tests/conftest.py` 的 `app` fixture **非 `autouse=True`**。只要某個不使用 `app` fixture 的單元測試（如 `test_gemini_client.py`）先在含有真實 `GEMINI_API_KEY` 的環境中呼叫 `GeminiClient()`，真實金鑰會鎖死在模組級 `_client` 中，後續即便是使用 `conftest.py`（`GEMINI_API_KEY="test-key"`）的測試，若漏 mock 也會沿用綁定真實金鑰的單例。
     - **併發微項**：Flask 開發伺服器預設 `threaded=True`，`_get_client()` 首次初始化未加 `threading.Lock`（低風險競態）。
   - **建議**：
     - 將 `_client` 改為依金鑰快取（如記錄 `_client_key`，當 `api_key != _client_key` 時重建並加 `threading.Lock`），並顯式傳入 `api_key=api_key`（避免 `GOOGLE_API_KEY` 隱性干擾）。
     - 在 `tests/conftest.py` 提供 `autouse=True` fixture，統一隔離 `GEMINI_API_KEY` / `GEMINI_MODEL` 並重置 `gemini_client._client`（與 `_client_key`）；同時在 `test_gemini_client.py` mock `genai.Client` 建構子。

2. **[Medium] `test_gemini_client.py` 未受 `conftest.py` 隔離，外部設定 `GEMINI_MODEL` 時單元測試失敗**
   - **位置**：`tests/test_gemini_client.py#L94-L105`、`tests/conftest.py#L8-L13`
   - **實測驗證**：
     執行 `$env:GEMINI_MODEL="env-override-model"; pytest tests/test_gemini_client.py` → **`test_generate_passes_model_and_prompt` FAIL**（`AssertionError: assert 'env-override-model' == 'gemini-3.5-flash-lite'`）。
   - **問題成因**：C-5 讓 `GeminiClient()` 動態讀取 `GEMINI_MODEL`，但 `test_generate_passes_model_and_prompt` 既未用 `app` fixture，也未 `monkeypatch.delenv("GEMINI_MODEL", raising=False)`，因此直接受宿主管控環境變數汙染。
   - **建議**：同上，於 `tests/conftest.py` 建立 `autouse=True` 環境隔離 fixture（或在該測試中顯式 `delenv("GEMINI_MODEL", raising=False)`）。

---

### 重點 3：`review_logic.py` 圍欄邏輯（`_fence`）

- **位置**：`app/services/review_logic.py#L35-L46, #L52-L63, #L84-L100`
- **正向評估**：
  - `_fence(text)` 正確計算輸入中最長連續反引號長度 `longest`，回傳 `` "`" * max(3, longest + 1) ``；一般輸入維持 3 反引號，含 3 個以上反引號時嚴格加長，防止提早閉合 Markdown 程式碼區塊。
  - `build_review_prompt` 與 `build_bugfix_prompt` 在 `{fence}` 與內容之間保留空行（`{fence}\n\n{req.code}\n\n{fence}`），確保即使 `req.code` 開頭或結尾即為反引號，也不會與圍欄相連造成解析歧義。
  - `build_bugfix_prompt` 對 `code` 與 `error_message` 各自獨立計算圍欄；且 CommonMark 規範中反引號圍欄無法被波浪號 `~~~` 關閉，無 `~~~` 逃逸問題。
  - 對 `None` 與空字串皆安全處理（`text or ""`）。
- **邊界與限制（Low / 資訊性）**：
  1. **Token 放大邊界**：若輸入為 20,000 個連續反引號（合法通過 `MAX_INPUT_CHARS`），`_fence` 會產生長度 20,001 的開／閉圍欄，使單段 Prompt 放大至 ~60,000 字（3×）；`/api/bugfix` 雙欄位合計最多約 ~120,000 字。雖有上界，若希望更節省 Token，可僅統計「位於行首（含最多 3 個前導空白）」的反引號序列，或在業務上幾乎無害可維持現狀。
  2. **語意層 Prompt Injection**：動態圍欄僅防護語法層區塊逃逸；若日後強化安全性，可搭配 Gemini `system_instruction` 將指令與不可信資料分離，並明確指示模型忽略程式碼區塊內的任何指令。

---

### 重點 4：CSP 設定是否會擋掉正常功能

- **目前設定**（`app/__init__.py#L50-L58`）：
  ```
  default-src 'self';
  style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net;
  script-src 'self' https://cdn.jsdelivr.net;
  img-src 'self' data:;
  connect-src 'self'
  ```
- **逐項相容性檢核（全模板 `base/index/review/bugfix.html` + `style.css` + `main.js` + Bootstrap 5.3.3）**：
  - ✅ **外部樣式與腳本**：Bootstrap 5.3.3 CSS/JS 來自 `https://cdn.jsdelivr.net`，符合 `style-src` / `script-src`。
  - ✅ **本地樣式與腳本**：`style.css`、`main.js`（`defer`）符合 `'self'`；所有模板皆無 inline `<script>` 或 `onclick=` 等內聯事件屬性。
  - ✅ **Bootstrap SVG 圖示與開關**：Bootstrap 5.3.3 的 `.navbar-toggler-icon`、`.form-switch .form-check-input`（`review.html` 審查面向開關）、radio checked 樣式皆以 `background-image: url("data:image/svg+xml,...")` 實作，受 `img-src 'self' data:` 允許，不會被阻擋。
  - ✅ **Bootstrap Collapse 動畫**：行動版導覽列展開／收合會操作內聯樣式，受 `style-src ... 'unsafe-inline'` 允許。
  - ✅ **API 請求**：`main.js` 僅對同源 `/api/review`、`/api/bugfix` 執行 `fetch()`，受 `connect-src 'self'` 允許。
  - ✅ **字型**：僅使用系統字型堆疊，無外部字型請求。
- **結論**：**不會擋掉任何正常使用者功能。**
- **兩個小提醒（Low / 建議）**：
  1. **開發除錯頁提醒**：當以 `FLASK_DEBUG=1` 啟動並觸發未處理例外時，Werkzeug 互動式除錯頁含 inline `<script>`，會被此 CSP 阻擋（屬開發期現象，不影響正式安全與正常流程）。
  2. **可選強化指令**：`frame-ancestors`、`base-uri`、`form-action` 不會繼承 `default-src`，建議視需要補上 `frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'`。

---

## 三、本次新發現與殘留問題清單

| 嚴重度 | 編號 | 問題摘要 | 位置 | 建議處置 |
| :---: | :---: | --- | --- | --- |
| **Medium** | **D-1** | `gemini_client._client` 單例未隨 `GEMINI_API_KEY` 變更重建，且測試間未重置，存在跨測試金鑰汙染與輪替失效風險 | `app/services/gemini_client.py#L31-L38`, `tests/conftest.py` | 依金鑰快取或異動時重建（加 `Lock`），並於 `conftest.py` 以 `autouse=True` fixture 重置單例。 |
| **Medium** | **D-2** | `test_gemini_client.py` 未受環境隔離保護，宿環境設有 `GEMINI_MODEL` 時 `test_generate_passes_model_and_prompt` 直接失敗 | `tests/test_gemini_client.py#L94-L105`, `tests/conftest.py` | 將 `conftest.py` 的測試環境隔離改為 `autouse=True` fixture，避免任何單元測試受外部環境影響。 |
| **Low** | **D-3** | `check_api.py` 三項小瑕疵：(1) `status != 200` 時 `review_text == raw_response` 為 `None == None` 誤報 `[PASS]`（`#L101-L104`, `#L124-L127`）；(2) 第 6 節連續打 12 次 `/api/health` 僅查 `429 in statuses`，仍無法鑑別共享 vs 單端點限流（`#L132-L138`）；(3) `#L105` 與 `#L128` 兩次多餘且未驗證的 `/api/health` 呼叫會白耗 2 次共享額度 | `check_api.py#L101-L141` | 別名檢查補上 `status == 200 and bool(raw)`；移除兩處多餘請求；第 6 節改以跨端點輪流或檢查觸發 429 前次數 `< 10`。 |
| **Low** | **D-4** | 既有覆蓋與微邊界殘留：`app/__init__.py#L84-L96`（`/api/*` 500 JSON handler）、`routes_api.py#L246-L251`（`/api/bugfix` 500/503）尚無測試；`GET /api`（無尾斜線）回 HTML 404；`handoff.md#L228, L250, L257, L260` 尚有未同步更新的舊敘述 | `app/__init__.py`, `tests/test_routes_api.py`, `handoff.md` | 補齊 500 JSON 與 bugfix 錯誤路徑測試，並同步清理 `handoff.md` 過期項目。 |
