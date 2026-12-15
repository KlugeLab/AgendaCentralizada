// Color del sistema: cada persona elige el suyo y se guarda en su perfil (en el servidor).
(function () {
  var ORIGINAL = "#4b2e83";

  function aHsl(hex) {
    var r = parseInt(hex.slice(1, 3), 16) / 255,
      g = parseInt(hex.slice(3, 5), 16) / 255,
      b = parseInt(hex.slice(5, 7), 16) / 255;
    var max = Math.max(r, g, b),
      min = Math.min(r, g, b),
      l = (max + min) / 2,
      h = 0,
      s = 0,
      d = max - min;
    if (d) {
      s = d / (1 - Math.abs(2 * l - 1));
      if (max === r) h = ((g - b) / d) % 6;
      else if (max === g) h = (b - r) / d + 2;
      else h = (r - g) / d + 4;
      h = (h * 60 + 360) % 360;
    }
    return [h, s * 100, l * 100];
  }

  function aplicar(hex) {
    var c = aHsl(hex),
      h = c[0],
      s = Math.min(c[1], 85),
      l = Math.max(18, Math.min(c[2], 40)); // legible con texto blanco
    var raiz = document.documentElement.style;
    raiz.setProperty(
      "--uva",
      "hsl(" + h.toFixed(0) + " " + s.toFixed(0) + "% " + l.toFixed(0) + "%)",
    );
    raiz.setProperty("--menta", "hsl(" + ((h + 140) % 360).toFixed(0) + " 62% 82%)");
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta)
      meta.setAttribute(
        "content",
        getComputedStyle(document.documentElement).getPropertyValue("--uva"),
      );
  }

  var raizHtml = document.documentElement;
  function guardado() {
    var g = raizHtml.dataset.tema || "";
    return /^#[0-9a-f]{6}$/i.test(g) ? g : null;
  }
  function guardar(hex) {
    var url = raizHtml.dataset.guardar,
      t = document.querySelector("[name=csrfmiddlewaretoken]");
    if (!url || !t) return;
    var f = new FormData();
    f.append("color", hex || "");
    f.append("csrfmiddlewaretoken", t.value);
    fetch(url, { method: "POST", body: f, credentials: "same-origin" }).catch(function () {});
  }

  var inicial = guardado();
  if (inicial) aplicar(inicial);

  document.addEventListener("DOMContentLoaded", function () {
    var picker = document.getElementById("tema-color"),
      muestras = document.querySelectorAll("#muestras button");
    function marcar(hex) {
      muestras.forEach(function (b) {
        b.setAttribute(
          "aria-pressed",
          String(!!hex && b.dataset.color.toLowerCase() === hex.toLowerCase()),
        );
      });
      if (picker) picker.value = hex || ORIGINAL;
    }
    marcar(inicial);
    muestras.forEach(function (b) {
      b.addEventListener("click", function () {
        aplicar(b.dataset.color);
        guardar(b.dataset.color);
        marcar(b.dataset.color);
      });
    });
    if (picker) {
      picker.addEventListener("input", function () {
        aplicar(picker.value);
        marcar(picker.value);
      });
      picker.addEventListener("change", function () {
        guardar(picker.value);
      });
    }
    var reset = document.getElementById("tema-reset");
    if (reset)
      reset.addEventListener("click", function () {
        var r = document.documentElement.style;
        r.removeProperty("--uva");
        r.removeProperty("--menta");
        guardar(null);
        marcar(null);
        var meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute("content", ORIGINAL);
      });
    // los menús se cierran al tocar fuera o con Esc
    document.addEventListener("click", function (e) {
      document.querySelectorAll("details.menu[open]").forEach(function (d) {
        if (!d.contains(e.target)) d.removeAttribute("open");
      });
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape")
        document.querySelectorAll("details.menu[open]").forEach(function (d) {
          d.removeAttribute("open");
        });
    });
  });
})();
