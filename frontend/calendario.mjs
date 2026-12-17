export const pad = (n) => String(n).padStart(2, "0");
export function clock() {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Merida",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date());
  const p = Object.fromEntries(parts.map((x) => [x.type, x.value]));
  return {
    today: p.year + "-" + p.month + "-" + p.day,
    time: p.hour + ":" + p.minute,
  };
}
export const date = (s) => new Date(s + "T12:00:00Z");
export const day = (s, delta = 0) =>
  new Date(+date(s) + delta * 86400000).toISOString().slice(0, 10);
export const monday = (s) => day(s, -((date(s).getUTCDay() + 6) % 7));
export const part = (s, opts) =>
  new Intl.DateTimeFormat("es-MX", { ...opts, timeZone: "UTC" }).format(
    date(s),
  );
export const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
export const month = (s) =>
  cap(part(s, { month: "long" })) + " " + s.slice(0, 4);
export const shift = (s, n) => {
  const t = date(s.slice(0, 8) + "01");
  t.setUTCMonth(t.getUTCMonth() + n);
  return t.toISOString().slice(0, 10);
};
export const minutes = (s) =>
  Number(s.slice(0, 2)) * 60 + Number(s.slice(3, 5));
export const fmt = (n) => pad(Math.floor(n / 60)) + ":" + pad(n % 60);
export const range = (n) => Array.from({ length: n }, (_, i) => i);
export const states = {
  pendiente: "Por confirmar",
  confirmada: "Confirmada",
  realizada: "Validada",
  no_asistio: "No asistió",
  cancelada: "Cancelada",
};
export function clash(events, m) {
  return events.some(
    (x) =>
      x.id !== m.id &&
      x.equipo === m.equipo &&
      x.fecha === m.fecha &&
      x.estado !== "cancelada" &&
      m.inicio < x.fin &&
      m.fin > x.inicio,
  );
}
export function days(s) {
  const first = s.slice(0, 8) + "01",
    start = monday(first),
    last = day(shift(s, 1), -1);
  return range(
    7 * Math.ceil(((date(last) - date(start)) / 86400000 + 1) / 7),
  ).map((i) => day(start, i));
}

// Partición de los intervalos por sus límites exactos. Una franja puede
// pertenecer a varios horarios activos, en cuyo caso se solicita elegir.
export function tramos(slots, fecha, ahora) {
  const activos = slots.filter(
    (h) => h.activo && fecha + " " + h.inicio > ahora.today + " " + ahora.time,
  );
  const marcas = [...new Set(activos.flatMap((h) => [h.inicio, h.fin]))].sort();
  return marcas
    .slice(0, -1)
    .map((inicio, i) => ({
      inicio,
      fin: marcas[i + 1],
      opciones: activos
        .filter((h) => h.inicio <= inicio && h.fin > inicio)
        .sort(
          (a, b) =>
            b.inicio.localeCompare(a.inicio) || a.fin.localeCompare(b.fin),
        ),
    }))
    .filter((t) => t.opciones.length);
}

export const tonos = {
  "#7652df": "Violeta",
  "#267cde": "Azul",
  "#159876": "Verde esmeralda",
  "#e67d30": "Naranja",
  "#d5477a": "Rosa",
  "#07899d": "Turquesa",
  "#98723b": "Café",
  "#625f76": "Gris",
  "#6d5bd0": "Morado",
  "#2f80d1": "Azul",
  "#2e9e68": "Verde",
  "#8aa30f": "Verde oliva",
  "#d6a300": "Dorado",
  "#e0782b": "Naranja",
  "#d6457a": "Rosa",
  "#a84fcf": "Púrpura",
  "#3a9aa3": "Turquesa",
  "#ff0000": "Rojo",
  "#00ff00": "Verde lima",
  "#0000ff": "Azul intenso",
  "#ffffff": "Blanco",
  "#000000": "Negro",
  "#800020": "Guinda",
  "#ffdc00": "Amarillo",
  "#008000": "Verde oscuro",
  "#ff69b4": "Rosa intenso",
  "#800080": "Morado oscuro",
  "#ffa500": "Naranja claro",
  "#00ffff": "Cian",
  "#000080": "Azul marino",
  "#888888": "Gris medio",
};
export function nombreColor(hex) {
  const rgb = (s) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16));
  const v = rgb(hex);
  const distance = (s) => rgb(s).reduce((a, x, i) => a + (x - v[i]) ** 2, 0);
  const key = Object.keys(tonos).sort((a, b) => distance(a) - distance(b))[0];
  return tonos[key];
}

// Turnos de sesenta minutos dentro del mismo día, con inicio en punto.
export const horaCompleta = ({ inicio, fin }) =>
  typeof inicio === "string" &&
  /^(?:[01]\d|2[0-2]):00$/.test(inicio) &&
  fin === fmt(minutes(inicio) + 60);
export const horaCivil = (h) => {
  const n = Number(h.slice(0, 2));
  return (n % 12 || 12) + h.slice(2) + (n < 12 ? " a. m." : " p. m.");
};
export const etiquetaTurno = (h) =>
  horaCivil(h.inicio) + " – " + horaCivil(h.fin);

export function ocultosIniciales(data) {
  if (!data?.me || data.admin) return [];
  return data.teams.filter((d) => d.id !== data.me.equipo).map((d) => d.id);
}
