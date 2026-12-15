"use client";
import React, { useEffect, useId, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, ChevronDown } from "lucide-react";
import {
  bloques,
  escala,
  fechaCorta,
  numero,
  sectores,
  tramo,
} from "./estadisticas.mjs";
import { part } from "./calendario.mjs";

function useAncho() {
  const ref = useRef(null);
  const [ancho, ajustar] = useState(460);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => {
      if (e.contentRect.width)
        ajustar(Math.max(220, Math.floor(e.contentRect.width)));
    });
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, ancho];
}
const fechaTexto = (f) =>
  part(f, { weekday: "short", day: "numeric", month: "short" }).replaceAll(
    ".",
    "",
  );
const etiqueta = (d, personas) =>
  personas
    ? numero(d.p) + " previstos · " + numero(d.acumulado) + " acumulados"
    : numero(d.n) + " en total · " + numero(d.r) + " realizadas";

function Serie({ filas, campo, seleccion, elegir }) {
  const [ref, W] = useAncho(),
    grad = useId();
  const personas = campo !== "n",
    H = 204,
    pie = H - 32,
    alto = pie - 26;
  const maximo = Math.max(...filas.map((d) => d[campo]));
  const { tope, marcas } = escala(Math.max(1, maximo));
  const margen = 13 + numero(tope).length * 7;
  const paso = (W - margen - 8) / filas.length;
  const x = (i) => margen + paso * (i + 0.5),
    y = (v) => pie - (alto * v) / tope;
  const punto = (d, i) => x(i) + "," + y(d[campo]);
  const color = personas ? "#6846df" : "#087c70";
  const anchoBarra = Math.min(40, paso * 0.66);
  const salto = Math.max(1, Math.ceil(44 / paso));
  const visible = (i) =>
    i === filas.length - 1 ||
    (i % salto === 0 && filas.length - 1 - i >= salto);

  const etiquetaX = (i) => {
    const fecha = filas[i].fecha;
    if (paso >= 60) return fechaTexto(fecha).split(" ").slice(0, 2).join(" ");
    return fechaCorta(fecha).slice(0, 5);
  };
  const activa = filas[seleccion];
  const cabenTodos = paso >= Math.max(24, numero(maximo).length * 7 + 6);
  const destacado = activa
    ? seleccion
    : filas.findLastIndex((d) => d[campo] === maximo);
  const titulo = {
    p: "Asistentes previstos por día",
    acumulado: "Asistentes previstos acumulados",
    n: "Reuniones por día",
  }[campo];
  function teclas(e) {
    if (!["ArrowLeft", "ArrowRight", "End", "Home", "Escape"].includes(e.key))
      return;
    e.preventDefault();
    if (e.key === "Escape") return elegir(null);
    if (e.key === "End") return elegir(filas.length - 1);
    if (e.key === "Home") return elegir(0);
    elegir(
      Math.max(
        0,
        Math.min(
          filas.length - 1,
          (seleccion ?? 0) + (e.key === "ArrowLeft" ? -1 : 1),
        ),
      ),
    );
  }
  return (
    <div className="ag-serie" ref={ref}>
      <svg
        className="ag-lienzo"
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={
          titulo +
          ". Usa las flechas para recorrer las fechas o consulta el detalle diario."
        }
        tabIndex={0}
        onKeyDown={teclas}
        onFocus={() => elegir(seleccion ?? 0)}
        onBlur={() => elegir(null)}
        onPointerLeave={(e) => {
          if (e.pointerType === "mouse") elegir(null);
        }}
      >
        <defs>
          <linearGradient id={grad} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#7652df" stopOpacity=".23" />
            <stop offset="100%" stopColor="#7652df" stopOpacity=".015" />
          </linearGradient>
        </defs>
        {marcas.map((v) => (
          <g key={v}>
            <line
              x1={margen}
              x2={W - 8}
              y1={y(v)}
              y2={y(v)}
              stroke={v ? "#e9e8f1" : "#d8d7e4"}
              strokeDasharray={v ? "4 4" : undefined}
            />
            <text x={margen - 9} y={y(v) + 4} textAnchor="end">
              {numero(v)}
            </text>
          </g>
        ))}
        {activa && (
          <line
            x1={x(seleccion)}
            x2={x(seleccion)}
            y1={12}
            y2={pie}
            stroke={color}
            strokeOpacity=".6"
            strokeDasharray="3 3"
          />
        )}
        {personas && filas.length > 1 && (
          <>
            <polygon
              points={
                x(0) +
                "," +
                pie +
                " " +
                filas.map(punto).join(" ") +
                " " +
                x(filas.length - 1) +
                "," +
                pie
              }
              fill={"url(#" + grad + ")"}
            />
            <polyline
              points={filas.map(punto).join(" ")}
              fill="none"
              stroke={color}
              style={{ strokeWidth: 2.8 }}
              strokeLinejoin="round"
            />
          </>
        )}
        {filas.map((d, i) => {
          const v = d[campo],
            elegido = i === seleccion;
          const rotulo = numero(v);
          const anchoTexto = rotulo.length * 7 + 6;
          return (
            <g key={d.fecha}>
              {personas ? (
                <circle
                  cx={x(i)}
                  cy={y(v)}
                  r={elegido ? 5 : paso < 17 ? 2.6 : 4.2}
                  fill={color}
                  stroke="white"
                  style={{ strokeWidth: 1.6 }}
                />
              ) : (
                <g opacity={activa && !elegido ? 0.68 : 1}>
                  <rect
                    x={x(i) - anchoBarra / 2}
                    y={y(v)}
                    width={anchoBarra}
                    height={pie - y(v)}
                    rx={Math.min(5, anchoBarra / 4)}
                    fill="#8dd9c9"
                  />
                  <rect
                    x={x(i) - anchoBarra / 2}
                    y={y(d.r)}
                    width={anchoBarra}
                    height={pie - y(d.r)}
                    rx={d.r === v ? Math.min(5, anchoBarra / 4) : 0}
                    fill={color}
                  />
                </g>
              )}
              {(cabenTodos || i === destacado) && (
                <text
                  className="ag-cifra"
                  x={Math.min(
                    W - anchoTexto / 2,
                    Math.max(margen + anchoTexto / 2, x(i)),
                  )}
                  y={y(v) - 10}
                  textAnchor="middle"
                >
                  {rotulo}
                </text>
              )}
              {visible(i) && (
                <text
                  x={Math.min(W - 20, Math.max(20, x(i)))}
                  y={pie + 22}
                  textAnchor="middle"
                >
                  {etiquetaX(i)}
                </text>
              )}
              <rect
                x={x(i) - paso / 2}
                width={paso}
                height={H}
                fill="transparent"
                onPointerEnter={() => elegir(i)}
                onClick={() => elegir(i)}
              />
            </g>
          );
        })}
      </svg>
      <div className="ag-pista" aria-live="polite">
        {activa ? (
          <>
            <strong>{fechaTexto(activa.fecha)}</strong>{" "}
            {etiqueta(activa, personas)}
          </>
        ) : personas ? (
          <>
            <i className="ag-punto" style={{ background: color }} />
            {campo === "p"
              ? "Personas previstas en cada fecha"
              : "Suma desde el inicio del periodo"}
          </>
        ) : (
          <>
            <i className="ag-punto" style={{ background: color }} />
            Realizadas{" "}
            <i
              className="ag-punto"
              style={{ background: "#8dd9c9", marginLeft: 9 }}
            />
            Otras sin cancelar
          </>
        )}
      </div>
    </div>
  );
}

function Pastel({ datos }) {
  const [activo, resaltar] = useState(null);
  const partes = sectores(datos.distritos, 100);
  return (
    <section className="ag-tarjeta ag-distribucion">
      <div className="ag-titulo">
        <h2>Reuniones por distrito</h2>
        <span>{numero(datos.n)} en el periodo</span>
      </div>
      <div className="ag-reparto" onPointerLeave={() => resaltar(null)}>
        <svg
          role="img"
          aria-label="Distribución de reuniones por distrito. Cantidades y porcentajes en la leyenda."
          viewBox="-108 -108 216 216"
          className="ag-pastel"
        >
          {partes.map((d) => (
            <path
              key={d.id}
              d={d.path}
              fill={d.color}
              stroke="#fff"
              style={{ strokeWidth: partes.length > 1 ? 1.4 : 0 }}
              opacity={activo === null || d.id === activo ? 1 : 0.38}
              transform={activo === d.id ? "scale(1.04)" : undefined}
              onPointerEnter={() => resaltar(d.id)}
              onClick={() => resaltar(d.id)}
            >
              <title>
                {d.nombre + " · " + numero(d.n) + " (" + d.pct + ")"}
              </title>
            </path>
          ))}
          {partes.map(
            (d) =>
              d.fraccion >= (d.n > 999 ? 0.13 : 0.08) &&
              d.n <= 99999 && (
                <g
                  key={d.id}
                  pointerEvents="none"
                  transform={`translate(${partes.length === 1 ? 0 : 64 * Math.cos(d.medio)} ${partes.length === 1 ? 0 : 64 * Math.sin(d.medio)})`}
                >
                  <rect
                    x={d.n > 999 ? -18 : -15}
                    y="-10"
                    width={d.n > 999 ? 36 : 30}
                    height="20"
                    rx="10"
                    fill="white"
                    fillOpacity=".93"
                  />
                  <text
                    y="4"
                    textAnchor="middle"
                    fontWeight="700"
                    fontSize={d.n > 999 ? 8 : 12}
                    fill="#292744"
                  >
                    {numero(d.n)}
                  </text>
                </g>
              ),
          )}
        </svg>
        <ul className="ag-leyenda">
          {partes.map((d) => (
            <li
              key={d.id}
              className={activo === d.id ? "ag-elegido" : ""}
              tabIndex={0}
              onFocus={() => resaltar(d.id)}
              onBlur={() => resaltar(null)}
              onPointerEnter={() => resaltar(d.id)}
              onPointerLeave={() => resaltar(null)}
            >
              <i className="ag-punto" style={{ background: d.color }} />
              <span>{d.nombre}</span>
              <strong>{numero(d.n)}</strong>
              <span>{d.pct}</span>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function Detalle({ filas }) {
  const campos = [
    "Fecha",
    "Previstos del día",
    "Acumulado",
    "Reuniones",
    "Realizadas",
  ];
  return (
    <details className="ag-detalle">
      <summary>
        <ChevronDown size={16} />
        Detalle diario
      </summary>
      <div className="ag-datos" tabIndex={0}>
        <table aria-label="Detalle por fecha de reunión">
          <thead>
            <tr>
              {campos.map((c) => (
                <th key={c}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filas.map((d) => (
              <tr key={d.fecha}>
                <td>{fechaCorta(d.fecha)}</td>
                {[d.p, d.acumulado, d.n, d.r].map((v, i) => (
                  <td key={i}>{numero(v)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}

export function Graficas({ datos }) {
  const [campo, cambiar] = useState("p");
  const [pagina, ir] = useState(0);
  const [seleccion, elegir] = useState(null);
  const total = bloques(datos);
  const actual = Math.min(pagina, total - 1);
  const filas = tramo(datos, actual);
  const mover = (delta) => {
    elegir(null);
    ir(actual + delta);
  };
  if (!datos.n)
    return (
      <p role="status" className="ag-vacio">
        No hay reuniones para los filtros elegidos. Las reuniones canceladas se
        excluyen del reporte.
      </p>
    );
  return (
    <div className="ag-graficas">
      {total > 1 && (
        <div className="ag-navegar">
          <button
            disabled={!actual}
            aria-label="Fechas anteriores"
            onClick={() => mover(-1)}
          >
            <ChevronLeft />
          </button>
          <span aria-live="polite">
            {fechaCorta(filas[0].fecha)} – {fechaCorta(filas.at(-1).fecha)} ·{" "}
            {actual + 1} de {total}
          </span>
          <button
            disabled={actual >= total - 1}
            aria-label="Fechas siguientes"
            onClick={() => mover(1)}
          >
            <ChevronRight />
          </button>
        </div>
      )}
      <div className="ag-series">
        <section className="ag-tarjeta">
          <div className="ag-titulo">
            <h2>Asistentes previstos</h2>
            <div
              className="ag-modos"
              role="group"
              aria-label="Vista de asistentes"
            >
              {[
                ["p", "Por día"],
                ["acumulado", "Acumulado"],
              ].map(([key, texto]) => (
                <button
                  key={key}
                  aria-pressed={campo === key}
                  onClick={() => cambiar(key)}
                >
                  {texto}
                </button>
              ))}
            </div>
          </div>
          <Serie {...{ filas, campo, seleccion, elegir }} />
        </section>
        <section className="ag-tarjeta">
          <div className="ag-titulo">
            <h2>Reuniones por día</h2>
          </div>
          <Serie {...{ filas, seleccion, elegir }} campo="n" />
        </section>
      </div>
      <Detalle filas={filas} />
      <Pastel datos={datos} />
      <p className="ag-nota">
        Se usa la fecha de la reunión en Mérida. El acumulado suma los
        asistentes previstos, incluso si una persona participa varias veces. Se
        excluyen las reuniones canceladas.
      </p>
    </div>
  );
}
