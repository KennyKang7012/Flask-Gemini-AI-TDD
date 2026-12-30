"""Gemini API 客戶端（google-genai SDK）。

- API 金鑰由 SDK 自環境變數（GEMINI_API_KEY）自動取得
- C-5 修復：改為動態讀取 GEMINI_MODEL（避免 import 時序早於 load_dotenv 造成凍結）
- C-10/D-1 修復：底層 genai.Client 以「金鑰為鍵」的模組級快取重複使用（含
  60 秒 HTTP timeout、threading.Lock）；金鑰輪替時自動重建，並提供 reset_client()
- 簡單實作：不使用進階設定，僅使用基本 API
"""

from __future__ import annotations  # 3.9 相容聯合型別語法（C-10）

import os
import threading

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"
HTTP_TIMEOUT_MS = 60000

_client_lock = threading.Lock()
_client = None
_client_key: str | None = None


class GeminiConfigError(RuntimeError):
    """環境設定錯誤（例如未設定 GEMINI_API_KEY）。"""


def get_default_model() -> str:
    """動態讀取 GEMINI_MODEL；未設定或空白時回落至 DEFAULT_MODEL（C-5）。"""
    return (os.getenv("GEMINI_MODEL") or "").strip() or DEFAULT_MODEL


def _current_api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def _get_client():
    """C-10/D-1 修復：依金鑰快取底層客戶端；金鑰異動時重建；初始化加鎖。"""
    global _client, _client_key
    api_key = _current_api_key()
    with _client_lock:
        if _client is None or api_key != _client_key:
            _client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=HTTP_TIMEOUT_MS),
            )
            _client_key = api_key
    return _client


def reset_client():
    """D-1 修復：顯式重置底層客戶端快取（測試隔離或金鑰輪替後使用）。"""
    global _client, _client_key
    with _client_lock:
        _client = None
        _client_key = None


class GeminiClient:
    """Gemini API 的最小包裝。"""

    def __init__(self, model: str | None = None):
        # 簡單實作：刪除不必要的參數
        self.model = model or get_default_model()
        # S-2 修復：以專屬例外型別區分設定錯誤，並對空白金鑰視同未設定
        if not _current_api_key():
            raise GeminiConfigError("未設定環境變數 GEMINI_API_KEY。")
        self._client = _get_client()

    def generate(self, prompt: str) -> str:
        # 簡單實作：不使用進階設定，僅使用基本 API
        resp = self._client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return resp.text or ""
