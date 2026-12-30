"""Phase 2 運作確認腳本：領域模型實例化與 JSON 轉換。

執行方式（專案根目錄）：
    .venv/Scripts/python.exe check_models.py   # Windows
    .venv/bin/python check_models.py           # macOS/Linux
"""

import json
from dataclasses import asdict

from app.domain.models import (
    BugfixRequest,
    BugfixResult,
    Finding,
    Issue,
    ReviewRequest,
    ReviewResult,
    Suggestion,
)


def main():
    # 1) 實例化所有模型
    review_req = ReviewRequest(
        code="print('hi')",
        level="beginner",
        aspects={"best_practices": True, "security": False},
    )
    suggestion = Suggestion(title="改用具體名稱")
    suggestion_with_code = Suggestion(title="加上型別註記", code="def f(x: int) -> int:\n    return x")
    review_result = ReviewResult(
        summary="整體良好，另有數點可改善。",
        findings=[
            Finding(aspect="readability", title="指摘A", detail="變數名稱難以理解。"),
            Finding(aspect="security", title="指摘B", detail="請勿直接 eval 輸入值。"),
        ],
        suggestions=[suggestion, suggestion_with_code],
    )
    bugfix_req = BugfixRequest(
        code="print(1 / 0)",
        error_message="ZeroDivisionError: division by zero",
    )
    bugfix_result = BugfixResult(
        issues=[
            Issue(
                location="第 1 行",
                cause="除以 0（分母為常數 0）",
                explain="0 無法作為除法分母，執行時會拋出例外。",
            )
        ],
        fix_steps=["確認分母不為 0", "必要時先做存在性/非零檢查"],
        fixed_code="d = 0\nif d:\n    print(1 / d)\nelse:\n    print('skip')",
        prevention_tips=["除法運算前先檢查分母"],
    )

    # 2) 欄位預設值確認（Suggestion.code 預設為 None）
    assert suggestion.code is None, "Suggestion.code 預設值應為 None"
    assert suggestion_with_code.code is not None

    # 3) JSON 轉換（asdict + json.dumps）
    for model in (
        review_req,
        review_result,
        bugfix_req,
        bugfix_result,
    ):
        payload = json.dumps(asdict(model), ensure_ascii=False)
        print(f"{type(model).__name__}: {payload}")

    # 4) 序列化後欄位完整性抽查
    data = asdict(review_result)
    assert data["findings"][0]["aspect"] == "readability"
    assert data["suggestions"][1]["code"].startswith("def f")
    bdata = asdict(bugfix_result)
    assert bdata["issues"][0]["location"] == "第 1 行"
    assert bdata["prevention_tips"] == ["除法運算前先檢查分母"]

    print("OK: 全部模型實例化與 JSON 轉換確認通過")


if __name__ == "__main__":
    main()
