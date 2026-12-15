"use client";
import React, { useEffect, useMemo, useState } from "react";
import { Download, FileText, RefreshCw } from "lucide-react";
import { day, monday } from "./calendario.mjs";
import { informe, descargar } from "./informe.mjs";
import { Graficas } from "./Graficas.jsx";
import { numero, periodoValido, porcentaje, resumen } from "./estadisticas.mjs";

async function consultar(signal) {
  const respuesta = await fetch("/api/agenda?reporte=1", {
    cache: "no-store",
    signal,
  });
  if (!respuesta.ok || respuesta.redirected)
    throw new Error(
      "Comprueba tu sesión de administrador y actualiza el reporte.",
    );
  const datos = await respuesta.json();
  if (!datos.admin)
    throw new Error("El reporte es exclusivo del administrador.");
  return datos;
}

const encabezados = [
  "Distrito",
  "Reuniones",
  "Asistentes previstos",
  "Realizadas",
  "% del total",
];
function csv(datos) {
  const filas = [
    encabezados,
    ...datos.distritos.map((d) => [
      d.nombre,
      d.n,
      d.p,
      d.r,
      porcentaje(d.n, datos.n),
    ]),
  ];
  return (
    "\uFEFF" +
    filas
      .map((row) =>
        row
          .map(
            (value) =>
              '"' +
              String(value)
                .replace(/^([\t\r\s]*[=+@-])/, "'$1")
                .replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n")
  );
}

export default function Reporte({ sel, data, actualizar, Tag }) {
  const params = new URLSearchParams(location.search);
  const [desde, inicio] = useState(params.get("desde") || monday(sel));
  const [hasta, fin] = useState(params.get("hasta") || day(monday(sel), 6));
  const [id, filtrar] = useState(params.get("distrito") || "");
  const [proceso, estado] = useState("carga"),
    [error, avisar] = useState("");
  const valido =
    periodoValido(desde, hasta) &&
    (!id || data.teams.some((d) => String(d.id) === id));
  const info = useMemo(
    () => (valido ? resumen(data, desde, hasta, id) : null),
    [data, desde, hasta, id, valido],
  );

  useEffect(() => {
    const ctrl = new AbortController();
    consultar(ctrl.signal)
      .then((fresh) => {
        if (!ctrl.signal.aborted) actualizar(fresh);
      })
      .catch((e) => {
        if (!ctrl.signal.aborted) avisar(e.message);
      })
      .finally(() => {
        if (!ctrl.signal.aborted) estado("");
      });
    return () => ctrl.abort();
  }, [actualizar]);

  async function ejecutar(tipo) {
    avisar("");
    estado(tipo);
    try {
      const actual = await consultar();
      actualizar(actual);
      if (id && !actual.teams.some((d) => String(d.id) === id))
        throw new Error("El distrito ya no está disponible. Selecciona otro.");
      if (tipo === "pdf") {
        const bytes = await informe(actual, desde, hasta, id);
        descargar(
          "Reporte_ejecutivo_" + desde + "_" + hasta + ".pdf",
          bytes,
          "application/pdf",
        );
      } else if (tipo === "csv") {
        descargar(
          "reporte-" + desde + "-" + hasta + ".csv",
          csv(resumen(actual, desde, hasta, id)),
          "text/csv;charset=utf-8",
        );
      }
    } catch (e) {
      avisar(e.message);
    } finally {
      estado("");
    }
  }
  return (
    <div className="catalog ag-reporte" aria-busy={!!proceso}>
      <div className="catalogtools">
        <label>
          Desde
          <input
            type="date"
            value={desde}
            min="0001-01-01"
            max="9999-12-31"
            disabled={!!proceso}
            onChange={(e) => inicio(e.target.value)}
          />
        </label>
        <label>
          Hasta
          <input
            type="date"
            value={hasta}
            min="0001-01-01"
            max="9999-12-31"
            disabled={!!proceso}
            onChange={(e) => fin(e.target.value)}
          />
        </label>
        <label>
          Distrito
          <select
            value={id}
            onChange={(e) => filtrar(e.target.value)}
            disabled={!!proceso}
          >
            <option value="">Todos los distritos</option>
            {data.teams.map((d) => (
              <option key={d.id} value={d.id}>
                {d.nombre}
              </option>
            ))}
          </select>
        </label>
        <button
          className="outline ag-recarga"
          title="Actualizar datos"
          aria-label="Actualizar datos"
          onClick={() => ejecutar("carga")}
          disabled={!!proceso}
        >
          <RefreshCw className={proceso === "carga" ? "spin" : ""} />
        </button>
        <button
          className="outline"
          onClick={() => ejecutar("csv")}
          disabled={!info || !!proceso}
        >
          <Download />
          {proceso === "csv" ? "Preparando…" : "Exportar CSV"}
        </button>
        <button
          className="primary"
          onClick={() => ejecutar("pdf")}
          disabled={!info || !!proceso}
        >
          <FileText />
          {proceso === "pdf" ? "Preparando…" : "Descargar PDF"}
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {!info ? (
        <p className="error" role="alert">
          Revisa el distrito y selecciona una fecha de inicio igual o anterior a
          la fecha final.
        </p>
      ) : (
        <>
          <div className="reportmetrics">
            {[
              [info.n, "Reuniones"],
              [info.p, "Asistentes previstos"],
              [info.r, "Realizadas"],
              [
                info.distritos.filter((d) => d.n).length,
                "Distritos con actividad",
              ],
            ].map(([v, k]) => (
              <div key={k}>
                <b>{numero(v)}</b>
                <small>{k}</small>
              </div>
            ))}
          </div>
          <Graficas key={desde + hasta + id} datos={info} />
          <h2 className="ag-subtitulo">Detalle por distrito</h2>
          <div className="tablebox">
            <table>
              <thead>
                <tr>
                  {encabezados.map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {info.distritos.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <Tag item={d} />
                    </td>
                    {[
                      numero(d.n),
                      numero(d.p),
                      numero(d.r),
                      porcentaje(d.n, info.n),
                    ].map((v, i) => (
                      <td key={i} data-col={encabezados[i + 1]}>
                        {v}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <td>Total</td>
                  {[
                    numero(info.n),
                    numero(info.p),
                    numero(info.r),
                    porcentaje(info.n, info.n),
                  ].map((v, i) => (
                    <td key={i} data-col={encabezados[i + 1]}>
                      {v}
                    </td>
                  ))}
                </tr>
              </tfoot>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
