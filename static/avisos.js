// Aviso de reunión: unos minutos antes aparece un mensaje con el nombre y la hora, con un sonido suave.
(function () {
  var raiz = document.documentElement,
    url = raiz.dataset.avisos,
    uid = raiz.dataset.uid;
  if (!url) return;
  var MINUTOS_ANTES = 5;
  var K = function (n) {
    return "av-" + uid + "-" + n;
  };
  function leer(n) {
    try {
      return localStorage.getItem(K(n));
    } catch (e) {
      return null;
    }
  }
  function guardar(n, v) {
    try {
      localStorage.setItem(K(n), v);
    } catch (e) {}
  }

  // El navegador solo deja sonar el audio después de que la persona toca algo en la página.
  var audio = null;
  function prepararAudio() {
    try {
      var A = window.AudioContext || window.webkitAudioContext;
      if (A) {
        audio = audio || new A();
        if (audio.state === "suspended") audio.resume();
      }
    } catch (e) {}
  }
  ["click", "keydown", "touchstart"].forEach(function (ev) {
    document.addEventListener(ev, prepararAudio, { passive: true });
  });
  function sonido() {
    prepararAudio();
    if (!audio || audio.state !== "running") return;
    [
      [880, 0],
      [1175, 0.22],
      [880, 0.44],
    ].forEach(function (n) {
      var o = audio.createOscillator(),
        g = audio.createGain(),
        t = audio.currentTime + n[1];
      o.type = "sine";
      o.frequency.value = n[0];
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.25, t + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.3);
      o.connect(g);
      g.connect(audio.destination);
      o.start(t);
      o.stop(t + 0.32);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var cont = document.getElementById("toasts"),
      lista = document.getElementById("av-lista"),
      nCampana = document.getElementById("campana-n"),
      sw = document.getElementById("av-on"),
      swSon = document.getElementById("av-son"),
      bNotif = document.getElementById("av-notif");
    var activos = leer("off") !== "1",
      conSonido = leer("mudo") !== "1";
    sw.checked = activos;
    swSon.checked = conSonido;
    sw.addEventListener("change", function () {
      activos = sw.checked;
      guardar("off", activos ? "0" : "1");
    });
    swSon.addEventListener("change", function () {
      conSonido = swSon.checked;
      guardar("mudo", conSonido ? "0" : "1");
      if (conSonido) sonido();
    });

    function actualizarBotonNotif() {
      bNotif.hidden = !("Notification" in window) || Notification.permission !== "default";
    }
    actualizarBotonNotif();
    bNotif.addEventListener("click", function () {
      Notification.requestPermission().then(actualizarBotonNotif);
    });

    function esc(t) {
      var d = document.createElement("div");
      d.textContent = t;
      return d.innerHTML;
    }
    function cuando(n) {
      return n <= 0
        ? "ahora"
        : n === 1
          ? "en 1 minuto"
          : n < 60
            ? "en " + n + " minutos"
            : "en " + Math.floor(n / 60) + " h " + (n % 60 ? (n % 60) + " min" : "");
    }

    function toast(html) {
      while (cont.children.length >= 3) cont.removeChild(cont.firstChild);
      var t = document.createElement("div");
      t.className = "toast";
      t.innerHTML =
        '<span class="toast-ico" aria-hidden="true">⏰</span><span class="toast-txt">' +
        html +
        '</span><button type="button" aria-label="Cerrar">×</button>';
      t.querySelector("button").addEventListener("click", function () {
        t.remove();
      });
      cont.appendChild(t);
      setTimeout(function () {
        t.classList.add("sale");
        setTimeout(function () {
          t.remove();
        }, 400);
      }, 20000);
    }

    function pintar(d) {
      var prox = d.proximas;
      lista.innerHTML = prox.length
        ? prox
            .map(function (p) {
              return (
                '<div class="av-item' +
                (p.en_min <= MINUTOS_ANTES ? " pronto" : "") +
                '"><b>' +
                p.hora +
                "</b><span>" +
                esc(p.nombre) +
                "<small>" +
                cuando(p.en_min) +
                "</small></span></div>"
              );
            })
            .join("")
        : '<p class="av-vacio">No hay más reuniones por iniciar hoy.</p>';
      var n = prox.filter(function (p) {
        return p.en_min <= 30;
      }).length;
      nCampana.hidden = !n;
      nCampana.textContent = n;
    }

    function avisar(d) {
      if (!activos) return;
      d.proximas.forEach(function (p) {
        var clave = "av-" + d.hoy + "-" + p.id;
        if (p.en_min > MINUTOS_ANTES || leer(clave)) return;
        guardar(clave, "1");
        toast(
          "Reunión a las <b>" +
            p.hora +
            "</b><br>" +
            esc(p.nombre) +
            " · <small>comienza " +
            cuando(p.en_min) +
            "</small>",
        );
        if (conSonido) sonido();
        try {
          if ("Notification" in window && Notification.permission === "granted")
            new Notification("Reunión a las " + p.hora, {
              body: p.nombre,
              tag: "reunion-" + p.id,
              silent: !conSonido ? true : false,
            });
        } catch (e) {}
      });
    }

    function consultar() {
      fetch(url, { credentials: "same-origin", headers: { Accept: "application/json" } })
        .then(function (r) {
          return r.ok ? r.json() : null;
        })
        .then(function (d) {
          if (d) {
            pintar(d);
            avisar(d);
          }
        })
        .catch(function () {});
    }
    consultar();
    setInterval(consultar, 30000);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) consultar();
    });
  });
})();
