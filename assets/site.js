/* Menu button, theme button and copy button. No animation, no libraries. */
(function () {
  "use strict";
  var root = document.documentElement;

  var menu = document.querySelector(".menu-btn");
  var links = document.getElementById("menu");
  if (menu && links) {
    menu.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      menu.setAttribute("aria-expanded", String(open));
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && links.classList.contains("open")) {
        links.classList.remove("open");
        menu.setAttribute("aria-expanded", "false");
        menu.focus();
      }
    });
  }

  var theme = document.getElementById("themeToggle");
  function label() {
    theme.setAttribute("aria-label", root.getAttribute("data-theme") === "dark" ? "Switch to light theme" : "Switch to dark theme");
  }
  if (theme) {
    label();
    theme.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      label();
    });
  }

  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!navigator.clipboard) return;
      navigator.clipboard.writeText(btn.getAttribute("data-copy") || "").then(function () {
        var before = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(function () { btn.textContent = before; }, 1800);
      });
    });
  });
})();
