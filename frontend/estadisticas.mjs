import { date, day } from "./calendario.mjs";

export const DIAS = 31;
const DIA_MS = 86400000;
const estados = ["realizada", "confirmada", "pendiente", "no_asistio"];
const numeros = new Intl.NumberFormat("es-MX");
export const numero = (n) => numeros.format(n);
export const porcentaje = (n, total) => {
  if (!n || !total) return "0%";
  if (n === total) return "100%";
  const value = (100 * n) / total;
  if (value < 0.1) return "<0.1%";
  if (value > 99.9) return ">99.9%";
  return value.toLocaleString("es-MX", { maximumFractionDigits: 1 }) + "%";
};
export const fechaCorta = (s) => s.split("-").reverse().join("/");
export function fechaValida(s) {
  return (
    /^\d{4}-\d{2}-\d{2}$/.test(s) &&
    !s.startsWith("0000") &&
    Number.isFinite(+date(s)) &&
    day(s) === s
  );
}
export function periodoValido(desde, hasta) {
  return fechaValida(desde) && fechaValida(hasta) && desde <= hasta;
}

// Una sola agregación alimenta las tarjetas, las series, el pastel, la tabla y el PDF.
// Las fechas ya son días civiles de Mérida. UTC se usa solo para calcular distancias.
export function resumen(data, desde, hasta, id = "") {
  if (!periodoValido(desde, hasta))
    throw new RangeError("Selecciona un intervalo de fechas válido.");
  const distritos = data.teams
    .filter((d) => !id || d.id === +id)
    .map((d) => ({ ...d, n: 0, p: 0, r: 0 }));
  const porId = new Map(distritos.map((d) => [d.id, d]));
  const diario = new Map(),
    counts = [0, 0, 0, 0];
  let n = 0,
    p = 0;
  for (const m of data.meetings) {
    const d = porId.get(m.equipo);
    if (!d || m.fecha < desde || m.fecha > hasta || m.estado === "cancelada")
      continue;
    const j = estados.indexOf(m.estado);
    if (j >= 0) counts[j]++;
    d.n++;
    d.p += m.personas;
    n++;
    p += m.personas;
    if (j === 0) d.r++;
    const fila = diario.get(m.fecha) || { n: 0, p: 0, r: 0 };
    fila.n++;
    fila.p += m.personas;
    if (j === 0) fila.r++;
    diario.set(m.fecha, fila);
  }
  return {
    desde,
    hasta,
    scope: id
      ? distritos[0]?.nombre || "Distrito seleccionado"
      : "Todos los distritos",
    distritos,
    counts,
    n,
    p,
    r: counts[0],
    diario,
  };
}

// Se materializa únicamente el bloque visible, incluso en intervalos de varios años.
export function bloques(datos) {
  return Math.ceil(
    (1 + (date(datos.hasta) - date(datos.desde)) / DIA_MS) / DIAS,
  );
}
export function tramo(datos, pagina = 0) {
  const inicio = day(datos.desde, pagina * DIAS);
  const longitud = Math.min(
    DIAS,
    1 + (date(datos.hasta) - date(inicio)) / DIA_MS,
  );
  let acumulado = 0;
  for (const [fecha, fila] of datos.diario) {
    if (fecha < inicio) acumulado += fila.p;
  }
  return Array.from({ length: longitud }, (_, i) => {
    const fecha = day(inicio, i);
    const { n, p, r } = datos.diario.get(fecha) || { n: 0, p: 0, r: 0 };
    acumulado += p;
    return { fecha, n, p, r, acumulado };
  });
}
export function conActividad(datos) {
  const base = +date(datos.desde);
  return [
    ...new Set(
      [...datos.diario.keys()].map((fecha) =>
        Math.floor((date(fecha) - base) / (DIAS * DIA_MS)),
      ),
    ),
  ].sort((a, b) => a - b);
}
export function escala(max) {
  const base = Math.pow(10, Math.floor(Math.log10(Math.max(1, max / 4))));
  const paso = [1, 2, 2.5, 3, 4, 5, 6, 8, 10]
    .map((v) => v * base)
    .find((v) => Number.isInteger(v) && v * 4 >= max);
  const ticks = Math.max(1, Math.ceil(max / paso));
  return {
    tope: ticks * paso,
    marcas: Array.from({ length: ticks + 1 }, (_, i) => i * paso),
  };
}

// Los mismos sectores vectoriales se usan en pantalla y en la exportación.
// Dividir cada arco en tramos de hasta 90° permite representar también el 100%.
export function sectores(distritos, radio) {
  const activos = distritos.filter((d) => d.n > 0).sort((a, b) => b.n - a.n);
  const total = activos.reduce((s, d) => s + d.n, 0);
  let angulo = -Math.PI / 2;
  const punto = (a) => [radio * Math.cos(a), radio * Math.sin(a)];
  const coord = (x, y) => x.toFixed(5) + " " + y.toFixed(5);
  return activos.map((d) => {
    const giro = (2 * Math.PI * d.n) / total;
    const pasos = Math.ceil(giro / (Math.PI / 2));
    const paso = giro / pasos,
      k = (4 / 3) * Math.tan(paso / 4);
    const medio = angulo + giro / 2;
    let path =
      (activos.length === 1 ? "M " : "M 0 0 L ") + coord(...punto(angulo));
    for (let i = 0; i < pasos; i++) {
      const [x, y] = punto(angulo);
      angulo += paso;
      const [u, v] = punto(angulo);
      path +=
        " C " +
        coord(x - k * y, y + k * x) +
        " " +
        coord(u + k * v, v - k * u) +
        " " +
        coord(u, v);
    }
    return {
      ...d,
      path: path + " Z",
      pct: porcentaje(d.n, total),
      medio,
      fraccion: d.n / total,
    };
  });
}
