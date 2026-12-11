(function () {
  var modes = ["auto", "light", "dark"];
  var icons = { auto: "◐", light: "○", dark: "●" };
  var labels = { auto: "Automatisch", light: "Hell", dark: "Dunkel" };
  var btn = document.getElementById("themeBtn");
  var mode = "auto";
  try { var s = localStorage.getItem("theme"); if (modes.indexOf(s) > 0) mode = s; } catch (e) {}

  function apply() {
    if (mode === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = mode;
    btn.textContent = icons[mode];
    btn.title = "Farbschema: " + labels[mode];
    btn.setAttribute("aria-label", "Farbschema: " + labels[mode]);
  }

  btn.addEventListener("click", function () {
    mode = modes[(modes.indexOf(mode) + 1) % modes.length];
    try { if (mode === "auto") localStorage.removeItem("theme"); else localStorage.setItem("theme", mode); } catch (e) {}
    apply();
  });
  apply();
})();
