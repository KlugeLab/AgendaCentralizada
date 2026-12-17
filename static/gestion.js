"use strict";
const id = (s) => document.getElementById(s);
for (const a of document.querySelectorAll("nav a")) {
  if (a.pathname !== "/" && location.pathname.startsWith(a.pathname)) {
    a.classList.add("actual");
    a.setAttribute("aria-current", "page");
  }
}
for (const b of document.querySelectorAll("[data-confirmar]")) {
  b.onclick = () => confirm(b.dataset.confirmar);
}
if (id("llamada")) {
  function reserva() {
    const oculto = id("id_resultado").value !== "cita";
    id("reservar").hidden = oculto;
    id("reservar").disabled = oculto;
  }
  id("id_resultado").addEventListener("change", reserva);
  reserva();
}
if (id("gps")) {
  const aviso = id("aviso-geo");
  id("gps").onclick = () => {
    if (!navigator.geolocation || !window.isSecureContext) {
      aviso.textContent =
        "Se requiere HTTPS o acceso local. También puedes escribir las coordenadas.";
      return;
    }
    aviso.textContent = "Obteniendo ubicación…";
    navigator.geolocation.getCurrentPosition(
      (p) => {
        id("id_latitud").value = p.coords.latitude.toFixed(6);
        id("id_longitud").value = p.coords.longitude.toFixed(6);
        aviso.textContent =
          "Precisión aproximada de " +
          Math.ceil(p.coords.accuracy) +
          " m. Confirma con Guardar ubicación.";
      },
      () => {
        aviso.textContent =
          "No se pudo usar el GPS. Revisa los permisos o captura las coordenadas a mano.";
      },
      { enableHighAccuracy: true, maximumAge: 0, timeout: 15000 },
    );
  };
}
if (id("ficha")) {
  let turno = 0;
  async function zona() {
    const i = ++turno;
    const q = new URLSearchParams({
      municipio: id("id_municipio").value,
      seccion: id("id_seccion").value,
    });
    const resultado = id("resultado-zona");
    try {
      const r = await (await fetch("/gestion/distrito/?" + q)).json();
      if (i === turno)
        resultado.textContent = r.distrito
          ? r.distrito + " · " + r.fuente
          : "Sin coincidencia. Revisa el municipio y la sección.";
    } catch {
      resultado.textContent = "Comprueba la conexión y vuelve a intentarlo.";
    }
  }
  id("id_municipio").onchange = id("id_seccion").onchange = zona;
  zona();
  let timer;
  for (const campo of ["nombres", "paterno", "materno", "nacimiento"]) {
    id("id_" + campo).oninput = () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const datos = new FormData();
        for (const nombre of [
          "nombres",
          "paterno",
          "materno",
          "nacimiento",
          "csrfmiddlewaretoken",
        ])
          datos.append(nombre, id("ficha").elements[nombre].value);
        try {
          const r = await (
            await fetch("/gestion/propuesta/", { method: "POST", body: datos })
          ).json();
          id("sugerida-curp").textContent = r.curp;
          id("sugerido-rfc").textContent = r.rfc;
        } catch {
          id("sugerida-curp").textContent = id("sugerido-rfc").textContent =
            "Revisa al guardar.";
        }
      }, 350);
    };
  }
}
if (id("carga")) {
  const form = id("carga"),
    archivo = form.elements.archivo;
  archivo.onchange = () => {
    id("previa").replaceChildren();
    id("revisar").hidden = false;
  };
  form.onsubmit = async (e) => {
    if (form.elements.firma) return;
    e.preventDefault();
    const datos = new FormData(form);
    archivo.disabled = id("revisar").disabled = true;
    try {
      const r = await fetch(form.action, {
        method: "POST",
        body: datos,
        headers: { "X-Preview": "1" },
      });
      const html = await r.text();
      const doc = new DOMParser().parseFromString(html, "text/html");
      if (r.ok && doc.querySelector("input[name=firma]")) {
        id("previa").replaceChildren(...doc.body.childNodes);
        id("revisar").hidden = true;
      } else
        id("previa").textContent =
          doc.querySelector(".aviso.error")?.textContent ||
          "Archivo incompatible o sesión vencida.";
    } catch {
      id("previa").textContent = "No se pudo procesar. Revisa la conexión.";
    } finally {
      archivo.disabled = id("revisar").disabled = false;
    }
  };
}
