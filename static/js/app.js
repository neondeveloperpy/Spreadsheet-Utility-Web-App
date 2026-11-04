// TabulaFlow front-end glue: toast notifications (driven by htmx's
// HX-Trigger header) and drag-and-drop support for upload dropzones.

(function () {
  "use strict";

  function showToast(detail) {
    var root = document.getElementById("toast-root");
    if (!root || !detail || !detail.message) return;

    var el = document.createElement("div");
    var kind = detail.type === "error" ? "toast-error" : "toast-success";
    el.className = "toast " + kind;

    var icon = document.createElement("span");
    icon.textContent = detail.type === "error" ? "⚠️" : "✅";

    var text = document.createElement("span");
    text.textContent = detail.message;

    var close = document.createElement("span");
    close.className = "toast-close";
    close.textContent = "✕";
    close.addEventListener("click", function () { dismiss(el); });

    el.appendChild(icon);
    el.appendChild(text);
    el.appendChild(close);
    root.appendChild(el);

    setTimeout(function () { dismiss(el); }, 5000);
  }

  function dismiss(el) {
    if (!el || !el.parentNode) return;
    el.classList.add("toast-leaving");
    setTimeout(function () {
      if (el.parentNode) el.parentNode.removeChild(el);
    }, 150);
  }

  document.body.addEventListener("toast", function (evt) {
    showToast(evt.detail && evt.detail.value ? evt.detail.value : evt.detail);
  });

  // --- Drag & drop for upload dropzones -----------------------------------
  function setupDropzones() {
    document.querySelectorAll(".dropzone").forEach(function (zone) {
      if (zone.dataset.dndBound) return;
      zone.dataset.dndBound = "1";

      var input = zone.querySelector('input[type="file"]');
      if (!input) return;

      ["dragenter", "dragover"].forEach(function (evtName) {
        zone.addEventListener(evtName, function (e) {
          e.preventDefault();
          e.stopPropagation();
          zone.classList.add("dropzone-active");
        });
      });

      ["dragleave", "drop"].forEach(function (evtName) {
        zone.addEventListener(evtName, function (e) {
          e.preventDefault();
          e.stopPropagation();
          zone.classList.remove("dropzone-active");
        });
      });

      zone.addEventListener("drop", function (e) {
        var files = e.dataTransfer && e.dataTransfer.files;
        if (!files || !files.length) return;
        input.files = files;
        input.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
  }

  document.addEventListener("DOMContentLoaded", setupDropzones);
  // Re-bind after htmx swaps in a fresh dropzone (e.g. after an error).
  document.body.addEventListener("htmx:afterSwap", setupDropzones);
})();
