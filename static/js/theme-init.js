(function () {
            var KEY = "bkc-theme";
            var ALLOWED = ["blackknight-dark", "auzietek-light"];
            var ALIAS = {
                "blackknight-light": "auzietek-light",
                "lancelot-light": "auzietek-light",
                "lancelot-dark": "blackknight-dark",
                dark: "blackknight-dark",
                light: "auzietek-light"
            };
            var theme = "blackknight-dark";
            try { theme = localStorage.getItem(KEY) || theme; } catch (err) {}
            theme = ALIAS[theme] || theme;
            if (ALLOWED.indexOf(theme) < 0) theme = "blackknight-dark";
            document.documentElement.setAttribute("data-theme", theme);
        })();
