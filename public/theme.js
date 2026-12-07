(() => {
  const storageKey = "kaoyan.exam.theme.v1";
  const modes = new Set(["system", "light", "dark"]);
  const labels = { system: "跟随系统", light: "浅色", dark: "深色" };
  const icons = { system: "◐", light: "☀", dark: "☾" };
  const nextMode = { system: "light", light: "dark", dark: "system" };
  const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");

  function readPreference() {
    try {
      const saved = localStorage.getItem(storageKey);
      if (modes.has(saved)) return saved;
    } catch {}
    return "system";
  }

  let preference = readPreference();
  function applyTheme() {
    document.documentElement.dataset.themePreference = preference;
    document.documentElement.dataset.theme = preference === "system"
      ? (systemTheme.matches ? "dark" : "light") : preference;
    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
      toggle.querySelector(".theme-toggle-icon").textContent = icons[preference];
      toggle.querySelector(".theme-toggle-label").textContent = labels[preference];
      toggle.title = `当前：${labels[preference]}；点击切换为${labels[nextMode[preference]]}`;
      toggle.setAttribute("aria-label", `外观：${labels[preference]}，点击切换为${labels[nextMode[preference]]}`);
    }
  }

  // Run in the head so the first paint uses the selected theme.
  applyTheme();
  systemTheme.addEventListener("change", () => {
    if (preference === "system") applyTheme();
  });
  window.addEventListener("storage", event => {
    if (event.key === storageKey || event.key === null) {
      preference = readPreference();
      applyTheme();
    }
  });

  function bindThemeToggle() {
    const toggle = document.getElementById("theme-toggle");
    if (!toggle) return;
    applyTheme();
    toggle.addEventListener("click", () => {
      preference = nextMode[preference];
      applyTheme();
      try { localStorage.setItem(storageKey, preference); } catch {}
    });
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindThemeToggle, { once: true });
  } else {
    bindThemeToggle();
  }
})();
