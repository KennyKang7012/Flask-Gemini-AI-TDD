"""Gemini API 客戶端（google-genai SDK）。

Phase 4：環境變數檢查 + generate() 包裝。
- API 金鑰由 SDK 自環境變數（GEMINI_API_KEY）自動取得
- 預設模型取自 GEMINI_MODEL（未設定時為 gemini-3.5-flash-lite）
- 簡單實作：不使用進階設定，僅使用基本 API
"""

import os

from google import genai

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


class GeminiConfigError(RuntimeError):
    """環境設定錯誤（例如未設定 GEMINI_API_KEY）。"""


class GeminiClient:
    """Gemini API 的最小包裝。"""

    def __init__(self, model: str | None = None):
        # 簡單實作：刪除不必要的參數
        self.model = model or DEFAULT_MODEL
        # S-2 修復：以專屬例外型別區分設定錯誤，並對空白金鑰視同未設定
        if not (os.getenv("GEMINI_API_KEY") or "").strip():
            raise GeminiConfigError("未設定環境變數 GEMINI_API_KEY。")
        self._client = genai.Client()  # API 金鑰從環境變數自動取得

    def generate(self, prompt: str) -> str:
        # 簡單實作：不使用進階設定，僅使用基本 API
        resp = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return resp.text or ""
