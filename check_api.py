"""Phase 7 運作確認腳本：curl 的等價驗證（避免 console 編碼問題改以 urllib）。

執行前提：開發伺服器已啟動（run.py）。
涵蓋：
1. GET /api/health
2. GET /api/info
3. POST /api/review 驗證失敗（400 VALIDATION_ERROR）
4. POST /api/review 真實呼叫（Gemini）
5. POST /api/bugfix 真實呼叫（Gemini）
6. 速率限制：/api/* 共享 10 次/分鐘 → 超額回 429 RATE_LIMIT
"""

import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:5000"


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


def show(label, result):
    status, body = result
    compact = json.dumps(body, ensure_ascii=False)
    if len(compact) > 300:
        compact = compact[:300] + "…（略）"
    print(f"[{label}] HTTP {status}\n  {compact}\n")


def main():
    print("=== 1. 健康檢查 ===")
    show("GET /api/health", _request("GET", "/api/health"))

    print("=== 2. API 資訊 ===")
    show("GET /api/info", _request("GET", "/api/info"))

    print("=== 3. 驗證失敗（缺少 code / level 不合法）===")
    show("POST /api/review 空物件", _request("POST", "/api/review", {}))
    show(
        "POST /api/review level 錯誤",
        _request("POST", "/api/review", {"code": "x", "level": "nope"}),
    )

    print("=== 4. 真實呼叫：程式碼審查（Gemini）===")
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
    print(json.dumps(body, ensure_ascii=False)[:600], "\n")

    print("=== 5. 真實呼叫：錯誤診斷（Gemini）===")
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
    print(json.dumps(body, ensure_ascii=False)[:600], "\n")

    print("=== 6. 速率限制：連續請求至超額（共享 10 次/分鐘）===")
    statuses = []
    for i in range(1, 12):
        status, _ = _request("GET", "/api/health")
        statuses.append(status)
        if status != 200:
            break
    print("連續 /api/health 的狀態碼序列：", " → ".join(map(str, statuses)))
    if statuses and statuses[-1] == 429:
        print("已觸發 429 RATE_LIMIT（前 6 次測試請求也計入本分鐘額度）\n")


if __name__ == "__main__":
    main()
