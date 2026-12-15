import { test } from "node:test";
import assert from "node:assert/strict";
import { PDFDocument } from "pdf-lib";
import { resumen, informe } from "./informe.mjs";
import {
  escala,
  bloques,
  tramo,
  sectores,
  conActividad,
  porcentaje,
  periodoValido,
} from "./estadisticas.mjs";
const fecha = "2026-12-07";
const base = { fecha, equipo: 1, estado: "realizada", personas: 7 };
const data = {
  admin: true,
  teams: [
    { id: 1, nombre: "Norte", color: "#222266" },
    { id: 2, nombre: "Sur", color: "#FFA500", activo: false },
  ],
  meetings: [
    base,
    { ...base, equipo: 2, personas: 11, estado: "pendiente" },
    { ...base, fecha: "2026-12-08", personas: 200, estado: "cancelada" },
    { ...base, fecha: "2026-12-09", personas: 4, estado: "no_asistio" },
    { ...base, fecha: "2027-01-07", personas: 30, estado: "confirmada" },
  ],
};
test("Intervalo inclusivo, reuniones simultáneas y fecha vacía sin duplicar el acumulado", () => {
  const r = resumen(data, fecha, "2026-12-09");
  assert.deepEqual([r.n, r.p, r.r, r.counts], [3, 22, 1, [1, 0, 1, 1]]);
  assert.deepEqual(tramo(r), [
    { fecha, n: 2, r: 1, p: 18, acumulado: 18 },
    { fecha: "2026-12-08", n: 0, r: 0, p: 0, acumulado: 18 },
    { fecha: "2026-12-09", n: 1, r: 0, p: 4, acumulado: 22 },
  ]);
  assert.deepEqual(
    sectores(r.distritos, 90).map((s) => [s.n, s.pct]),
    [
      [2, "66.7%"],
      [1, "33.3%"],
    ],
  );
});
test("Pastel de un solo distrito, 100% y reinicio al cambiar el periodo", () => {
  const r = resumen(data, fecha, fecha, "2");
  assert.deepEqual([r.n, r.r, r.p], [1, 0, 11]);
  const partes = sectores(r.distritos, 90);
  assert.equal(partes[0].pct, "100%");
  assert.equal(partes[0].path.split(" C ").length, 5);
  assert.equal(
    tramo(resumen(data, "2026-12-09", "2026-12-09"))[0].acumulado,
    4,
  );
});
test("Los días sin actividad conservan el cero y el pastel vacío es válido", async () => {
  const r = resumen(data, "2026-12-08", "2026-12-08");
  assert.equal(r.n, 0);
  assert.equal(tramo(r)[0].acumulado, 0);
  assert.deepEqual(sectores(r.distritos, 90), []);
  assert.equal(porcentaje(0, 0), "0%");
  const pdf = await PDFDocument.load(await informe(data, r.desde, r.hasta));
  assert.equal(pdf.getPageCount(), 1);
});
test("El acumulado atraviesa el cambio de año y se conserva entre páginas", async () => {
  const r = resumen(data, fecha, "2027-01-08");
  assert.equal(bloques(r), 2);
  assert.deepEqual(conActividad(r), [0, 1]);
  assert.equal(tramo(r)[30].acumulado, 22);
  assert.equal(tramo(r, 1)[0].fecha, "2027-01-07");
  assert.equal(tramo(r, 1).at(-1).acumulado, 52);
  const pdf = await PDFDocument.load(await informe(data, r.desde, r.hasta));
  assert.equal(pdf.getPageCount(), 3);
});
test("El 29 de febrero solo se acepta en años bisiestos y no se invierten intervalos", () => {
  assert.ok(periodoValido("2024-02-29", "2024-03-01"));
  assert.equal(periodoValido("2026-02-29", "2026-03-01"), false);
  assert.equal(periodoValido("2026-03-01", "2026-02-28"), false);
  assert.throws(() => resumen(data, "", fecha), RangeError);
  const bisiesto = resumen(data, "2024-02-28", "2024-03-01");
  assert.equal(tramo(bisiesto).length, 3);
});
test("La escala usa enteros y el pastel conserva sectores pequeños", () => {
  for (const n of [1, 2, 5, 9, 13, 122, 9000, 10000000]) {
    const { tope, marcas } = escala(n);
    assert.ok(
      tope >= n && marcas.every(Number.isInteger) && marcas.at(-1) === tope,
    );
  }
  assert.equal(porcentaje(1, 2001), "<0.1%");
  assert.equal(porcentaje(2000, 2001), ">99.9%");
});
test("Un PDF con un solo día añade una página de gráficas y requiere administración", async () => {
  const pdf = await PDFDocument.load(await informe(data, fecha, fecha, "1"));
  assert.equal(pdf.getPageCount(), 2);
  await assert.rejects(
    informe({ ...data, admin: false }, fecha, fecha),
    /administradora/,
  );
});
