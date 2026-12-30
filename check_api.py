"""Phase 7 運作確認腳本（C-9 強化：明確斷言與非零結束碼）。

執行前提：開發伺服器已啟動（run.py）。
涵蓋：
1. GET /api/health 結構
2. GET /api/info 模型資訊
3. POST /api/review 驗證失敗（400 VALIDATION_ERROR）
4. POST /api/review 真實呼叫（Gemini，會消耗配額）
5. POST /api/bugfix 真實呼叫（Gemini，會消耗配額）
6. 速率限制：/api/* 共享 10 次/分鐘 → 超額回 429 RATE_LIMIT

任一檢查失敗時以 exit code 1 結束。
"""

import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:5000"

failures = []


def check(label, condition, detail=""):
    tag = "[PASS]" if condition else "[FAIL]"
    suffix = f"：{detail}" if (detail and not condition) else ""
    print(f"{tag} {label}{suffix}")
    if not condition:
        failures.append(f"{label}{suffix}")


def _request(method, path, payload=None):
    req = Request(BASE + path, method=method)
    if payload is not None:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    try:
        with urlopen(req, timeout=120) as res:
            return res.status, json.loads(res.read().decode("utf-8"))
    except HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"_raw": body}
    except URLError as e:
        raise RuntimeError(f"連線失敗（伺服器尚未啟動？）：{e}") from e


def _show(body, limit=300):
    compact = json.dumps(body, ensure_ascii=False)
    print("  " + (compact if len(compact) <= limit else compact[:limit] + "…（略）"))


def main():
    print("=== 1. 健康檢查 ===")
    status, body = _request("GET", "/api/health")
    _show(body)
    check("GET /api/health 200", status == 200)
    check(
        "health 回應結構",
        status == 200
        and body.get("success") is True
        and body.get("data", {}).get("status") == "ok",
    )

    print("=== 2. API 資訊 ===")
    status, body = _request("GET", "/api/info")
    _show(body)
    check("GET /api/info 200", status == 200)
    check("info 模型資訊", status == 200 and bool(body.get("data", {}).get("model")))

    print("=== 3. 驗證失敗 ===")
    status, body = _request("POST", "/api/review", {})
    _show(body)
    check("review 空物件 400", status == 400)
    check("空物件錯誤碼", status == 400 and body.get("error", {}).get("code") == "VALIDATION_ERROR")
    status, body = _request("POST", "/api/review", {"code": "x", "level": "nope"})
    check("review level 錯誤 400", status == 400)

    print("=== 4. 真實呼叫：程式碼審查 ===")
    t0 = time.time()
    status, body = _request(
        "POST",
        "/api/review",
        {
            "code": "def area(w, h):\n    return w / h\n",
            "level": "beginner",
            "aspects": ["best_practices", "security"],
        },
    )
    print(f"HTTP {status}，耗時 {time.time() - t0:.1f} 秒")
    _show(body, 200)
    check("review 真實呼叫 200", status == 200)
    check(
        "review 回應結構",
        status == 200 and bool(body.get("data", {}).get("raw_response")),
    )
    _data = body.get("data", {})
    check(
        "review 別名一致",
        status == 200
        and bool(_data.get("raw_response"))
        and _data.get("review_text") == _data.get("raw_response"),
    )
    print("=== 5. 真實呼叫：錯誤診斷 ===")
    t0 = time.time()
    status, body = _request(
        "POST",
        "/api/bugfix",
        {
            "code": "print(1 / 0)",
            "symptoms": "執行時發生除零例外",
            "environment": "Python 3.11",
        },
    )
    print(f"HTTP {status}，耗時 {time.time() - t0:.1f} 秒")
    _show(body, 200)
    check("bugfix 真實呼叫 200", status == 200)
    check(
        "bugfix 回應結構",
        status == 200 and bool(body.get("data", {}).get("raw_response")),
    )
    _data = body.get("data", {})
    check(
        "bugfix 別名一致",
        status == 200
        and bool(_data.get("raw_response"))
        and _data.get("bugfix_text") == _data.get("raw_response"),
    )

    print("=== 6. 速率限制（共享 10 次/分鐘，跨端點鑑別）===")
    endpoints = ["/api/health", "/api/info"]
    statuses = []
    for _ in range(6):
        for path in endpoints:
            s, _body = _request("GET", path)
            statuses.append(s)
            if s == 429:
                break
        if statuses and statuses[-1] == 429:
            break
    print("跨端點突發狀態碼：", " → ".join(map(str, statuses)))
    check(
        "429 觸發（共享限流鑑別）",
        429 in statuses,
        f"序列：{statuses}；每端點輪流僅各 {max(statuses.count(200), 0) // len(endpoints) + 1} 次，"
        "若為每端點各自配額則永遠不會觸發 429",
    )
    if 429 in statuses:
        s, b = _request("GET", "/api/health")
        check(
            "429 錯誤碼 RATE_LIMIT",
            s == 429 and b.get("error", {}).get("code") == "RATE_LIMIT",
        )

    print()
    if failures:
        print(f"共 {len(failures)} 項檢查失敗：")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print("全部檢查通過 ✅")


if __name__ == "__main__":
    main()
