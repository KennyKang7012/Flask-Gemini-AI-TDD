"""Phase 3 邏輯層測試：提示詞生成與簡易解析（TDD：先紅後綠）。"""

from app.domain.models import BugfixRequest, ReviewRequest
from app.services.review_logic import (
    build_bugfix_prompt,
    build_review_prompt,
    parse_bugfix_output,
    parse_review_output,
)


# ---------- build_review_prompt ----------


def test_build_review_prompt_contains_level_aspects():
    req = ReviewRequest(code="x=1", level="beginner", aspects={"best_practices": True})
    p = build_review_prompt(req)
    assert "beginner" in p
    assert "best_practices" in p
    assert "x=1" in p


def test_build_review_prompt_contains_level_text():
    req = ReviewRequest(code="x=1", level="beginner", aspects={})
    p = build_review_prompt(req)
    # LEVEL_TEXT：beginner 的說明文字應嵌入提示詞
    assert "請避免使用專業術語" in p


def test_build_review_prompt_joins_selected_aspects():
    req = ReviewRequest(
        code="x",
        level="intermediate",
        aspects={"security": True, "performance": True, "readability": False},
    )
    p = build_review_prompt(req)
    assert "security, performance" in p
    assert "readability" not in p  # 未勾選的面向不應出現


def test_build_review_prompt_defaults_aspect_when_none_selected():
    req = ReviewRequest(code="x", level="advanced", aspects={"security": False})
    p = build_review_prompt(req)
    # 全部未選時，依設計改用預設面向 best_practices
    assert "best_practices" in p


def test_build_review_prompt_contains_role_and_output_format():
    req = ReviewRequest(code="x", level="beginner", aspects={})
    p = build_review_prompt(req)
    assert "資深程式碼審查員" in p
    assert "輸出格式" in p


# ---------- parse_review_output ----------


def test_parse_review_output_bullets():
    text = "所見\n- 關於 A\n- 關於 B\n"
    r = parse_review_output(text)
    assert r.summary.startswith("所見")
    assert len(r.findings) == 2


def test_parse_review_output_finding_fields():
    text = "整體所見：大致良好。\n- 指摘A：重複程式碼多\n- 指摘B\n"
    r = parse_review_output(text)
    f0 = r.findings[0]
    assert f0.aspect == "general"
    assert f0.title == "指摘A"
    assert f0.detail == "- 指摘A：重複程式碼多"
    assert r.findings[1].title == "指摘B"
    assert r.suggestions == []


def test_parse_review_output_empty_text():
    r = parse_review_output("   \n  ")
    assert r.summary == "解析結果為空。"
    assert r.findings == []
    assert r.suggestions == []


# ---------- build_bugfix_prompt ----------


def test_build_bugfix_prompt_contains_error():
    b = BugfixRequest(code="x", error_message="TypeError")
    p = build_bugfix_prompt(b)
    assert "TypeError" in p


def test_build_bugfix_prompt_contains_code_and_sections():
    b = BugfixRequest(code="print(1 / 0)", error_message="ZeroDivisionError")
    p = build_bugfix_prompt(b)
    assert "print(1 / 0)" in p
    assert "輸出格式" in p


# ---------- parse_bugfix_output ----------


def test_parse_bugfix_output_simple():
    t = "fixed code"
    r = parse_bugfix_output(t)
    assert "fixed" in r.fixed_code


def test_parse_bugfix_output_passthrough_all_fields():
    t = "識別問題點\n修復步驟\n修復後的程式碼\n預防措施"
    r = parse_bugfix_output(t)
    assert r.fixed_code == t
    assert r.issues == []
    assert r.fix_steps == []
    assert r.prevention_tips == []


# ---------- S-3：Prompt 程式碼圍欄防逃逸 ----------


def test_review_prompt_fence_escapes_backticks_in_code():
    req = ReviewRequest(code="code = '''```python\ninject()\n```'''", level="beginner", aspects={})
    p = build_review_prompt(req)
    # 輸入含三反引號時，圍欄必須加長，不得被輸入內容提前結束
    assert "````" in p


def test_bugfix_prompt_fence_escapes_backticks_in_error():
    req = BugfixRequest(code="x", error_message="錯誤含```程式碼範例```")
    p = build_bugfix_prompt(req)
    assert "````" in p
