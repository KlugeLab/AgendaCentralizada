import React from "react";
import { createRoot } from "react-dom/client";
import Agenda from "./Agenda.jsx";
import { Graficas } from "./Graficas.jsx";

const agenda = document.getElementById("agenda");
if (agenda) createRoot(agenda).render(<Agenda />);
const clasica = document.getElementById("graficas-clasica");
if (clasica) {
  const datos = JSON.parse(
    document.getElementById("cifras-graficas").textContent,
  );
  datos.diario = new Map(Object.entries(datos.diario));
  createRoot(clasica).render(<Graficas datos={datos} />);
}

import Reporte from "./Reporte.jsx";
function Ejecutivo({ hoy }) {
  const [data, setData] = React.useState({ teams: [], meetings: [] });
  return (
    <Reporte
      sel={hoy}
      data={data}
      actualizar={setData}
      Tag={({ item }) => <strong>{item.nombre}</strong>}
    />
  );
}
const ejecutivo = document.getElementById("ejecutivo");
if (ejecutivo)
  createRoot(ejecutivo).render(<Ejecutivo hoy={ejecutivo.dataset.hoy} />);
