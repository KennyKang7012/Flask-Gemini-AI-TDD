# 開發交接文件（Handoff Guide）

- **專案名稱**：AI 程式碼審查工具（`Flask-Gemini-AI-TDD`）
- **交接日期**：2026-12-30
- **專案定位**：本地執行的自動化程式碼審查與錯誤診斷 Web 應用（Flask + Gemini AI + Bootstrap 5，採 TDD 漸進開發）
- **關聯文件**：
  - 程式碼審查報告：`code_review_report.md`
  - 使用與建置指南：`README.md`
  - 系統設計書：`docs/design_zh.md`
  - 階段實作計畫：`docs/tasks_zh.md`
  - 需求規格書：`docs/requirements_zh.md`

---

## 一、目前實作進度摘要

本專案已依 `docs/tasks_zh.md` 完整走完 **Phase 1–10** 的 MVP 建置與 TDD 測試流程：

| Phase | 主題 | 狀態 | 關鍵產出 / Commit |
| :---: | --- | :---: | --- |
| Phase 1 | 基礎設定與 Flask 最小應用 | ✅ 完成 | `app/__init__.py`、`run.py`、`requirements.txt`、`.env.example`、`.gitignore`（`dfb607b`） |
| Phase 2 | 領域模型（dataclass） | ✅ 完成 | `app/domain/models.py`、`check_models.py`（`d2a0450`） |
| Phase 3 | 邏輯層（提示詞生成與解析） | ✅ 完成 | `app/services/review_logic.py`、`tests/test_review_logic.py`（`bf2159c`） |
| Phase 4 | Gemini 客戶端與 TDD 測試 | ✅ 完成 | 升級模型／SDK（`1a3f262`）、`app/services/gemini_client.py`、`tests/test_gemini_client.py`（`6db2aa3`） |
| Phase 5 | 畫面路由與 Bootstrap 模板 | ✅ 完成 | `app/routes_web.py`、`app/templates/*.html`、`app/static/css/style.css`、`tests/test_routes_web.py`（`2b664f7`） |
| Phase 6 | 前端 JS 與表單整合 | ✅ 完成 | `app/static/js/main.js`（`af95604`） |
| Phase 7 | API 路由與速率限制 | ✅ 完成 | `app/routes_api.py`、`check_api.py`（`3a4a11c`） |
| Phase 8 | API 整合測試 | ✅ 完成 | `tests/conftest.py`、`tests/test_routes_api.py`（`1831c40`） |
| Phase 9 | 品質檢查與安全性／AI 錯誤路徑測試 | ✅ 完成 | `.flake8`、AI 503 錯誤路徑與覆蓋率檢查（`3c6729c`） |
| Phase 10 | 最終整合確認與文件 | ✅ 完成 | `README.md` 建置指南、瀏覽器手動驗證（`9813071`） |

### 品質基線數據（實測確認）
- **自動化測試（`pytest`）**：**61 passed / 0 failed**（`test_gemini_client.py` 11、`test_review_logic.py` 14、`test_routes_api.py` 31、`test_routes_web.py` 5）。
- **測試覆蓋率（`coverage` on `app/`）**：**95%**（280 statements，13 missed，高於設計要求之 80% 門檻）。
- **程式碼風格（`flake8`）**：**0 errors / 0 warnings**（`max-line-length = 100`）。
- **版控安全**：`.env` 已列入 `.gitignore` 且確認未納入 Git 追蹤。
- **已知審查問題與修復進度**：詳見 `code_review_report.md`（共 4 High / 9 Medium / 5 Low）；High 4 項、Medium 全數（含 C-5）與 Low 多數（C-8/C-9/C-10/S-5）已修復（分支 `fix/*` 已合併 main）。

---

## 二、關鍵設計決策與妥協

### 1. 採用統一巢狀 API 回應結構（取代 `docs/design_zh.md` §16 舊範例）
- **決策**：所有 `/api/*` 端點皆依 §5.1 / §11 規範回傳統一外框：
  - 成功：`{"success": true, "data": {"raw_response": "...", "review_text" | "bugfix_text": "..."}, "message": "..."}`
  - 失敗：`{"success": false, "error": {"code": "...", "message": "..."}}`
- **錯誤碼**：採正典碼 `VALIDATION_ERROR`（400）、`RATE_LIMIT`（429）、`AI_SERVICE_ERROR`（503）、`INTERNAL_SERVER_ERROR`（500），不再使用 §16 舊範例的平坦欄位（`summary`、`findings`）與 `BAD_REQUEST`。
- **理由**：前後端共用同一套 `postJSON()` 解析邏輯（`result.data.raw_response` / `result.error.message`），避免頁面間契約分歧。

### 2. 模型升級為 `gemini-3.5-flash-lite` 與 `google-genai==3.12.0`
- **決策**：捨棄早期設計書中的 `gemini-2.5-flash` 與 `google-genai==0.3.0`，改用 `gemini-3.5-flash-lite`（透過環境變數 `GEMINI_MODEL` 可覆寫）與 `google-genai==3.12.0`（commit `1a3f262`）。
- **備註**：目前 `DEFAULT_MODEL` 係於模組匯入時求值（早於 `create_app()` 的 `load_dotenv()`），後續建議改為動態讀取函式（詳見 `code_review_report.md` C-5）。

### 3. `flask-limiter` 速率限制隔離設計（含已知缺陷註記）
- **原始設計意圖**：
  - 於 `app/__init__.py` 使用 `storage_uri="memory://"`（適合單程序本地 MVP），刻意**不設定** `default_limits`，避免瀏覽一般 HTML 頁面（`/`、`/review`、`/bugfix`）佔用 API 配額。
  - 於 `/api/*` 四支端點加上 `scope="api"`，原意為共享「每分鐘 10 次」額度。
- **已知缺陷（已修復：`fix/review-highs` 分支）**：
  - 程式碼審查（`code_review_report.md` C-1）實測確認：`app/routes_api.py` 原使用 `@limiter.limit("10 per minute", scope="api")`，在 `flask-limiter==3.8.0` 中此寫法仍會按端點分開計數（各端點獨立 10 次/分鐘），**必須改用 `@limiter.shared_limit("10 per minute", scope="api")`** 才會真正跨端點共享額度。該項已修復，並補上跨端點共享限流的鑑別性測試。

### 4. `parse_review_output` / `parse_bugfix_output` 暫未接入 API
- **決策**：`app/services/review_logic.py` 與 `app/domain/models.py` 雖已實作解析純函式與 `ReviewResult` / `BugfixResult` 等 dataclass 並通過單元測試，但 `routes_api.py` 目前直接回傳 Gemini 原始文字 `raw_response`，由前端以 `<pre>` + `textContent` 安全呈現。
- **理由**：MVP 階段優先保證端對端穩定性，避免因 LLM 輸出格式（例如使用 `* ` 項目符號、半形冒號 `:` 或不同標題階層）導致脆弱的字串解析器漏抓內容。日後啟用結構化呈現時，建議改以 Gemini Structured Outputs 搭配 JSON schema。

### 5. `thinkingBudget` 未做進階調整
- **決策**：`app/services/gemini_client.py` 遵循 `docs/design_zh.md` §2 簡化原則，僅呼叫 `client.models.generate_content(model=self.model, contents=prompt)`，未設定 `ThinkingConfig`／`thinking_budget=0` 等進階參數。
- **妥協**：降低對特定 SDK 設定欄位的耦合風險，換取 MVP 快速落地；但可能因模型預設思考行為增加少許延遲與 Token 消耗，列為後續效能調優項目。

### 6. 前端最小化實作與輸入欄位取捨
- **決策**：採 Bootstrap 5 CDN + 原生 JS（`app/static/js/main.js`），零前端打包工具；渲染層全面使用 `createElement` / `replaceChildren` / `textContent`（禁止 `innerHTML`）防範 XSS。
- **妥協**：`bugfix.html` MVP 僅呈現 `code` 與 `error_message` 兩欄，而 `POST /api/bugfix` 後端已支援合併 `symptoms`、`error_message`、`environment`、`context`；`POST /api/review` 目前亦尚未接入 §5.1 的選填 `context` 欄位。

---

## 三、如何安裝、執行與測試

### 1. 環境需求
- Python 3.11（建議；`docs/design_zh.md` 目標支援 3.9+，註：`gemini_client.py` 現用 `str | None` 屬 3.10+ 語法）
- 建議套件與虛擬環境管理工具：[uv](https://docs.astral.sh/uv/)
- 有效的 Gemini API 金鑰（可於 [Google AI Studio](https://aistudio.google.com/app/apikey) 取得）

### 2. 安裝相依套件（`uv`）

**Windows（PowerShell）**：
```powershell
uv venv --python 3.11
uv pip install -r requirements.txt
```

**macOS / Linux**：
```bash
uv venv --python 3.11
uv pip install -r requirements.txt
```

### 3. 設定環境變數（`.env`）

```powershell
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

編輯 `.env` 並填入實際金鑰（**切勿提交 `.env` 至 Git**）：
```dotenv
GEMINI_API_KEY=你的_Gemini_API_金鑰
GEMINI_MODEL=gemini-3.5-flash-lite
```

### 4. 啟動本地開發伺服器（`run.py`）

```powershell
# Windows
.venv\Scripts\python.exe run.py

# macOS / Linux
.venv/bin/python run.py
```

啟動後於瀏覽器開啟：`http://127.0.0.1:5000`
- 首頁：`/`
- 程式碼審查：`/review`
- 錯誤診斷：`/bugfix`

### 5. 執行測試與品質檢查

```powershell
# 執行全部單元與整合測試（Windows）
.venv\Scripts\python.exe -m pytest -v

# 量測 app/ 測試覆蓋率（含未覆蓋行號）
.venv\Scripts\python.exe -m coverage run --source=app -m pytest -q
.venv\Scripts\python.exe -m coverage report -m

# 程式碼風格檢查（flake8）
.venv\Scripts\python.exe -m flake8 app tests run.py check_models.py check_api.py
```

> macOS / Linux 請將 `.venv\Scripts\python.exe` 替換為 `.venv/bin/python`。

### 6. 輔助驗證腳本
- **領域模型序列化確認**（無需啟動伺服器、不呼叫 API）：
  ```powershell
  .venv\Scripts\python.exe check_models.py
  ```
- **API 端點實機冒煙測試**（需先執行 `run.py` 啟動伺服器；**會消耗真實 Gemini API 配額**並測試 429 限流）：
  ```powershell
  .venv\Scripts\python.exe check_api.py
  ```

---

## 四、專案結構與檔案說明

### 目錄樹

```text
Flask-Gemini-AI-TDD/
├─ app/
│  ├─ __init__.py                # Flask 應用工廠 create_app()、load_dotenv()、limiter、全域錯誤處理
│  ├─ routes_web.py              # SSR 畫面路由（/、/review、/bugfix）
│  ├─ routes_api.py              # REST API（/api/review、/api/bugfix、/api/health、/api/info）
│  ├─ domain/
│  │  ├─ __init__.py
│  │  └─ models.py               # dataclass 領域模型（ReviewRequest/Result、BugfixRequest/Result 等）
│  ├─ services/
│  │  ├─ __init__.py
│  │  ├─ gemini_client.py        # google-genai SDK 最小封裝與 GEMINI_API_KEY 檢查
│  │  └─ review_logic.py         # 純函式：build_*_prompt（使用中）、parse_*_output（預留）
│  ├─ templates/
│  │  ├─ base.html               # Bootstrap 5 CDN 基礎版型、導覽列、載入遮罩
│  │  ├─ index.html              # 首頁（模式選擇卡片）
│  │  ├─ review.html             # 程式碼審查頁（等級單選＋面向開關）
│  │  └─ bugfix.html             # 錯誤診斷頁（左輸入／右結果卡片）
│  └─ static/
│     ├─ css/style.css           # 自訂配色（#4A90E2 / #5CB85C / #D9534F）、載入遮罩與響應式樣式
│     └─ js/main.js              # postJSON()、表單驗證、載入／錯誤狀態管理、安全 DOM 渲染
├─ tests/
│  ├─ conftest.py                # pytest fixtures（app、client、每測試重置 limiter）
│  ├─ test_routes_web.py         # 畫面路由 200 與內容確認（2 測試）
│  ├─ test_routes_api.py         # API 驗證 400、Mock 200、缺金鑰 500、AI 失敗 503、429 限流（12 測試）
│  ├─ test_review_logic.py       # 提示詞組裝與簡易解析純函式測試（12 測試）
│  └─ test_gemini_client.py      # 金鑰檢查、預設模型、Mock generate 測試（6 測試）
├─ docs/
│  ├─ design_zh.md               # 繁體中文設計書
│  ├─ tasks_zh.md                # Phase 1–10 實作計畫書
│  ├─ requirements_zh.md         # 需求規格書
│  └─ gemini_ai_guide_zh.md      # Gemini API 快速入門參考
├─ run.py                        # 本地開發伺服器入口
├─ check_models.py               # Phase 2 模型序列化確認腳本
├─ check_api.py                  # Phase 7 API 實機確認腳本
├─ code_review_report.md         # 唯讀程式碼審查報告（4 High / 9 Medium / 5 Low）
├─ handoff.md                    # 本文件（開發交接指南）
├─ requirements.txt              # Python 相依套件鎖定版本
├─ .env.example                  # 環境變數範本（金鑰留空）
├─ .flake8                       # flake8 規範（max-line-length = 100）
├─ .gitignore                    # 排除 .venv、.env、.playwright-cli 等
└─ README.md                     # 專案說明與快速啟動文件
```

### 請求處理流程

```mermaid
flowchart LR
    Browser["瀏覽器 (review.html / bugfix.html + main.js)"]
    API["routes_api.py (/api/review, /api/bugfix)"]
    Logic["review_logic.py (build_*_prompt)"]
    Client["gemini_client.py (GeminiClient)"]
    Gemini["Google Gemini API (gemini-3.5-flash-lite)"]

    Browser -- "POST JSON (postJSON)" --> API
    API -- "驗證 + 建立 Request dataclass" --> Logic
    Logic -- "產出 Prompt" --> Client
    Client -- "generate_content()" --> Gemini
    Gemini -- "resp.text" --> Client
    Client -- "raw_response" --> API
    API -- "統一 JSON {success, data, message}" --> Browser
```

### 關鍵檔案注意事項速查

| 檔案 | 核心職責 | 接手必看提醒 |
| --- | --- | --- |
| `app/__init__.py` | 建立應用、載入 `.env`、初始化 `limiter`、註冊 Blueprint 與錯誤處理 | `limiter` 為模組級單例，測試須呼叫 `app.limiter.reset()`；500 handler 對 `/api/*` 已回傳 JSON |
| `app/routes_api.py` | `/api/*` 驗證、速率限制、呼叫 Gemini 與錯誤對應 | 一律使用絕對匯入；共享限流、非 dict JSON 防護、aspects 白名單已修復 |
| `app/services/gemini_client.py` | 封裝 `google-genai` SDK | 底層 Client 以金鑰為鍵單例重用（60s timeout）、金鑰輪替自動重建、`reset_client()` 供測試重置 |
| `app/services/review_logic.py` | 提示詞組裝與輸出解析 | `build_*_prompt` 線上使用中（圍欄已防逃逸）；`parse_*_output` 尚未接入 API |
| `app/static/js/main.js` | 表單送出與結果渲染 | 禁止改用 `innerHTML`；已加入防連點與 120 秒 `fetch` 逾時（`C-8`） |
| `tests/conftest.py` | 提供 `app` / `client` fixture | `create_app()` 會執行 `load_dotenv()`，撰寫新測試時務必 mock `GeminiClient` 或 `delenv("GEMINI_API_KEY")` 避免打到真實 API |

---

## 五、後續建議待辦（Roadmap & Next Steps）

### P0：高優先安全性與正確性修復（對應 `code_review_report.md`）

**High 項目（已修復：`fix/review-highs`，已合併 main）**：
- [x] **（已修復）** 修正 `app/routes_api.py` 的 `@limiter.limit(..., scope="api")` 為 `@limiter.shared_limit("10 per minute", scope="api")`，並補上跨端點共享限流測試（`C-1`）。
- [x] **（已修復）** 在 `_get_json_body()` 檢查 `isinstance(data, dict)`，避免非物件 JSON（如 `[]`）觸發未處理 `AttributeError` 500（`C-2`）。
- [x] **（已修復）** 讓 `/api/*` 的 500、404、405（及 413）錯誤統一回傳 JSON 結構，維持 API 契約一致（`A-1`）。
- [x] **（已修復）** 移除 `run.py` 硬編碼的 `debug=True`，改由環境變數（預設關閉）控制（`S-1`）。

**其餘應盡速跟進之 Medium 修正**：
- [x] 修正 `/api/bugfix` 必填驗證（避免僅傳 `environment` / `context` 繞過檢查）並為合併欄位補上語意標籤（`C-3`）。
- [x] 修正 `/api/review` 對非字串或空字串 `level` 靜默降級為 `beginner` 的問題（`C-4`）。
- [x] 為 `aspects` 加上白名單與上限、對 Prompt 程式碼圍欄做防逃逸處理，並設定 Flask `MAX_CONTENT_LENGTH`（`S-3`、`S-4`）。
- [x] 拆分 `_run_gemini` 的設定錯誤與 SDK 執行期錯誤，不再將原始 `RuntimeError` 字串外洩給用戶端，並補上伺服器例外日誌（`C-6`、`S-2`）。
- [ ] 將 `DEFAULT_MODEL` 改為動態讀取函式以解決匯入時序與空字串問題，並在測試中隔離 `.env` 載入（`C-5`）。
  - [x] **已修復（`fix/review-smalls`）**：`get_default_model()` 動態讀取；conftest 強制測試金鑰與模型，`load_dotenv()` 不再洩入真實 `.env`。
- [x] 前端防連點與 `fetch` 逾時（`C-8`，Low）已一併修復（`fix/review-mediums`）。
- [x] `check_api.py` 補上明確斷言與非零失敗結束碼（`C-9`）；`GeminiClient` 實例重用＋HTTP timeout、`from __future__` 3.9 相容（`C-10`）；CDN SRI 與安全回應標頭（`S-5`）——已於 `fix/review-smalls` 修復。
- [x] **增量 review 發現（`code_review_delta.md`）已全數修復**：D-1 單例改以金鑰為鍵重建（含 Lock）＋`reset_client()`；D-2 conftest 改 `autouse=True` 環境隔離（實證：外部 `GEMINI_MODEL` 汙染下 11 tests 全過）；D-3 check_api 別名檢查防假陽性、改跨端點鑑別突發、移除多餘請求；D-4 bugfix 500/503 路徑補測試、CSP 補 `frame-ancestors/base-uri/form-action/object-src`、C-3 長度改以實際內容計算、C-2 錯誤訊息語意精確化。

### P1：測試自動化與覆蓋率補強
- [ ] **E2E 測試自動化**：將目前以 `playwright-cli` 手動執行的瀏覽器驗證正式化為 Playwright 自動化測試（可搭配 mock Gemini 後端於 CI 執行），涵蓋首頁導覽、審查／診斷送出流程、錯誤顯示與 XSS 純文字渲染驗證。
- [ ] **補齊剩餘覆蓋缺口**（跨端點共享限流、非物件 JSON、413、欄位標籤等已隨 P0 修復補上）：新增 `GET /api/info`、`/api/health` 回應結構細部、`GEMINI_MODEL` 覆寫、以及 `.env` 測試隔離的測試；並將 `check_api.py` 補上明確斷言與非零失敗結束碼。

### P2：功能演進與效能最佳化
- [ ] **思考預算（`thinkingBudget`）與 SDK 連線調整**：評估對 `gemini-3.5-flash-lite` 透過 `types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_budget=0))` 實測延遲與審查品質的取捨；同時加入 HTTP timeout 與 `GeminiClient` 實例重用。
- [ ] **`parse_*` 整合與結構化結果卡片**：若產品需要分區顯示「整體所見／指出事項／改善建議」或「問題點／修復步驟／修復程式碼／預防措施」，建議搭配 Gemini Structured Outputs（JSON Schema）取代現有字串解析並更新前端卡片渲染。
- [ ] **規格文件與 UI 細部收斂**：對齊 `docs/design_zh.md` 內部版本落差（`level` 與 `aspects` 列舉值、`RATE_LIMIT` 錯誤碼、`/api/review` 的 `context` 欄位、`bugfix.html` 選填欄位），並補齊前端防連點鎖定、`fetch` 逾時、CDN SRI 雜湊與安全回應標頭。
