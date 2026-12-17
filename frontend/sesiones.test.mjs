import {test} from "node:test";
import {strict as assert} from "node:assert";
import {agrupar,realizadas,tienePunto} from "./sesiones.mjs";
test("Mapa por fecha y distrito. Excluye citas futuras, cancelaciones y pendientes", () => {
  const hoy = { today: "2026-12-16", time: "15:40" };
  const r = {
    equipo: 1,
    fecha: hoy.today,
    inicio: hoy.time,
    estado: "realizada",
    punto: [20.999, -89.66],
  };
  const datos = [
    r,
    { ...r, id: 2 },
    { ...r, estado: "confirmada" },
    { ...r, cancelada: true },
    { ...r, estado: "no_asistio" },
    { ...r, por_reagendar: true },
    { ...r, inicio: "16:00" },
    { ...r, fecha: "2026-12-15" },
    { ...r, equipo: 2 },
    { ...r, punto: null },
  ];
  const vistas = realizadas(datos, hoy, hoy.today, hoy.today, "1");
  assert.equal(vistas.length, 3);
  assert.equal(agrupar(vistas).length, 1);
  assert.equal(agrupar(vistas)[0].length, 2);
  assert.equal(realizadas(datos, hoy, "2026-12-17", hoy.today).length, 0);
  for (const p of [
    undefined,
    [null, null],
    [200, -89],
    [0, -190],
    ["20", "89"],
  ])
    assert.equal(tienePunto(p), false);
  assert.equal(tienePunto([0, 0]), true);
});
