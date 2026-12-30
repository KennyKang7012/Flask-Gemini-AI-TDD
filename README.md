# AI 程式碼審查工具（Flask + Gemini AI + TDD MVP）

利用 Claude Code、Flask 與 Gemini AI 實現**程式碼審查**與**錯誤修復支援**自動化的本地 Web 應用程式。

## 功能

- **程式碼審查**（`/review`）：選擇審查等級（初學者/中級/進階）與面向（安全性/效能/可讀性/可維護性/最佳實踐）後，由 AI 產出所見、指出事項與改善建議。
- **錯誤診斷**（`/bugfix`）：貼上程式碼與錯誤訊息，由 AI 分析原因並提供修復步驟與修復後的程式碼。
- **REST API**（JSON）：
  - `POST /api/review`
  - `POST /api/bugfix`
  - `GET /api/health`（健康檢查）
  - `GET /api/info`（API 資訊）
- **速率限制**：`/api/*` 整體每分鐘 10 次，超過回傳 `429 RATE_LIMIT`。

## 環境需求

| 項目 | 版本 |
|---|---|
| Python | 3.11+（3.9 以上可執行） |
| 環境管理 | [uv](https://docs.astral.sh/uv/)（建議） |
| 模型 | 預設 `gemini-3.5-flash-lite` |
| UI | Bootstrap 5（CDN，無需另外下載） |

## 安裝與設定

```powershell
# 1. 建立虛擬環境（Python 3.11）
uv venv --python 3.11

# 2. 安裝相依套件
uv pip install -r requirements.txt

# 3. 建立環境變數檔
copy .env.example .env   # Windows
# 4. 編輯 .env 並填入金鑰
#    GEMINI_API_KEY=<你在 AI Studio 取得的金鑰>
```

> 金鑰由 [Google AI Studio](https://aistudio.google.com/app/apikey) 免費取得。
> `.env` 已列入 `.gitignore`，**不可提交至版控**。

## 環境變數

| 名稱 | 必填 | 說明 |
|---|---|---|
| `GEMINI_API_KEY` | 是 | Gemini API 金鑰（由 SDK 自動讀取） |
| `GEMINI_MODEL` | 否 | 使用的模型；預設 `gemini-3.5-flash-lite` |
| `FLASK_DEBUG` | 否 | 設為 `1` 時啟用 debug 與自動重載（預設關閉，避免 Werkzeug 除錯器風險） |

## 執行

```powershell
.venv\Scripts\python.exe run.py
# 啟動後瀏覽 http://127.0.0.1:5000
# 開發時需要自動重載：$env:FLASK_DEBUG = "1" 後再執行
```

## 測試與品質（TDD）

```powershell
.venv\Scripts\python.exe -m pytest -q                        # 全部測試
.venv\Scripts\python.exe -m coverage run --source=app -m pytest
.venv\Scripts\python.exe -m coverage report                  # 覆蓋率（門檻 80%）
.venv\Scripts\python.exe -m flake8 app tests run.py check_models.py check_api.py
```

## 開發輔助腳本

| 腳本 | 用途 |
|---|---|
| `check_models.py` | 領域模型實例化與 JSON 轉換確認 |
| `check_api.py` | API 運作確認（需先啟動伺服器；會呼叫真實 Gemini，包含 429 速率限制驗證） |

## API 錯誤格式

```json
{ "success": false, "error": { "code": "VALIDATION_ERROR", "message": "說明" } }
```

錯誤碼：`VALIDATION_ERROR`(400)、`RATE_LIMIT`(429)、`AI_SERVICE_ERROR`(503)、`INTERNAL_SERVER_ERROR`(500)。

## 專案結構

```
project_root/
├─ app/
│  ├─ __init__.py            # create_app()、limiter、錯誤處理
│  ├─ routes_web.py          # 畫面路由（/、/review、/bugfix）
│  ├─ routes_api.py          # API 路由（/api/*）
│  ├─ services/              # gemini_client、review_logic（純函式）
│  ├─ domain/                # dataclass 領域模型
│  ├─ templates/             # base/index/review/bugfix
│  └─ static/                # css/style.css、js/main.js
├─ tests/                    # pytest（單元＋整合）
├─ check_models.py           # 運作確認腳本
├─ check_api.py              # API 運作確認腳本
├─ .env.example              # 環境變數範本（金鑰留空提交）
├─ .flake8                   # flake8 設定
├─ requirements.txt
└─ run.py                    # 本地啟動入口
```

## 開發流程

本專案以 TDD（測試先行）逐步建置，Phase 1～10 的計畫與完成條件見 `docs/tasks_zh.md`，設計細節見 `docs/design_zh.md`。
