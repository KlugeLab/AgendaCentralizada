// Coordenadas guardadas de la cita, nunca estimadas a partir del distrito.
export function tienePunto(p) {
  return (
    Array.isArray(p) &&
    p.length === 2 &&
    p.every(Number.isFinite) &&
    Math.abs(p[0]) <= 90 &&
    Math.abs(p[1]) <= 180
  );
}
export function realizadas(rows, ahora, desde = "", hasta = "", distrito = "") {
  if (desde && hasta && desde > hasta) return [];
  return rows
    .filter(
      (r) =>
        r.estado === "realizada" &&
        !r.cancelada &&
        !r.por_reagendar &&
        r.fecha + " " + r.inicio <= ahora.today + " " + ahora.time &&
        (!desde || r.fecha >= desde) &&
        (!hasta || r.fecha <= hasta) &&
        (!distrito || String(r.equipo) === String(distrito)),
    )
    .sort(
      (a, b) =>
        (b.fecha + b.inicio).localeCompare(a.fecha + a.inicio) || b.id - a.id,
    );
}
export function agrupar(rows) {
  const grupos = new Map();
  for (const r of rows) {
    if (!tienePunto(r.punto)) continue;
    const k = r.punto.join(",");
    if (!grupos.has(k)) grupos.set(k, []);
    grupos.get(k).push(r);
  }
  return [...grupos.values()];
}
