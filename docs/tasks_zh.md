# 實作計畫書

## 概觀

根據設計書（design.md），採取可逐步在瀏覽器確認運作的漸進式小步實作計畫。

## 前提條件

- 建議使用 Python 3.11（支援 3.9+）
- 已取得 Gemini API 金鑰
- 遵循設計書的結構與 API 規格

---

## Phase 1: 基礎設定（運作確認：啟動空白應用程式）

### Step 1.1: 專案結構與套件
- [ ] 建立 requirements.txt
- [ ] 建立 .env.example
- [ ] 建立 .gitignore
- [ ] 建立目錄結構（app/, tests/, static/, templates/）

### Step 1.2: Flask 應用程式最小配置
- [ ] app/__init__.py（create_app 函式）
- [ ] run.py（啟動開發伺服器）
- [ ] 基本錯誤處理

**運作確認**: 執行 `python run.py` 啟動 Flask，瀏覽器存取 127.0.0.1:5000

---

## Phase 2: 領域模型（運作確認：資料結構）

### Step 2.1: 領域模型實作
- [ ] app/domain/models.py（定義所有 dataclass）
- [ ] 測試用的模型建立與確認腳本

**運作確認**: 在 Python 主控台進行模型實例化與 JSON 轉換測試

---

## Phase 3: 邏輯層（運作確認：提示詞生成）

### Step 3.1: 審查邏輯基本實作
- [ ] app/services/review_logic.py（提示詞生成函式）
- [ ] 實作 build_review_prompt, build_bugfix_prompt
- [ ] 簡易解析函式（parse_review_output, parse_bugfix_output）

### Step 3.2: 邏輯層測試
- [ ] tests/test_review_logic.py
- [ ] 提示詞生成測試
- [ ] 解析功能測試

**運作確認**: 執行 `pytest tests/test_review_logic.py -v` 通過所有測試

---

## Phase 4: Gemini 客戶端（運作確認：AI 回應）

### Step 4.1: GeminiClient 實作
- [ ] app/services/gemini_client.py
- [ ] 環境變數檢查
- [ ] 實作 generate 方法

### Step 4.2: Gemini 客戶端測試
- [ ] tests/test_gemini_client.py
- [ ] 未設定 API 金鑰時的例外測試
- [ ] Mock 環境下的測試

**運作確認**: 設定環境變數後，在 Python 主控台進行實際的 Gemini API 呼叫

---

## Phase 5: 畫面路由（運作確認：顯示靜態畫面）

### Step 5.1: 基礎模板
- [ ] app/templates/base.html（Bootstrap5 CDN、導覽列）
- [ ] app/static/css/style.css（自訂樣式）

### Step 5.2: 靜態畫面實作
- [ ] app/templates/index.html（首頁）
- [ ] app/templates/review.html（審查畫面）
- [ ] app/templates/bugfix.html（錯誤診斷畫面）

### Step 5.3: 畫面路由實作
- [ ] app/routes_web.py（/, /review, /bugfix）
- [ ] 在 create_app 中註冊路由

### Step 5.4: 畫面路由測試
- [ ] tests/test_routes_web.py
- [ ] 各頁面存在確認（GET 200）

**運作確認**: 瀏覽器存取各頁面，確認 UI 顯示

---

## Phase 6: 前端 JS（運作確認：表單送出）

### Step 6.1: JavaScript 基本功能
- [ ] app/static/js/main.js
- [ ] postJSON 輔助函式
- [ ] 載入中與錯誤顯示功能

### Step 6.2: 表單整合
- [ ] 審查表單的 JavaScript 整合
- [ ] 錯誤診斷表單的 JavaScript 整合

**運作確認**: 表單送出時的載入顯示、錯誤處理確認

---

## Phase 7: API 路由（運作確認：API 回應）

### Step 7.1: API 基礎實作
- [ ] app/routes_api.py（基本結構、錯誤處理）
- [ ] 整合 flask-limiter（速率限制）
- [ ] 在 create_app 中註冊 API 路由

### Step 7.2: 審查 API 實作
- [ ] POST /api/review
- [ ] 實作驗證
- [ ] 整合 Gemini 客戶端

### Step 7.3: 錯誤修復 API 實作
- [ ] POST /api/bugfix
- [ ] 實作驗證
- [ ] 整合 Gemini 客戶端

**運作確認**: 使用 curl 或 Postman 呼叫 API，確認 JSON 回應

---

## Phase 8: API 整合測試（運作確認：完整功能）

### Step 8.1: API 測試實作
- [ ] tests/test_routes_api.py
- [ ] 驗證錯誤測試（4xx 類）
- [ ] Mock 環境下的正常情境測試
- [ ] 速率限制測試

### Step 8.2: 整合測試
- [ ] tests/conftest.py（測試設定）
- [ ] 端對端測試

**運作確認**: 執行 `pytest -q` 通過所有測試

---

## Phase 9: 品質・安全性（運作確認：正式環境準備）

### Step 9.1: 安全性強化
- [ ] 強化輸入值驗證
- [ ] 確認 XSS 對策
- [ ] 適當隱藏錯誤資訊

### Step 9.2: 程式碼品質
- [ ] 設定並執行 flake8
- [ ] 測量測試覆蓋率
- [ ] 進行重構

**運作確認**: 執行 `flake8 app/ tests/` 無錯誤，覆蓋率達 80% 以上

---

## Phase 10: 最終確認・文件

### Step 10.1: 最終整合測試
- [ ] 使用實際 Gemini API 進行 E2E 測試
- [ ] 各功能手動測試

### Step 10.2: 安裝建置文件
- [ ] 更新 README.md（執行步驟）
- [ ] 環境變數設定指南

**運作確認**: 在新環境中完成安裝建置與運作確認

---

## 各 Phase 完成的判定基準

- **運作確認成功**: 透過記載的確認方法正常運作
- **測試通過**: 相關測試全部通過
- **品質標準**: 無 flake8 錯誤，符合設計書
- **文件**: 妥善記錄變更內容

## 建議開發流程

1. 依序實作各 Step
2. Step 完成時務必進行運作確認
3. 發現問題時立即修正
4. 進入下一 Phase 前執行所有測試
5. Git 提交單位：以 Step 或 Phase 為單位

## 注意事項

- 重視各階段的瀏覽器運作確認
- 秉持測試先行（TDD）原則（在可行範圍內）
- 不偏離設計書的規格
- 保持 API 規格的一致性
