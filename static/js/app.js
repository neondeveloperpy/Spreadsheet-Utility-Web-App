// TabulaFlow front-end glue: toast notifications (driven by htmx's
// HX-Trigger header), drag-and-drop upload dropzones, and browser-storage
// Settings persistence (Chart of Accounts + Invoice Branding, no database).

(function () {
  "use strict";

  var SETTINGS_KEY = "tabulaflow_settings_v1";

  function readStoredSettings() {
    try {
      var raw = window.localStorage.getItem(SETTINGS_KEY);
      if (!raw) return null;
      return JSON.parse(raw);
    } catch (e) {
      return null;
    }
  }

  function writeStoredSettings(obj) {
    try {
      window.localStorage.setItem(SETTINGS_KEY, JSON.stringify(obj));
      return true;
    } catch (e) {
      return false;
    }
  }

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

  // --- Inject stored settings into tool forms -----------------------------
  function syncSettingsInputs() {
    var raw = "";
    try {
      raw = window.localStorage.getItem(SETTINGS_KEY) || "";
    } catch (e) {
      raw = "";
    }
    document.querySelectorAll('input[data-settings-input="1"]').forEach(function (inp) {
      inp.value = raw;
    });
  }

  document.body.addEventListener("htmx:configRequest", function (evt) {
    if (evt.detail && evt.detail.parameters && Object.prototype.hasOwnProperty.call(evt.detail.parameters, "settings_json")) {
      try {
        evt.detail.parameters.settings_json = window.localStorage.getItem(SETTINGS_KEY) || "";
      } catch (e) {}
    }
  });

  // --- Settings page wiring -----------------------------------------------
  function setupSettingsPage() {
    var form = document.getElementById("tabulaflow-settings-form");
    if (!form || form.dataset.settingsBound) return;
    form.dataset.settingsBound = "1";

    var defaults = {};
    try {
      defaults = JSON.parse(form.dataset.defaultSettings || "{}");
    } catch (e) {
      defaults = {};
    }

    function applyToForm(settingsObj) {
      form.querySelectorAll("[data-setting-section][data-setting-key]").forEach(function (el) {
        var sec = el.dataset.settingSection;
        var key = el.dataset.settingKey;
        var val = settingsObj && settingsObj[sec] && settingsObj[sec][key];
        if (typeof val === "string") {
          el.value = val;
        }
      });
    }

    function collectFromForm() {
      var out = { version: 1, coa: {}, branding: {} };
      form.querySelectorAll("[data-setting-section][data-setting-key]").forEach(function (el) {
        var sec = el.dataset.settingSection;
        var key = el.dataset.settingKey;
        if (!out[sec]) out[sec] = {};
        out[sec][key] = el.value;
      });
      return out;
    }

    function setStatus(msg, isError) {
      var status = document.getElementById("settings-status-msg");
      if (status) {
        status.textContent = msg;
        status.className = "text-sm font-medium ml-auto " + (isError ? "text-red-700" : "text-emerald-700");
      }
      showToast({ message: msg, type: isError ? "error" : "success" });
    }

    var stored = readStoredSettings();
    if (stored) {
      applyToForm(stored);
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var current = collectFromForm();
      if (writeStoredSettings(current)) {
        setStatus("Settings saved in browser storage.", false);
      } else {
        setStatus("Could not save to browser localStorage.", true);
      }
    });

    var exportBtn = document.getElementById("settings-export-json");
    if (exportBtn) {
      exportBtn.addEventListener("click", function () {
        var current = collectFromForm();
        writeStoredSettings(current);
        var blob = new Blob([JSON.stringify(current, null, 2)], { type: "application/json" });
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = "tabulaflow-settings.json";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        setStatus("Downloaded tabulaflow-settings.json.", false);
      });
    }

    var importInput = document.getElementById("settings-import-json");
    if (importInput) {
      importInput.addEventListener("change", function () {
        var file = importInput.files && importInput.files[0];
        if (!file) return;
        var reader = new FileReader();
        reader.onload = function () {
          try {
            var parsed = JSON.parse(String(reader.result || "{}"));
            if (!parsed || typeof parsed !== "object") throw new Error("Invalid JSON");
            applyToForm(parsed);
            writeStoredSettings(collectFromForm());
            setStatus("Imported settings from " + file.name + ".", false);
          } catch (err) {
            setStatus("Invalid settings JSON file.", true);
          }
          importInput.value = "";
        };
        reader.readAsText(file);
      });
    }

    var resetBtn = document.getElementById("settings-reset-defaults");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        applyToForm(defaults);
        try {
          window.localStorage.removeItem(SETTINGS_KEY);
        } catch (e) {}
        setStatus("Reset settings to defaults.", false);
      });
    }
  }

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

  function onReady() {
    setupDropzones();
    syncSettingsInputs();
    setupSettingsPage();
  }

  document.addEventListener("DOMContentLoaded", onReady);
  document.body.addEventListener("htmx:afterSwap", onReady);
})();
