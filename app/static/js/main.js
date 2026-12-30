"use strict";

/**
 * AI 程式碼審查工具：前端共用邏輯（Phase 6）
 *
 * 統一模式：
 * - API 呼叫一律經 postJSON(url, body)
 * - 狀態流程：hideAllStates -> showLoading -> showResult / showError
 * - 成功回應讀取 result.data?.raw_response；失敗讀取 result.error?.message
 * - 僅使用 textContent / innerText，避免 XSS
 */

const LOADING_OVERLAY_ID = "loading-overlay";

// ---------- 狀態管理 ----------

function showLoading() {
  const overlay = document.getElementById(LOADING_OVERLAY_ID);
  if (overlay) {
    overlay.classList.remove("d-none");
  }
}

function hideLoading() {
  const overlay = document.getElementById(LOADING_OVERLAY_ID);
  if (overlay) {
    overlay.classList.add("d-none");
  }
}

function hideError(id) {
  const el = document.getElementById(id);
  if (el) {
    el.classList.add("d-none");
    el.textContent = "";
  }
}

function showError(id, message) {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = message;
    el.classList.remove("d-none");
  }
}

function hideAllStates(errorId, resultId) {
  hideError(errorId);
  if (resultId) {
    const container = document.getElementById(resultId);
    if (container) {
      container.replaceChildren();
    }
  }
}

// ---------- postJSON 輔助函式 ----------

async function postJSON(url, body, timeoutMs) {
  // C-8 修復：fetch 設定逾時（預設 120 秒），避免伺服器/網路掛住時遮罩永久卡住
  const controller = new AbortController();
  const timer = setTimeout(
    () => controller.abort(),
    typeof timeoutMs === "number" ? timeoutMs : 120000,
  );
  let res;
  try {
    res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (e) {
    if (e && e.name === "AbortError") {
      throw new Error("處理逾時，請稍後再試。");
    }
    throw new Error("無法連線到伺服器，請檢查網路狀態後重試。");
  } finally {
    clearTimeout(timer);
  }

  let json = null;
  try {
    json = await res.json();
  } catch (e) {
    json = null;
  }

  if (!res.ok) {
    const serverMessage = json && json.error && json.error.message
      ? json.error.message
      : "發生錯誤。（HTTP " + res.status + "）";
    throw new Error(serverMessage);
  }

  return json;
}

// ---------- 結果卡片渲染 ----------

function renderTextResultCard(container, title, text) {
  container.replaceChildren();
  const card = document.createElement("div");
  card.className = "card shadow-sm";

  const body = document.createElement("div");
  body.className = "card-body";

  const heading = document.createElement("h2");
  heading.className = "h5 mb-2";
  heading.textContent = title;

  const pre = document.createElement("pre");
  pre.className = "ai-code-block mb-0";
  pre.textContent = text || "無法取得結果。";

  body.appendChild(heading);
  body.appendChild(pre);
  card.appendChild(body);
  container.appendChild(card);
}

// ---------- 程式碼審查表單 ----------

function setupReviewForm() {
  const form = document.getElementById("review-form");
  if (!form) {
    return; // 其他頁面
  }

  const btn = document.getElementById("btn-review");
  btn.addEventListener("click", async () => {
    const code = document.getElementById("code").value.trim();
    const levelInput = form.querySelector('input[name="level"]:checked');
    const level = levelInput ? levelInput.value : "beginner";

    const aspects = [];
    form.querySelectorAll('input[name="aspect"]').forEach((el) => {
      if (el.checked) {
        aspects.push(el.value); // §5.1：aspects 以陣列格式傳遞
      }
    });

    hideAllStates("review-error", "review-result");
    if (!code) {
      showError("review-error", "請先輸入要審查的程式碼。");
      return;
    }

    showLoading();
    btn.disabled = true; // C-8 修復：送出期間停用按鈕防連點
    try {
      const result = await postJSON("/api/review", {
        code: code,
        level: level,
        aspects: aspects,
      });
      const data = (result && result.data) || {};
      const reviewText = data.raw_response || data.review_text || "";
      renderTextResultCard(
        document.getElementById("review-result"),
        "審查結果",
        reviewText,
      );
    } catch (e) {
      showError("review-error", e.message || "發生錯誤。");
    } finally {
      hideLoading();
      btn.disabled = false;
    }
  });
}

// ---------- 錯誤診斷表單 ----------

function setupBugfixForm() {
  const form = document.getElementById("bugfix-form");
  if (!form) {
    return; // 其他頁面
  }

  const btn = document.getElementById("btn-bugfix");
  btn.addEventListener("click", async () => {
    const code = document.getElementById("code").value.trim();
    const errorMessage = document.getElementById("error_message").value.trim();

    hideAllStates("bugfix-error", "bugfix-result");
    document.getElementById("bugfix-empty").classList.remove("d-none");

    if (!code || !errorMessage) {
      showError("bugfix-error", "請輸入程式碼與錯誤訊息。");
      return;
    }

    showLoading();
    btn.disabled = true; // C-8 修復：送出期間停用按鈕防連點
    try {
      const result = await postJSON("/api/bugfix", {
        code: code,
        error_message: errorMessage,
      });
      const data = (result && result.data) || {};
      const bugfixText = data.raw_response || data.bugfix_text || "";
      document.getElementById("bugfix-empty").classList.add("d-none");
      renderTextResultCard(
        document.getElementById("bugfix-result"),
        "診斷結果",
        bugfixText,
      );
    } catch (e) {
      showError("bugfix-error", e.message || "發生錯誤。");
    } finally {
      hideLoading();
      btn.disabled = false;
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  setupReviewForm();
  setupBugfixForm();
});
