import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  CheckCheck,
  MapPinned,
  MapPinOff,
  Maximize,
  CalendarDays,
  ExternalLink,
  MapPin,
  Users,
  ChevronRight,
} from "lucide-react";
import { clock, day } from "./calendario.mjs";
import { agrupar, realizadas, tienePunto } from "./sesiones.mjs";

let hoja;
function leaflet(base) {
  if (window.L) return Promise.resolve(window.L);
  if (!hoja)
    hoja = new Promise((ok, fail) => {
      const link = document.createElement("link");
      link.rel = "stylesheet";
      link.href = base + "leaflet/leaflet.css";
      const s = document.createElement("script");
      s.src = base + "leaflet/leaflet.js";
      let count = 0;
      link.onload = s.onload = () => {
        if (++count === 2 && window.L) ok(window.L);
      };
      link.onerror = s.onerror = fail;
      document.head.append(link, s);
    });
  return hoja;
}
const color = (t) => (/^#[0-9a-f]{6}$/i.test(t?.color) ? t.color : "#6745de");
const fecha = (r) => r.fecha.split("-").reverse().join("/") + " · " + r.inicio;
const titulo = (r) => r.titulo || "Sesión #" + r.id;
const enlace = (r) =>
  "https://www.google.com/maps/search/?api=1&query=" +
  encodeURIComponent(r.punto.join(","));

export function Mapa({
  meetings,
  teams,
  base = "/",
  abrir,
  demo = false,
  hoy,
}) {
  const today = hoy?.today || clock().today;
  const [desde, iniciar] = useState(day(today, -29)),
    [hasta, terminar] = useState(today),
    [distrito, poner] = useState(""),
    [sin, filtrar] = useState(false),
    [id, seleccionar] = useState(null),
    [fallo, avisar] = useState(""),
    [cargado, listo] = useState(false);
  const marco = useRef(null),
    instancia = useRef(null),
    marcas = useRef(new Map()),
    lista = useRef(null),
    reajustar = useRef(() => {});
  const index = useMemo(() => new Map(teams.map((t) => [t.id, t])), [teams]);
  const rangoIncorrecto = !!(desde && hasta && desde > hasta);
  const rows = useMemo(
    () => realizadas(meetings, hoy || clock(), desde, hasta, distrito),
    [meetings, desde, hasta, distrito, hoy],
  );
  const grupos = useMemo(() => agrupar(rows), [rows]);
  const faltan = rows.filter((r) => !tienePunto(r.punto));
  const activo = rows.find((r) => r.id === id);
  const mostradas = sin ? faltan : rows;
  const periodo = (n) => {
    iniciar(n ? day(today, 1 - n) : "");
    terminar(n ? today : "");
  };
  const quitar = () => {
    seleccionar(null);
    filtrar(false);
    lista.current?.scrollTo({ top: 0 });
  };
  useEffect(quitar, [desde, hasta, distrito]);
  function ver(r, haciaMapa = false) {
    seleccionar(r.id);
    const m = instancia.current;
    if (tienePunto(r.punto) && m) {
      m.setView(r.punto, Math.max(m.getZoom(), 15), { animate: false });
      if (haciaMapa && window.matchMedia("(max-width: 780px)").matches)
        marco.current?.scrollIntoView({ block: "center" });
    }
    if (!haciaMapa) {
      filtrar(false);
      requestAnimationFrame(() => {
        const l = lista.current,
          item = l?.querySelector('[data-sesion="' + r.id + '"]');
        if (l && item)
          l.scrollTop +=
            item.getBoundingClientRect().top -
            l.getBoundingClientRect().top -
            10;
      });
    }
  }
  useEffect(() => {
    let cerrado = false,
      resize,
      mapa;
    leaflet(base)
      .then((L) => {
        if (cerrado) return;
        mapa = L.map(marco.current, {
          attributionControl: false,
          scrollWheelZoom: false,
          zoomControl: false,
          maxZoom: 19,
          minZoom: 2,
          preferCanvas: true,
        });
        instancia.current = mapa;
        L.control
          .zoom({
            position: "topleft",
            zoomInTitle: "Acercar",
            zoomOutTitle: "Alejar",
          })
          .addTo(mapa);
        L.control.attribution({ prefix: false }).addTo(mapa);
        L.control.scale({ imperial: false, maxWidth: 100 }).addTo(mapa);
        const capa = L.tileLayer(
          "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
          {
            maxZoom: 19,
            referrerPolicy: "strict-origin-when-cross-origin",
            attribution:
              '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>',
          },
        );
        let aciertos = 0;
        capa.on("tileload", () => {
          aciertos++;
          if (!cerrado) avisar("");
        });
        capa.on("tileerror", () => {
          if (!cerrado && !aciertos)
            avisar(
              "No se cargaron las calles. Los puntos conservan sus coordenadas y puedes abrirlos en Google Maps.",
            );
        });
        capa.addTo(mapa);
        if (window.ResizeObserver) {
          resize = new ResizeObserver(() =>
            mapa.invalidateSize({ pan: false }),
          );
          resize.observe(marco.current);
        }
        listo(true);
      })
      .catch(() => {
        if (!cerrado)
          avisar("No se pudo cargar el visor. Usa los enlaces de la lista.");
      });
    return () => {
      cerrado = true;
      resize?.disconnect();
      mapa?.remove();
      instancia.current = null;
    };
  }, [base]);
  useEffect(() => {
    const m = instancia.current,
      L = window.L;
    if (!cargado || !m) return;
    const layer = L.layerGroup().addTo(m);
    marcas.current.clear();
    const bounds = [];
    grupos.forEach((g) => {
      const r = g[0],
        t = index.get(r.equipo);
      bounds.push(r.punto);
      const html = document.createElement("span");
      html.className = "m7pin";
      html.style.backgroundColor = color(t);
      html.textContent = g.length > 1 ? String(g.length) : "";
      const marker = L.marker(r.punto, {
        title:
          g.length > 1
            ? g.length + " sesiones en este punto"
            : titulo(r) + " · " + fecha(r),
        icon: L.divIcon({
          className: "m7marca",
          html,
          iconSize: [34, 39],
          iconAnchor: [17, 37],
        }),
      }).addTo(layer);
      const etiqueta = document.createElement("span");
      etiqueta.textContent =
        g.length > 1
          ? g.length + " sesiones en el mismo punto"
          : titulo(r) + " · " + (t?.nombre || "");
      marker.bindTooltip(etiqueta, { direction: "top", offset: [0, -36] });
      let pos = 0;
      marker.on("click", () => {
        ver(g[pos]);
        pos = (pos + 1) % g.length;
      });
      g.forEach((x) => marcas.current.set(x.id, marker));
    });
    reajustar.current = () => {
      m.invalidateSize();
      if (!bounds.length) m.setView([20.977, -89.623], 12, { animate: false });
      else
        m.fitBounds(bounds, {
          paddingTopLeft: [50, 62],
          paddingBottomRight: [40, 44],
          maxZoom: 15,
          animate: false,
        });
    };
    reajustar.current();
    return () => {
      layer.remove();
    };
  }, [cargado, grupos, index]);
  useEffect(() => {
    const marker = marcas.current.get(id);
    if (!marker) return;
    marker.setZIndexOffset(1500);
    marker.getElement()?.classList.add("m7actual");
    return () => {
      marker.setZIndexOffset(0);
      marker.getElement()?.classList.remove("m7actual");
    };
  }, [id, grupos, cargado]);
  const repetidas =
    activo && tienePunto(activo.punto)
      ? grupos.find((g) => g.some((x) => x.id === id))
      : [];
  return (
    <div className="atlas7">
      <div className="m7top">
        <div className="m7fields">
          <label>
            Desde
            <input
              type="date"
              value={desde}
              onChange={(e) => iniciar(e.target.value)}
            />
          </label>
          <label>
            Hasta
            <input
              type="date"
              value={hasta}
              onChange={(e) => terminar(e.target.value)}
            />
          </label>
          {teams.length > 1 && (
            <label>
              Distrito
              <select value={distrito} onChange={(e) => poner(e.target.value)}>
                <option value="">Todos los distritos</option>
                {teams
                  .filter(
                    (t) => t.activo || meetings.some((m) => m.equipo === t.id),
                  )
                  .map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.nombre}
                    </option>
                  ))}
              </select>
            </label>
          )}
        </div>
        <div className="m7segment">
          {[
            [1, "Hoy"],
            [7, "7 días"],
            [30, "30 días"],
            [0, "Todo"],
          ].map(([n, str]) => (
            <button
              type="button"
              key={str}
              aria-pressed={
                n
                  ? desde === day(today, 1 - n) && hasta === today
                  : !desde && !hasta
              }
              onClick={() => periodo(n)}
            >
              {str}
            </button>
          ))}
        </div>
      </div>
      {rangoIncorrecto && (
        <div className="aviso7" role="alert">
          La fecha inicial debe ser anterior o igual a la fecha final.
        </div>
      )}
      <div className="m7stats">
        {[
          [CheckCheck, "Sesiones realizadas", rows.length],
          [MapPinned, "Con ubicación", rows.length - faltan.length],
          [MapPinOff, "Sin ubicación", faltan.length],
          [
            Users,
            "Asistentes previstos",
            rows.reduce((s, r) => s + (r.personas || 0), 0),
          ],
        ].map(([Icon, label, n]) => (
          <div key={label}>
            <Icon />
            <span>
              <strong>{n.toLocaleString("es-MX")}</strong>
              {label}
            </span>
          </div>
        ))}
      </div>
      <div className="m7grid">
        <section className="m7panel m7visual">
          <div className="m7frame">
            <div
              className="m7lienzo"
              role="region"
              aria-label="Ubicaciones de sesiones realizadas"
              ref={marco}
            />
            <button
              type="button"
              className="m7reset"
              onClick={() => {
                quitar();
                reajustar.current();
              }}
            >
              <Maximize />
              Ver todo
            </button>
            {!grupos.length && (
              <div className="m7vacio">
                {rows.length
                  ? "Las sesiones de este período aún no tienen coordenadas."
                  : "No hay sesiones realizadas con estos filtros."}
              </div>
            )}
          </div>
          {fallo && (
            <div className="aviso7" role="status">
              {fallo}
            </div>
          )}
          {activo && (
            <div className="m7detalle" aria-live="polite">
              <div>
                <strong>
                  {titulo(activo)} · #{activo.id}
                </strong>
                <div>
                  {index.get(activo.equipo)?.nombre} · {fecha(activo)}
                </div>
                <div>{activo.direccion}</div>
                {tienePunto(activo.punto) && (
                  <div>{activo.punto.map((x) => x.toFixed(6)).join(", ")}</div>
                )}
              </div>
              <div className="m7acciones">
                {tienePunto(activo.punto) && (
                  <a target="_blank" rel="noreferrer" href={enlace(activo)}>
                    Google Maps
                    <ExternalLink />
                  </a>
                )}
                <button
                  type="button"
                  className="btn7 fuerte7"
                  onClick={() => abrir(activo.id)}
                >
                  {tienePunto(activo.punto) ? "Ver cita" : "Agregar ubicación"}
                  <ChevronRight />
                </button>
              </div>
              {repetidas?.length > 1 && (
                <div className="m7otras">
                  En el mismo punto{" "}
                  {repetidas.map((x) => (
                    <button
                      key={x.id}
                      type="button"
                      aria-pressed={x.id === id}
                      onClick={() => ver(x)}
                    >
                      #{x.id}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
          <div className="m7leyenda">
            {teams
              .filter((t) =>
                rows.some((r) => t.id === r.equipo && tienePunto(r.punto)),
              )
              .map((t) => (
                <button
                  key={t.id}
                  type="button"
                  title="Filtrar por distrito"
                  onClick={() =>
                    poner(String(t.id) === distrito ? "" : String(t.id))
                  }
                >
                  <i style={{ background: color(t) }} />
                  {t.nombre}
                </button>
              ))}
          </div>
        </section>
        <section className="m7panel m7lista">
          <div className="m7barra">
            <h2>Sesiones</h2>
            <span>{mostradas.length}</span>
          </div>
          <div className="m7segment">
            <button
              type="button"
              aria-pressed={!sin}
              onClick={() => filtrar(false)}
            >
              Todas
            </button>
            <button
              type="button"
              aria-pressed={sin}
              onClick={() => {
                filtrar(true);
                seleccionar(null);
              }}
            >
              Sin ubicación ({faltan.length})
            </button>
          </div>
          <div className="m7rows" ref={lista}>
            {!mostradas.length && (
              <p>
                {sin
                  ? "No hay ubicaciones pendientes."
                  : "No hay sesiones en el período."}
              </p>
            )}
            {mostradas.map((r) => (
              <div
                className={"m7row" + (r.id === id ? " m7sel" : "")}
                key={r.id}
                data-sesion={r.id}
              >
                <button type="button" onClick={() => ver(r, true)}>
                  <span className="m7nom">
                    <i style={{ background: color(index.get(r.equipo)) }} />
                    {index.get(r.equipo)?.nombre} · #{r.id}
                  </span>
                  <strong>{titulo(r)}</strong>
                  <span>
                    <CalendarDays />
                    {fecha(r)}
                  </span>
                  <span>
                    {tienePunto(r.punto) ? <MapPin /> : <MapPinOff />}
                    {tienePunto(r.punto) ? r.direccion : "Sin coordenadas"}
                  </span>
                </button>
                <div className="m7acciones">
                  <button type="button" onClick={() => abrir(r.id)}>
                    {tienePunto(r.punto) ? "Ver cita" : "Agregar ubicación"}
                    <ChevronRight />
                  </button>
                  {tienePunto(r.punto) && (
                    <a href={enlace(r)} target="_blank" rel="noreferrer">
                      Google Maps
                      <ExternalLink />
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
      <p className="m7pie">
        Solo se incluyen citas validadas cuya hora de inicio ya pasó en Mérida.
        Los números en los puntos indican sesiones en la misma ubicación.{" "}
        {demo && "Las ubicaciones de ejemplo son ficticias."}
      </p>
    </div>
  );
}
