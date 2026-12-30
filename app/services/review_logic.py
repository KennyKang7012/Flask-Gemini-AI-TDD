"""提示詞生成與輸出解析的純函式（MVP）。

Phase 3 邏輯層：
- 生成送給 Gemini 的提示詞（build_*_prompt）
- 解析 Gemini 的回覆為領域模型（parse_*_output）

不觸碰 HTTP／SDK，全部為純函式以便 TDD 測試。
"""

from app.domain.models import (
    BugfixRequest,
    BugfixResult,
    Finding,
    ReviewRequest,
    ReviewResult,
    Suggestion,
)

LEVEL_TEXT = {
    "beginner": "請避免使用專業術語，並親切地進行說明。",
    "intermediate": "請適度使用專業術語，並高效地說明要點。",
    "advanced": "請僅輸出簡潔且精確的指出事項。",
}

# S-3 修復：面向白名單（與 review.html 開關一致），阻擋任意字串注入 Prompt
VALID_ASPECTS = {
    "security",
    "performance",
    "readability",
    "maintainability",
    "best_practices",
}


def _fence(text: str) -> str:
    """S-3 修復：依輸入中最長的反引號連續段選用更長的圍欄，防止提前跳出程式碼區塊。"""
    longest = 0
    run = 0
    for ch in text or "":
        if ch == "`":
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0
    return "`" * max(3, longest + 1)


def build_review_prompt(req: ReviewRequest) -> str:
    selected = [k for k, v in req.aspects.items() if v]
    aspects_str = ", ".join(selected) if selected else "best_practices"
    fence = _fence(req.code)
    return f"""
您是一位資深程式碼審查員。
審查等級: {req.level}（{LEVEL_TEXT.get(req.level, '')}）
面向: {aspects_str}
對象程式碼:
{fence}

{req.code}

{fence}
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
    code_fence = _fence(req.code)
    error_fence = _fence(req.error_message)
    return f"""
您是一位經驗豐富的除錯員。請分析以下程式碼與錯誤。
程式碼:
{code_fence}

{req.code}

{code_fence}
錯誤訊息與症狀:
{error_fence}

{req.error_message}

{error_fence}
輸出格式:
1) 識別問題點（項目符號：位置/原因/說明）
2) 修復步驟（逐步進行）
3) 修復後的程式碼（程式碼區塊）
4) 預防措施（項目符號）
"""


def parse_bugfix_output(text: str) -> BugfixResult:
    # MVP 階段簡單地將全文存入 fixed_code（未來強化）
    return BugfixResult(issues=[], fix_steps=[], fixed_code=text, prevention_tips=[])
