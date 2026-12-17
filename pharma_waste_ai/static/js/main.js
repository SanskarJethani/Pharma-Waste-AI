/* ==========================================================================
   PHARMA WASTE AI — Shared Frontend Utilities & Human Review Handler
   ========================================================================== */

function toggleSidebar() {
    const sidebar = document.getElementById("sidebar");
    if (sidebar) {
        sidebar.classList.toggle("open");
    }
}

function showToast(message, isError = false) {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = "toast" + (isError ? " toast-error" : "");
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 3800);
}

async function apiJson(url, options = {}) {
    const config = {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options,
    };
    const response = await fetch(url, config);
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || `Request failed (${response.status})`);
    }
    return data;
}

/* Human Review Modal State */
let pendingReviewContext = null;

function openReviewModal(entityType, recordId, decision, codeLabel) {
    pendingReviewContext = { entityType, recordId, decision };
    const modal = document.getElementById("review-modal");
    const title = document.getElementById("review-modal-title");
    const noteInput = document.getElementById("review-modal-note");
    const submitBtn = document.getElementById("review-modal-submit");

    title.textContent = `${decision === "Confirmed" ? "Confirm" : "Reject"} Result: ${codeLabel}`;
    noteInput.value = "";
    submitBtn.textContent = decision === "Confirmed" ? "Save Confirmation" : "Save Rejection";
    submitBtn.className = decision === "Confirmed" ? "btn btn-primary" : "btn btn-reject";
    modal.classList.add("open");
    noteInput.focus();
}

function closeReviewModal() {
    pendingReviewContext = null;
    const modal = document.getElementById("review-modal");
    if (modal) modal.classList.remove("open");
}

async function submitReviewModal() {
    if (!pendingReviewContext) return;
    const { entityType, recordId, decision } = pendingReviewContext;
    const note = document.getElementById("review-modal-note").value.trim();

    try {
        const res = await apiJson("/api/review", {
            method: "POST",
            body: JSON.stringify({
                entity_type: entityType,
                record_id: recordId,
                decision: decision,
                note: note,
            }),
        });

        const review = res.review;
        const statusCell = document.getElementById(`review-status-${entityType}-${recordId}`);
        if (statusCell) {
            const badgeClass =
                review.review_status === "Confirmed"
                    ? "badge-confirmed"
                    : review.review_status === "Rejected"
                    ? "badge-rejected"
                    : "badge-pending";
            statusCell.innerHTML = `
                <span class="badge ${badgeClass}">${review.review_status}</span>
                <div style="font-size:11px; color:var(--text-muted); margin-top:3px;">
                    by ${escapeHtml(review.reviewed_by)}
                </div>
            `;
        }
        closeReviewModal();
        showToast(`${review.code} marked as ${review.review_status} and logged.`);
    } catch (err) {
        showToast(err.message, true);
    }
}

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}
