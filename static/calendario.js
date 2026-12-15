// El calendario clásico solo ofrece los horarios activos a partir de su hora real.
const turnos = JSON.parse(
  document.getElementById("turnos-activos")?.textContent || "[]",
);
const reloj = () =>
  Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/Merida",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(new Date())
      .map((p) => [p.type, p.value]),
  );
const minutos = (h) => Number(h.slice(0, 2)) * 60 + Number(h.slice(3));
function prepararTurnos() {
  const r = reloj(),
    ahora =
      r.year + "-" + r.month + "-" + r.day + " " + r.hour + ":" + r.minute;
  for (const col of document.querySelectorAll(".tg-col[data-dia]")) {
    col.querySelectorAll(".franja-disponible").forEach((b) => b.remove());
    const fecha = col.dataset.dia;
    const disponibles = turnos.filter((h) => fecha + " " + h.inicio > ahora);
    const marcas = [
      ...new Set(disponibles.flatMap((h) => [h.inicio, h.fin])),
    ].sort();
    for (const [i, inicio] of marcas.slice(0, -1).entries()) {
      const opciones = disponibles.filter(
        (h) => h.inicio <= inicio && h.fin > inicio,
      );
      if (!opciones.length) continue;
      const b = document.createElement("button");
      b.type = "button";
      b.className = "franja-disponible";
      b.textContent = "+ " + inicio;
      b.setAttribute(
        "aria-label",
        "Registrar el " + fecha + " de " + inicio + " a " + marcas[i + 1],
      );
      b.style.top =
        ((minutos(inicio) / 60 - Number(col.dataset.h0)) * 100) /
          Number(col.dataset.nh) +
        "%";
      b.style.height =
        ((minutos(marcas[i + 1]) - minutos(inicio)) * 100) /
          (Number(col.dataset.nh) * 60) +
        "%";
      b.onclick = () => {
        const go = (id) =>
          location.assign("/nuevo/?fecha=" + fecha + "&turno=" + id);
        if (opciones.length === 1) return go(opciones[0].id);
        const dialog = document.createElement("dialog");
        const title = document.createElement("h2");
        title.textContent = "Elegir horario activo";
        dialog.append(title);
        for (const h of opciones) {
          const pick = document.createElement("button");
          pick.className = "boton";
          pick.textContent = h.inicio + " – " + h.fin;
          pick.onclick = () => go(h.id);
          dialog.append(pick);
        }
        const close = document.createElement("button");
        close.textContent = "Cancelar";
        close.className = "boton claro";
        close.onclick = () => dialog.close();
        dialog.append(close);
        document.body.append(dialog);
        dialog.onclose = () => dialog.remove();
        dialog.showModal();
      };
      col.append(b);
    }
  }
}
prepararTurnos();
setInterval(prepararTurnos, 30000);
// Columna de hoy: línea de "ahora" y horas que ya pasaron (estilo en 12-acabados.css).
function marcarAhora() {
  const columna = document.querySelector(".tg-col.es-hoy-col");
  if (!columna) return;
  const ahora = reloj();
  const h0 = +columna.dataset.h0;
  const nh = +columna.dataset.nh;
  const horas = Number(ahora.hour) + Number(ahora.minute) / 60 - h0;
  const parte = Math.max(0, Math.min(1, horas / nh));

  let pasado = columna.querySelector(".tg-pasado");
  let linea = columna.querySelector(".tg-ahora");
  if (!pasado) {
    pasado = document.createElement("div");
    pasado.className = "tg-pasado";
    linea = document.createElement("div");
    linea.className = "tg-ahora";
    columna.prepend(pasado);
    columna.appendChild(linea);
  }
  pasado.style.height = parte * 100 + "%";
  linea.style.top = parte * 100 + "%";
  linea.hidden = horas < 0 || horas > nh; // fuera del horario visible
}
marcarAhora();
setInterval(marcarAhora, 60000);

// Al abrir, baja hasta la primera reunión.
const rejilla = document.getElementById("rejilla");
if (rejilla) {
  const primera = rejilla.querySelector(".turno");
  rejilla.scrollTop = primera ? Math.max(0, primera.offsetTop - 40) : 0;
}

// Atajos de teclado: D, W, M, Y, A cambian de vista.
document.addEventListener("keydown", (e) => {
  if (
    e.ctrlKey ||
    e.metaKey ||
    e.altKey ||
    e.target.matches("input, select, textarea")
  )
    return;
  const enlace = document.querySelector(
    '.vistas a[data-tecla="' + e.key.toUpperCase() + '"]',
  );
  if (enlace) location.href = enlace.href;
});
