"""領域模型（dataclass）：審查／錯誤修復的輸入與輸出。

依 design_zh.md §6 定義；只存放資料，不含業務邏輯。
序列化時以 dataclasses.asdict 轉為 dict，再由 API 層組成 JSON 回應。
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class ReviewRequest:
    """程式碼審查的輸入。"""

    code: str
    level: str
    aspects: Dict[str, bool]


@dataclass
class Finding:
    """審查結果中的一項指摘。"""

    aspect: str
    title: str
    detail: str


@dataclass
class Suggestion:
    """改善建議（可附帶修正範例程式碼）。"""

    title: str
    code: Optional[str] = None


@dataclass
class ReviewResult:
    """程式碼審查的輸出。"""

    summary: str
    findings: List[Finding]
    suggestions: List[Suggestion]


@dataclass
class BugfixRequest:
    """錯誤修復的輸入。"""

    code: str
    error_message: str


@dataclass
class Issue:
    """錯誤診斷中的一項問題說明。"""

    location: str
    cause: str
    explain: str


@dataclass
class BugfixResult:
    """錯誤修復的輸出。"""

    issues: List[Issue]
    fix_steps: List[str]
    fixed_code: str
    prevention_tips: List[str]
