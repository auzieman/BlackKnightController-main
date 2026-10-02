(function () {
    const KEY = "bkc-theme";
    const ALLOWED = ["blackknight-dark", "auzietek-light"];
    const ALIAS = {
        "blackknight-light": "auzietek-light",
        "lancelot-light": "auzietek-light",
        "lancelot-dark": "blackknight-dark",
        dark: "blackknight-dark",
        light: "auzietek-light",
    };
    const LABELS = {
        "blackknight-dark": "BlackKnight",
        "auzietek-light": "Auzietek · Lancelot",
    };
    const BRAND = {
        "blackknight-dark": {
            eyebrow: "BlackKnightController CE",
            title: "Resource Ops",
            chip: "Graph-linked console",
        },
        "auzietek-light": {
            eyebrow: "Auzietek",
            title: "BlackKnightController",
            chip: "Lancelot · Resource Ops",
        },
    };

    function normalize(value) {
        const raw = String(value || "").trim();
        const mapped = ALIAS[raw] || raw;
        return ALLOWED.includes(mapped) ? mapped : "blackknight-dark";
    }

    function currentTheme() {
        return normalize(document.documentElement.getAttribute("data-theme"));
    }

    function applyBrand(theme) {
        const brand = BRAND[theme] || BRAND["blackknight-dark"];
        const eyebrow = document.querySelector("[data-brand-eyebrow]");
        const title = document.querySelector("[data-brand-title]");
        const chip = document.querySelector("[data-brand-chip]");
        if (eyebrow) eyebrow.textContent = brand.eyebrow;
        if (title) title.textContent = brand.title;
        if (chip) chip.textContent = brand.chip;
    }

    function syncSwitch(root, theme) {
        const label = root.querySelector("[data-theme-label]");
        const toggle = root.querySelector(".theme-switch-toggle");
        if (label) label.textContent = LABELS[theme] || LABELS["blackknight-dark"];
        if (toggle) toggle.title = "Theme: " + (LABELS[theme] || LABELS["blackknight-dark"]);
        root.querySelectorAll(".theme-option").forEach((option) => {
            option.setAttribute("aria-selected", option.getAttribute("data-theme-value") === theme ? "true" : "false");
        });
        if (toggle) toggle.setAttribute("aria-expanded", root.getAttribute("data-open") === "true" ? "true" : "false");
    }

    function closeAll() {
        document.querySelectorAll("[data-theme-switch]").forEach((root) => {
            root.removeAttribute("data-open");
            const menu = root.querySelector(".theme-menu");
            if (menu) menu.hidden = true;
            const toggle = root.querySelector(".theme-switch-toggle");
            if (toggle) toggle.setAttribute("aria-expanded", "false");
        });
    }

    function setTheme(theme) {
        const next = normalize(theme);
        document.documentElement.setAttribute("data-theme", next);
        try {
            localStorage.setItem(KEY, next);
        } catch (err) {
            // Storage can be blocked; theme still applies for this page.
        }
        applyBrand(next);
        document.querySelectorAll("[data-theme-switch]").forEach((root) => syncSwitch(root, next));
        document.querySelectorAll("[data-theme-select]").forEach((select) => { select.value = next; });
        document.dispatchEvent(new CustomEvent("bkc:themechange", { detail: { theme: next } }));
    }

    function boot() {
        setTheme(currentTheme());
        document.querySelectorAll("[data-theme-select]").forEach((select) => {
            select.addEventListener("change", () => setTheme(select.value));
        });
        window.addEventListener("storage", (event) => {
            if (event.key === KEY) setTheme(normalize(event.newValue));
        });
        document.querySelectorAll("[data-theme-switch]").forEach((root) => {
            const toggle = root.querySelector(".theme-switch-toggle");
            const menu = root.querySelector(".theme-menu");
            if (!toggle || !menu) return;
            toggle.addEventListener("click", function (event) {
                event.preventDefault();
                const open = root.getAttribute("data-open") === "true";
                closeAll();
                if (!open) {
                    root.setAttribute("data-open", "true");
                    menu.hidden = false;
                    toggle.setAttribute("aria-expanded", "true");
                }
            });
            root.querySelectorAll(".theme-option").forEach((option) => {
                option.addEventListener("click", function (event) {
                    event.preventDefault();
                    setTheme(option.getAttribute("data-theme-value"));
                    closeAll();
                });
            });
        });
        document.addEventListener("click", function (event) {
            if (!event.target.closest("[data-theme-switch]")) closeAll();
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape") closeAll();
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", boot);
    } else {
        boot();
    }
})();
