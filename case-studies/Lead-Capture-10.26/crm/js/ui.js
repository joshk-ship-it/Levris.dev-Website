/**
 * ui.js — reusable UI building blocks: loading/empty/error state blocks,
 * toasts, and the generic confirm modal. No page-specific logic.
 */
window.CRM = window.CRM || {};

CRM.ui = (function () {
  var u = CRM.utils;

  function loadingBlock(message) {
    return (
      '<div class="state-block" role="status">' +
      '<div class="spinner" aria-hidden="true"></div>' +
      '<p class="state-block__text">' + u.escapeHtml(message || "Loading...") + "</p>" +
      "</div>"
    );
  }

  function emptyBlock(title, text) {
    return (
      '<div class="state-block">' +
      '<p class="state-block__title">' + u.escapeHtml(title) + "</p>" +
      (text ? '<p class="state-block__text">' + u.escapeHtml(text) + "</p>" : "") +
      "</div>"
    );
  }

  /** errorBlock renders a real failure state. retryId, when given, is the
   * id to attach a click handler to via attachRetry() after insertion. */
  function errorBlock(message, retryId) {
    return (
      '<div class="state-block state-block--error" role="alert">' +
      '<p class="state-block__title">Something went wrong</p>' +
      '<p class="state-block__text">' + u.escapeHtml(message) + "</p>" +
      (retryId ? '<button type="button" class="btn btn--secondary btn--sm" id="' + retryId + '">Retry</button>' : "") +
      "</div>"
    );
  }

  /** Normalize a failed CRM.api result into a human-readable message. */
  function describeFailure(result, fallback) {
    if (!result) return fallback || "Something went wrong.";
    if (result.networkError) {
      return "Couldn't reach the server. Check that the backend is running and reachable, then try again.";
    }
    if (result.status === 404) {
      return (result.body && result.body.message) || "Not found.";
    }
    if (result.body && result.body.message) return result.body.message;
    if (result.status) return "Server returned an unexpected response (status " + result.status + ").";
    return fallback || "Something went wrong.";
  }

  function toast(type, message) {
    var container = u.qs("#toastContainer");
    if (!container) return;
    var node = document.createElement("div");
    node.className = "toast toast--" + (type === "success" ? "success" : "error");
    node.textContent = message;
    container.appendChild(node);
    setTimeout(function () {
      if (node.parentNode) node.parentNode.removeChild(node);
    }, 5000);
  }

  /** Generic confirm modal. onConfirm is called if the user confirms;
   * nothing happens (no API call) until that callback fires. */
  function confirm(options, onConfirm) {
    var overlay = u.qs("#modalOverlay");
    var titleEl = u.qs("#modalTitle");
    var bodyEl = u.qs("#modalBody");
    var confirmBtn = u.qs("#modalConfirmBtn");
    var cancelBtn = u.qs("#modalCancelBtn");
    if (!overlay) return;

    titleEl.textContent = options.title || "Are you sure?";
    bodyEl.textContent = options.body || "";
    confirmBtn.textContent = options.confirmLabel || "Confirm";
    confirmBtn.className = "btn " + (options.danger ? "btn--danger" : "btn--primary");

    function close() {
      overlay.setAttribute("hidden", "");
      confirmBtn.removeEventListener("click", handleConfirm);
      cancelBtn.removeEventListener("click", handleCancel);
      overlay.removeEventListener("click", handleOverlayClick);
    }
    function handleConfirm() {
      close();
      onConfirm();
    }
    function handleCancel() {
      close();
    }
    function handleOverlayClick(evt) {
      if (evt.target === overlay) close();
    }

    confirmBtn.addEventListener("click", handleConfirm);
    cancelBtn.addEventListener("click", handleCancel);
    overlay.addEventListener("click", handleOverlayClick);
    overlay.removeAttribute("hidden");
  }

  return {
    loadingBlock: loadingBlock,
    emptyBlock: emptyBlock,
    errorBlock: errorBlock,
    describeFailure: describeFailure,
    toast: toast,
    confirm: confirm,
  };
})();
