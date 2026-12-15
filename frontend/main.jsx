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
