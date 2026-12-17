"use client";
import Reporte from "./Reporte.jsx";
import { exportarDia } from "./informe.mjs";
import {
  tramos,
  nombreColor,
  horaCompleta,
  horaCivil,
  etiquetaTurno,
  ocultosIniciales,
} from "./calendario.mjs";
import React, { useState, useEffect, useRef } from "react";
import {
  Trash2,
  Printer,
  CalendarDays,
  ListChecks,
  Users,
  UsersRound,
  Clock3,
  ChartColumn,
  Search,
  Bell,
  Plus,
  ChevronRight,
  ChevronLeft,
  ChevronDown,
  Check,
  MapPin,
  SlidersHorizontal,
  FlaskConical,
  X,
  Menu,
  Download,
  RotateCcw,
  UserRound,
  Phone,
  LoaderCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  CalendarOff,
  LogOut,
  SquarePen,
  PanelLeftClose,
  PanelLeftOpen,
  TriangleAlert,
  ShieldCheck,
  ChevronsUpDown,
} from "lucide-react";
import {
  range,
  states,
  part,
  clock,
  days,
  month,
  monday,
  shift,
  day,
  cap,
  pad,
  minutes,
  fmt,
  clash,
} from "./calendario.mjs";
const labels = {
  cal: "Calendario",
  list: "Lista del día",
  users: "Usuarios",
  teams: "Distritos",
  slots: "Horarios",
  report: "Reporte",
};
const single = {
  teams: "distrito",
  users: "usuario",
  slots: "horario",
  meetings: "reunión",
};
const legends = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
const colors = [
  "#7652df",
  "#267cde",
  "#159876",
  "#e67d30",
  "#d5477a",
  "#07899d",
  "#98723b",
  "#625f76",
];
const long = (s) =>
  cap(part(s, { weekday: "long", day: "numeric", month: "long" }));
const short = (s) => part(s, { day: "numeric", month: "short" });
const ord = (a, b) => (a.fecha + a.inicio).localeCompare(b.fecha + b.inicio);
const ini = (t) =>
  t
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((w) => w[0])
    .join("")
    .toUpperCase();
const norm = (s) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const match = (x, q) =>
  norm(
    [x.titulo, x.nombre, x.telefono, x.direccion, x.usuario].join(" "),
  ).includes(norm(q.trim()));
function Icon({ label, children, fn, extra = "", ...props }) {
  return (
    <button
      type="button"
      className={"icon " + extra}
      aria-label={label}
      title={label}
      onClick={fn}
      {...props}
    >
      {children}
    </button>
  );
}
function Empty({ text }) {
  return (
    <div className="empty">
      <CalendarOff size={28} />
      {text}
    </div>
  );
}
function Tag({ item }) {
  return item ? (
    <span className="tag" style={{ "--color": item.color }}>
      <i />
      {item.nombre}
    </span>
  ) : (
    <span>Sin distrito</span>
  );
}
function Modal({ title, children, close, size = "" }) {
  const el = useRef(null);
  useEffect(() => {
    const node = el.current;
    node.showModal();
    node.querySelector("input:not([type=checkbox]),textarea")?.focus();
    return () => node.close();
  }, []);
  return (
    <dialog
      ref={el}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === el.current) close();
      }}
      className={size}
    >
      <div className="inside">
        <div className="dialoghead">
          <h2>{title}</h2>
          <Icon label="Cerrar" fn={close}>
            <X />
          </Icon>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function MonthPick({ selected, today, choose }) {
  const [pivot, set] = useState(selected);
  return (
    <>
      <div className="between">
        <b>{month(pivot)}</b>
        <div className="flex">
          <Icon label="Mes anterior" fn={() => set(shift(pivot, -1))}>
            <ChevronLeft />
          </Icon>
          <Icon label="Mes siguiente" fn={() => set(shift(pivot, 1))}>
            <ChevronRight />
          </Icon>
        </div>
      </div>
      <div className="minical">
        {legends.map((l) => (
          <b key={l}>{l[0]}</b>
        ))}
        {days(pivot).map((d) => (
          <button
            key={d}
            className={
              (d === selected ? "on " : "") +
              (today === d ? "today " : "") +
              (d.slice(0, 7) !== pivot.slice(0, 7) ? "muted" : "")
            }
            onClick={() => choose(d)}
          >
            {+d.slice(-2)}
          </button>
        ))}
      </div>
    </>
  );
}
function TeamFilters({ teams, hidden, setHidden }) {
  return (
    <section className="teamgroup">
      <div className="between">
        <h3>Distritos visibles</h3>
        <button
          className="smalllink"
          onClick={() => setHidden(hidden.length ? [] : teams.map((t) => t.id))}
        >
          {hidden.length ? "Ver todos" : "Ocultar"}
        </button>
      </div>
      {teams.map((t) => (
        <label className="checkline" key={t.id}>
          <input
            type="checkbox"
            checked={!hidden.includes(t.id)}
            onChange={() =>
              setHidden(
                hidden.includes(t.id)
                  ? hidden.filter((i) => i !== t.id)
                  : [...hidden, t.id],
              )
            }
          />
          <span style={{ "--color": t.color }}>
            <Check size={13} strokeWidth={3.2} />
          </span>
          {t.nombre}
        </label>
      ))}
    </section>
  );
}
function position(items) {
  const groups = [];
  for (const a of items) {
    let group = groups.at(-1);
    if (!group || group.end <= a.inicio) {
      group = { end: a.fin, columns: [], cards: [] };
      groups.push(group);
    }
    const free = group.columns.findIndex((x) => x <= a.inicio);
    const i = free < 0 ? group.columns.length : free;
    group.columns[i] = a.fin;
    group.end = group.end > a.fin ? group.end : a.fin;
    group.cards.push({ a, i });
  }
  return groups.flatMap((g) => {
    const primero = g.cards[0].a;
    if (
      g.cards.length > 1 &&
      horaCompleta(primero) &&
      g.cards.every(
        ({ a }) => a.inicio === primero.inicio && a.fin === primero.fin,
      )
    ) {
      return [{ a: primero, simultaneas: g.cards.map((c) => c.a) }];
    }
    return g.cards.map((c) => ({ ...c, n: g.columns.length }));
  });
}
function CalendarView({
  view,
  sel,
  now,
  items,
  team,
  show,
  edit,
  pick,
  slots,
  mostrarGrupo,
}) {
  const start = view === "week" ? monday(sel) : sel;
  const dates =
    view === "month"
      ? days(sel)
      : range(view === "week" ? 7 : 1).map((i) => day(start, i));
  const per = (d) => items.filter((a) => a.fecha === d);
  const here = items.filter((a) => dates.includes(a.fecha));
  const agenda = slots.filter((h) => h.activo);
  const vespertina =
    agenda.length > 0 &&
    agenda.every((h) => h.inicio >= "17:00" && h.fin <= "20:00");
  const h0 = Math.min(
    ...agenda.map((h) => Math.floor(minutes(h.inicio) / 60)),
    vespertina ? 16 : 8,
    ...here.map((a) => Math.floor(minutes(a.inicio) / 60)),
  );
  const h1 = Math.max(
    vespertina ? 21 : 20,
    ...agenda.map((h) => Math.ceil(minutes(h.fin) / 60)),
    ...here.map((a) => Math.ceil(minutes(a.fin) / 60)),
  );
  const scroller = useRef(null);
  const primera = Math.min(...agenda.map((h) => minutes(h.inicio) / 60));
  useEffect(() => {
    const box = scroller.current;
    if (!box) return;
    const alto = box.querySelector(".hour")?.offsetHeight || 0;
    box.scrollTop = Number.isFinite(primera)
      ? Math.max(0, (primera - h0 - (vespertina ? 1 : 0.65)) * alto)
      : 0;
  }, [start, view, primera, h0, vespertina]);
  if (view === "month")
    return (
      <div className="bigmonth" style={{ "--rows": dates.length / 7 }}>
        {legends.map((l) => (
          <b key={l}>{l}</b>
        ))}
        {dates.map((d) => (
          <div
            key={d}
            className={
              (d === now.today ? "istoday " : "") +
              (d.slice(5, 7) !== sel.slice(5, 7) ? "outside" : "")
            }
            onClick={() => pick(d)}
          >
            <button className="num" aria-label={long(d)}>
              {+d.slice(-2)}
            </button>
            {per(d)
              .slice(0, 3)
              .map((a) => (
                <button
                  key={a.id}
                  className="snippet"
                  style={{ "--color": team(a.equipo)?.color }}
                  onClick={(e) => {
                    e.stopPropagation();
                    show(a);
                  }}
                >
                  <b>{a.inicio}</b> {a.titulo || a.nombre}
                </button>
              ))}
            {per(d).length > 3 && (
              <button className="smalllink">+{per(d).length - 3} más</button>
            )}
          </div>
        ))}
      </div>
    );
  const nowM = minutes(now.time) - h0 * 60;
  return (
    <div
      className={"weekframe " + view + (vespertina ? " tarde" : "")}
      ref={scroller}
    >
      <div className="weekinner" style={{ "--count": dates.length }}>
        <div className="weekhead">
          <span className="zone">GMT-6</span>
          {dates.map((d, i) => (
            <button
              key={d}
              className={d === now.today ? "selectedday" : ""}
              onClick={() => pick(d)}
              aria-label={long(d)}
            >
              <span>
                {view === "day" ? part(d, { weekday: "long" }) : legends[i]}
              </span>
              <strong>{+d.slice(-2)}</strong>
            </button>
          ))}
        </div>
        <div
          className="timegrid"
          style={{ height: "calc(var(--hour) * " + (h1 - h0) + ")" }}
        >
          <div className="ruler">
            {range(h1 - h0 + 1).map((i) => (
              <span key={i} style={{ top: "calc(var(--hour) * " + i + ")" }}>
                {pad(i + h0)}:00
              </span>
            ))}
          </div>
          {dates.map((d, k) => (
            <div
              key={d}
              className={
                "column " +
                (d === now.today ? "istoday " : k > 4 ? "weekend" : "")
              }
            >
              {range(h1 - h0).map((i) => (
                <div aria-hidden="true" key={i} className="hour" />
              ))}
              {tramos(slots, d, now).map(({ inicio, fin, opciones }) => {
                const ocupada = per(d).some(
                  (m) => m.inicio < fin && m.fin > inicio,
                );
                const label =
                  opciones.length > 1
                    ? "Elegir horario activo"
                    : opciones[0].inicio + " – " + opciones[0].fin;
                return (
                  <button
                    key={inicio}
                    className={"slot-open" + (ocupada ? " ocupada" : "")}
                    aria-label={
                      "Nueva reunión, " +
                      long(d) +
                      " de " +
                      inicio +
                      " a " +
                      fin
                    }
                    title={label}
                    style={{
                      top:
                        "calc(var(--hour) * " +
                        (minutes(inicio) - h0 * 60) / 60 +
                        ")",
                      height:
                        "calc(var(--hour) * " +
                        (minutes(fin) - minutes(inicio)) / 60 +
                        ")",
                    }}
                    onClick={() =>
                      opciones.length === 1
                        ? edit(d, opciones[0].id)
                        : edit(d, opciones)
                    }
                  >
                    <span>
                      <Plus />
                      {!ocupada &&
                        (opciones.length > 1
                          ? opciones.length + " horarios"
                          : opciones[0].inicio)}
                    </span>
                  </button>
                );
              })}
              {position(per(d)).map(({ a, i, n, simultaneas }) => {
                if (simultaneas) {
                  const mas = simultaneas.length > 3;
                  return (
                    <div
                      className={
                        "paralelas" +
                        (simultaneas.length > 2 ? " compactas" : "")
                      }
                      key={a.id}
                      style={{
                        top:
                          "calc(var(--hour) * " +
                          (minutes(a.inicio) / 60 - h0) +
                          " + 3px)",
                      }}
                    >
                      {simultaneas.slice(0, mas ? 2 : 3).map((reu) => (
                        <button
                          key={reu.id}
                          onClick={() => show(reu)}
                          title={[
                            reu.titulo || reu.nombre,
                            team(reu.equipo)?.nombre,
                            etiquetaTurno(reu),
                          ].join(" · ")}
                          className={
                            "appointment" +
                            (reu.estado === "cancelada" ? " cancelled" : "")
                          }
                          style={{ "--color": team(reu.equipo)?.color }}
                        >
                          <b>{reu.titulo || reu.nombre}</b>
                          {simultaneas.length === 2 && (
                            <span>
                              {reu.inicio} – {reu.fin}
                            </span>
                          )}
                        </button>
                      ))}
                      {mas && (
                        <button
                          className="smalllink mas-turnos"
                          onClick={() => mostrarGrupo(simultaneas)}
                        >
                          +{simultaneas.length - 2} más
                        </button>
                      )}
                    </div>
                  );
                }
                const len = minutes(a.fin) - minutes(a.inicio),
                  narrow = n > 1 && view === "week";
                return (
                  <button
                    key={a.id}
                    title={
                      (a.titulo || a.nombre) +
                      " · " +
                      a.inicio +
                      " – " +
                      a.fin +
                      " · " +
                      a.direccion
                    }
                    onClick={() => show(a)}
                    className={
                      "appointment " +
                      (len < 50 ? "short " : "") +
                      (narrow ? "narrow " : "") +
                      (a.estado === "cancelada" ? "cancelled" : "")
                    }
                    style={{
                      "--color": team(a.equipo)?.color,
                      top:
                        "calc(var(--hour) * " +
                        (minutes(a.inicio) - 60 * h0) / 60 +
                        " + 3px)",
                      height:
                        "max(18px, calc(var(--hour) * " + len / 60 + " - 6px))",
                      left: "calc(" + (100 * i) / n + "% + 4px)",
                      width: "calc(" + 100 / n + "% - 8px)",
                    }}
                  >
                    <b>{a.titulo || a.nombre}</b>
                    <span>
                      {a.inicio}
                      {!narrow && " – " + a.fin}
                    </span>
                    {len >= 80 && !narrow && (
                      <small>
                        <MapPin size={13} />
                        {a.direccion}
                      </small>
                    )}
                  </button>
                );
              })}
              {d === now.today && nowM >= 0 && nowM < (h1 - h0) * 60 && (
                <div
                  aria-hidden
                  className="nowline"
                  style={{ top: "calc(var(--hour) * " + nowM / 60 + ")" }}
                />
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
function Meetings({
  items,
  team,
  show,
  empty = "No hay reuniones para esta fecha.",
}) {
  if (!items.length) return <Empty text={empty} />;
  return (
    <div className="meetings">
      {items.map((a) => (
        <button
          key={a.id}
          onClick={() => show(a)}
          style={{ "--color": team(a.equipo)?.color }}
        >
          <div className="when">
            <b>{a.inicio}</b>
            <small>{short(a.fecha)}</small>
          </div>
          <div className="meetingname">
            <b>{a.titulo || a.nombre}</b>
            <small>
              {team(a.equipo)?.nombre} · {a.direccion}
            </small>
          </div>
          <span className={"status " + a.estado}>{states[a.estado]}</span>
          <ChevronRight size={18} />
        </button>
      ))}
    </div>
  );
}
const blank = {
  teams: { nombre: "", color: colors[0] },
  slots: { inicio: "", fin: "" },
  users: { nombre: "", usuario: "", equipo: "" },
  meetings: {
    nombre: "",
    titulo: "",
    equipo: "",
    horario: "",
    direccion: "",
    telefono: "",
    personas: 1,
    notas: "",
    estado: "pendiente",
  },
};
function Editor({ kind, row, data, save, close, busy, error, setError, now }) {
  const [form, set] = useState({
    ...blank[kind],
    activo: true,
    ...row,
    password1: "",
    password2: "",
    ...(kind === "slots" && row.id && !horaCompleta(row)
      ? { inicio: "", fin: "" }
      : {}),
    ...(kind === "meetings" && row.id && row.horario == null
      ? { horario: "original" }
      : {}),
  });
  const [reveal, toggle] = useState(false);
  const newItem = !row.id;
  function field(key, label, props = {}) {
    const { hint, half, optional, choices, ...attrs } = props;
    const value = {
      name: key,
      "aria-label": label,
      value: form[key] ?? "",
      required: !optional,
      onChange: (e) => {
        set({
          ...form,
          ...(key === "fecha" ||
          (key === "equipo" && form.horario === "original")
            ? { horario: "" }
            : {}),
          ...(kind === "slots" && key === "inicio"
            ? { fin: e.target.value ? fmt(minutes(e.target.value) + 60) : "" }
            : {}),
          [key]: e.target.value,
        });
        setError("");
      },
      ...attrs,
    };
    return (
      <label className={half ? "half" : ""}>
        {label}
        {choices ? (
          <select {...value}>
            {choices.map(([val, title]) => (
              <option key={val} value={val}>
                {title}
              </option>
            ))}
          </select>
        ) : key === "notas" ? (
          <textarea {...value} />
        ) : (
          <input {...value} />
        )}
        {hint && <small>{hint}</small>}
      </label>
    );
  }
  const teamList = data.teams
    .filter((t) => t.activo || t.id === row.equipo)
    .map((t) => [
      t.id,
      t.nombre +
        (kind === "users"
          ? " · " + nombreColor(t.color) + " (" + t.color.toUpperCase() + ")"
          : ""),
    ]);
  const slots = data.slots
    .filter(
      (t) =>
        (t.activo &&
          (kind !== "meetings" ||
            form.fecha + " " + t.inicio > now.today + " " + now.time)) ||
        (row.id && t.id === row.horario && form.fecha === row.fecha),
    )
    .sort(
      (a, b) => a.inicio.localeCompare(b.inicio) || a.fin.localeCompare(b.fin),
    );
  const conservar =
    row.id &&
    row.horario == null &&
    row.fecha === form.fecha &&
    row.equipo === +form.equipo;
  const slot =
    form.horario === "original" && conservar
      ? row
      : slots.find((h) => h.id === +form.horario);
  const busyTeam = (id) =>
    slot &&
    clash(data.meetings, {
      ...form,
      equipo: id,
      inicio: slot.inicio,
      fin: slot.fin,
    });
  function example() {
    const code = crypto
      .getRandomValues(new Uint16Array(1))[0]
      .toString()
      .padStart(5, "0");
    const team = teamList.at(-1)?.[0];
    const value = { ...form };
    if (kind === "teams")
      Object.assign(value, {
        nombre: "Distrito Norte " + code,
        color: colors[data.teams.length % colors.length],
      });
    if (kind === "users") {
      if (!team) return setError("Primero crea un distrito activo.");
      const ficticia = "Muestra-" + crypto.randomUUID().slice(0, 10);
      Object.assign(value, {
        nombre: "Alex Prueba",
        usuario: "alex." + code,
        equipo: team,
        password1: ficticia,
        password2: ficticia,
      });
    }
    if (kind === "slots") {
      const start = range(23)
        .map((i) => ((i + 8) % 23) * 60)
        .find(
          (n) =>
            !data.slots.some(
              (h) => h.inicio === fmt(n) && h.fin === fmt(n + 60),
            ),
        );
      if (start === undefined)
        return setError("Elige otro horario manualmente.");
      Object.assign(value, { inicio: fmt(start), fin: fmt(start + 60) });
    }
    if (kind === "meetings") {
      const slots = data.slots.filter((h) => h.activo);
      if (!team || !slots.length)
        return setError("Primero activa un distrito y un horario.");
      const fecha = day(now.today, 1);
      const slot =
        slots.find(
          (h) =>
            h.inicio >= "09:00" &&
            !clash(data.meetings, { ...h, id: 0, fecha, equipo: team }),
        ) || slots[0];
      Object.assign(value, {
        fecha,
        horario: slot.id,
        equipo: clash(data.meetings, { ...slot, id: 0, fecha, equipo: team })
          ? ""
          : team,
        titulo: "Mesa de trabajo",
        nombre: "Alex Prueba",
        telefono: "00000" + code,
        direccion: "Sala de prueba",
        personas: 5,
      });
    }
    set(value);
    setError("");
  }
  const title =
    (newItem ? (kind === "meetings" ? "Nueva " : "Crear ") : "Editar ") +
    single[kind];
  function submit(e) {
    e.preventDefault();
    const payload = { ...form, kind };
    if (kind === "users") {
      if (form.password1 !== form.password2)
        return setError("Las contraseñas no coinciden.");
      if (
        (form.password1 || newItem) &&
        (form.password1.length < 8 || /^\d+$/.test(form.password1))
      )
        return setError(
          "Usa al menos 8 caracteres y evita una contraseña solo numérica.",
        );
      if (!/^[\p{L}\p{N}_.@+\-]+$/u.test(form.usuario.trim()))
        return setError("Usa letras, números o . @ + - _ sin espacios.");
    }
    if (kind === "slots" && !horaCompleta(form))
      return setError("Elige una hora en punto. El turno dura 60 minutos.");
    if (
      kind === "meetings" &&
      form.equipo &&
      busyTeam(+form.equipo) &&
      form.estado !== "cancelada"
    )
      return setError(
        "Ese distrito ya tiene una reunión. Elige otro distrito u horario.",
      );
    if (kind !== "users") {
      delete payload.password1;
      delete payload.password2;
    }
    for (const k of ["equipo", "horario", "personas"])
      if (k in payload) payload[k] = Number(form[k]) || null;
    save(payload);
  }
  return (
    <Modal
      title={title}
      close={close}
      size={kind === "meetings" ? "large" : ""}
    >
      <form onSubmit={submit} className="fields">
        {data.demo && newItem && (
          <button type="button" className="sample" onClick={example}>
            <FlaskConical />
            Rellenar con datos ficticios
          </button>
        )}
        {kind === "users" && (
          <>
            {field("nombre", "Nombre", {
              autoFocus: true,
              maxLength: 150,
              placeholder: "Nombre completo",
              autoComplete: "off",
            })}
            {!row.admin &&
              field("equipo", "Distrito", {
                choices: [["", "Elige un distrito"], ...teamList],
                hint: !teamList.length
                  ? "Crea o activa un distrito antes de continuar."
                  : "",
              })}
            {!row.admin && form.equipo && (
              <div className="color-current">
                <i
                  style={{
                    background: data.teams.find((t) => t.id === +form.equipo)
                      ?.color,
                  }}
                />{" "}
                {nombreColor(
                  data.teams.find((t) => t.id === +form.equipo)?.color ||
                    "#888888",
                )}
              </div>
            )}
            <div className="rule" />
            {field("usuario", "Usuario", {
              maxLength: 150,
              placeholder: "Ej. marina.demo",
              autoComplete: "off",
            })}
            <div className="passwords">
              {field(
                "password1",
                newItem ? "Contraseña" : "Nueva contraseña (opcional)",
                {
                  minLength: 8,
                  maxLength: 128,
                  optional: !newItem,
                  autoComplete: "new-password",
                  type: reveal ? "text" : "password",
                  hint: "Mínimo 8 caracteres. Incluye al menos una letra o símbolo.",
                },
              )}
              <Icon
                label={reveal ? "Ocultar contraseña" : "Mostrar contraseña"}
                fn={() => toggle(!reveal)}
              >
                {reveal ? <EyeOff /> : <Eye />}
              </Icon>
            </div>
            {field("password2", "Confirmar contraseña", {
              type: reveal ? "text" : "password",
              maxLength: 128,
              autoComplete: "new-password",
              optional: !newItem,
            })}
            {data.demo && (
              <p className="hint">
                <FlaskConical />
                Utiliza una contraseña ficticia. Para probar la cuenta, cierra
                la sesión de la agenda e ingresa con el nuevo usuario.
              </p>
            )}
          </>
        )}
        {kind === "teams" && (
          <>
            {field("nombre", "Nombre del distrito", {
              autoFocus: true,
              maxLength: 60,
              placeholder: "Ej. Atención regional",
            })}
            <div>
              <b>Color en el calendario</b>
              <div className="color-current">
                <i style={{ background: form.color }} />
                {nombreColor(form.color)} · {form.color.toUpperCase()}
              </div>
              <div className="palette">
                {colors.map((c) => (
                  <button
                    type="button"
                    key={c}
                    aria-label={"Color " + nombreColor(c)}
                    title={nombreColor(c)}
                    aria-pressed={form.color === c}
                    style={{ background: c }}
                    onClick={() => set({ ...form, color: c })}
                  >
                    {form.color === c && <Check size={16} />}
                  </button>
                ))}
                <input
                  aria-label="Color personalizado"
                  type="color"
                  value={form.color}
                  onChange={(e) => set({ ...form, color: e.target.value })}
                />
              </div>
            </div>
          </>
        )}
        {kind === "slots" && (
          <>
            {field("inicio", "Hora de inicio", {
              choices: [
                ["", "Elige una hora"],
                ...range(23).map((i) => [fmt(i * 60), horaCivil(fmt(i * 60))]),
              ],
              half: true,
              autoFocus: true,
            })}
            <label className="half">
              Hora final
              <input
                aria-label="Hora final"
                readOnly
                value={form.fin ? horaCivil(form.fin) : ""}
                placeholder="Automática"
              />
            </label>
            <p className="hint">
              <Clock3 />
              Cada turno empieza en punto y dura una hora. Se usa la hora de
              Mérida.
            </p>
            {row.id && (
              <p className="hint">
                Si cambias la hora, las reuniones ya registradas conservarán su
                hora original.
              </p>
            )}
          </>
        )}
        {kind === "meetings" && (
          <>
            {field("titulo", "Título (opcional)", {
              autoFocus: true,
              placeholder: "Ej. Revisión de avances",
              maxLength: 100,
              optional: true,
            })}
            {field("fecha", "Fecha", {
              type: "date",
              min: row.id && row.fecha < now.today ? row.fecha : now.today,
              max: "2099-12-31",
              half: true,
            })}
            {field("horario", "Horario", {
              half: true,
              choices: [
                ["", "Elige un horario"],
                ...(conservar
                  ? [["original", "Conservar " + etiquetaTurno(row)]]
                  : []),
                ...slots.map((h) => [
                  h.id,
                  etiquetaTurno(h) + (!h.activo ? " (inactivo)" : ""),
                ]),
              ],
            })}
            {!slots.length && !conservar && (
              <p className="hint">
                No hay horarios activos disponibles para esta fecha. Elige otro
                día.
              </p>
            )}
            {field("equipo", "Distrito", {
              optional: true,
              choices: [
                ["", "Asignar uno libre"],
                ...teamList.map(([i, n]) => [
                  i,
                  n + (busyTeam(i) ? " · ocupado" : ""),
                ]),
              ],
              half: true,
            })}
            {field("personas", "Asistentes", {
              type: "number",
              min: 1,
              max: 2147483647,
              half: true,
            })}
            {field("nombre", "Nombre de contacto", {
              maxLength: 100,
              placeholder: "Nombre completo",
              half: true,
            })}
            {field("telefono", "Teléfono", {
              type: "tel",
              inputMode: "numeric",
              placeholder: "10 dígitos",
              maxLength: 10,
              pattern: "[0-9]{10}",
              half: true,
            })}
            {field("direccion", "Dirección y referencias", {
              maxLength: 250,
              placeholder: "Sala, lugar o dirección",
            })}
            {field("notas", "Notas (opcional)", {
              optional: true,
              maxLength: 2000,
              rows: 2,
            })}
            {field("estado", "Estado", {
              choices: Object.entries(states).filter(
                ([k]) => !newItem || ["pendiente", "confirmada"].includes(k),
              ),
            })}
          </>
        )}
        {(kind === "teams" ||
          kind === "slots" ||
          (kind === "users" && !newItem && !row.admin)) && (
          <label className="switch">
            <input
              type="checkbox"
              checked={form.activo}
              onChange={(e) => set({ ...form, activo: e.target.checked })}
            />
            {cap(single[kind])} activo
          </label>
        )}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <footer>
          <button type="button" className="outline" onClick={close}>
            Cancelar
          </button>
          <button className="primary" disabled={busy}>
            {busy
              ? "Guardando…"
              : newItem
                ? kind === "meetings"
                  ? "Guardar reunión"
                  : title
                : "Guardar cambios"}
          </button>
        </footer>
      </form>
    </Modal>
  );
}
function Catalog({ kind, data, team, open, save, busy, error }) {
  const [selected, choose] = useState([]);
  const bulk = kind === "slots";
  useEffect(() => {
    if (bulk)
      choose((ids) => ids.filter((id) => data.slots.some((h) => h.id === id)));
  }, [data.slots, bulk]);
  async function change(active) {
    if (await save({ kind: "bulkSlots", ids: selected, activo: active })) {
      choose([]);
      if (status !== "all") set("all");
    }
  }
  const [q, search] = useState(""),
    [status, set] = useState(
      bulk && data.slots.some((h) => h.activo) ? "on" : "all",
    );
  const rows = [...data[kind]]
    .filter(
      (x) =>
        (status === "all" || x.activo === (status === "on")) &&
        (kind === "slots" || match(x, q)),
    )
    .sort((a, b) =>
      kind === "slots"
        ? a.inicio.localeCompare(b.inicio) || a.fin.localeCompare(b.fin)
        : b.id - a.id,
    );
  const titles = {
    teams: ["Distrito", "Usuarios", "Reuniones"],
    users: ["Nombre", "Usuario", "Distrito"],
    slots: ["Horario", "Duración", "Reuniones"],
  };
  return (
    <div className="catalog">
      <div className="catalogtools">
        {kind !== "slots" && (
          <label className="searchbox">
            <Search />
            <input
              aria-label={"Buscar " + labels[kind].toLowerCase()}
              placeholder={"Buscar " + labels[kind].toLowerCase()}
              value={q}
              onChange={(e) => search(e.target.value)}
            />
          </label>
        )}
        <select
          aria-label="Filtrar por estado"
          value={status}
          onChange={(e) => {
            set(e.target.value);
            choose([]);
          }}
        >
          <option value="all">Todos los estados</option>
          <option value="on">Activos</option>
          <option value="off">Inactivos</option>
        </select>
        {bulk && (
          <>
            <span className="counter">{selected.length} seleccionados</span>
            <button
              className="outline"
              disabled={!selected.length || busy}
              onClick={() => change(true)}
            >
              Activar
            </button>
            <button
              className="outline"
              disabled={!selected.length || busy}
              onClick={() => change(false)}
            >
              Desactivar
            </button>
          </>
        )}
      </div>
      {bulk && (
        <label className="bulk-all">
          <input
            type="checkbox"
            checked={!!rows.length && selected.length === rows.length}
            ref={(el) => {
              if (el)
                el.indeterminate =
                  !!selected.length && selected.length < rows.length;
            }}
            onChange={(e) =>
              choose(e.target.checked ? rows.map((r) => r.id) : [])
            }
          />
          Seleccionar todos los horarios visibles ({rows.length})
        </label>
      )}
      {bulk && error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <div className="tablebox">
        <table>
          <thead>
            <tr>
              {[...titles[kind], "Estado", ""].map((t) => (
                <th key={t}>{t}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                {kind === "teams" ? (
                  <>
                    <td>
                      <Tag item={r} />
                    </td>
                    <td data-col="Usuarios">
                      {data.users.filter((u) => u.equipo === r.id).length}
                    </td>
                    <td data-col="Reuniones">
                      {
                        data.meetings.filter(
                          (m) => m.equipo === r.id && m.estado !== "cancelada",
                        ).length
                      }
                    </td>
                  </>
                ) : kind === "users" ? (
                  <>
                    <td>
                      <div className="flex">
                        <span className="avatar">{ini(r.nombre)}</span>
                        <b>{r.nombre}</b>
                      </div>
                    </td>
                    <td>{r.usuario}</td>
                    <td>
                      {r.admin ? (
                        "Administrador"
                      ) : (
                        <Tag item={team(r.equipo)} />
                      )}
                    </td>
                  </>
                ) : (
                  <>
                    <td>
                      <div className="flex">
                        <input
                          type="checkbox"
                          aria-label={"Seleccionar " + r.inicio + " a " + r.fin}
                          checked={selected.includes(r.id)}
                          onChange={(e) =>
                            choose(
                              e.target.checked
                                ? [...selected, r.id]
                                : selected.filter((id) => id !== r.id),
                            )
                          }
                        />
                        <Clock3 size={17} />
                        <b>{etiquetaTurno(r)}</b>
                      </div>
                    </td>
                    <td>{minutes(r.fin) - minutes(r.inicio)} min</td>
                    <td data-col="Reuniones">
                      {
                        data.meetings.filter(
                          (m) => m.horario === r.id && m.estado !== "cancelada",
                        ).length
                      }
                    </td>
                  </>
                )}
                <td>
                  <span
                    className={
                      "status " + (r.activo ? "confirmada" : "cancelada")
                    }
                  >
                    {r.activo ? "Activo" : "Inactivo"}
                  </span>
                </td>
                <td>
                  <div className="row-actions">
                    <button className="editbtn" onClick={() => open(kind, r)}>
                      <SquarePen />
                      Editar
                    </button>
                    {bulk && (
                      <button
                        className="editbtn remove-slot"
                        title="Eliminar horario"
                        aria-label={
                          "Eliminar horario de " + r.inicio + " a " + r.fin
                        }
                        onClick={() => open("deleteSlot", r)}
                      >
                        <Trash2 />
                        Eliminar
                      </button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!rows.length && <Empty text="No hay registros que coincidan." />}
      </div>
    </div>
  );
}
function SwitchForm({ save, busy, error, close }) {
  const [user, setUser] = useState(""),
    [pass, setPass] = useState("");
  return (
    <form
      className="fields"
      onSubmit={(e) => {
        e.preventDefault();
        save({ kind: "switch", usuario: user, password: pass });
      }}
    >
      <p className="hint">
        <ShieldCheck />
        Usa las claves de la agenda de prueba. Tu sesión de ChatGPT seguirá
        abierta.
      </p>
      <div className="profiles">
        {[
          ["admin.demo", "Administrador"],
          ["usuario.demo", "Usuario"],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className="outline"
            aria-pressed={user === key}
            onClick={() => {
              setUser(key);
              setPass("");
            }}
          >
            <b>{label}</b>
            <small>{key}</small>
          </button>
        ))}
      </div>
      <label>
        Usuario
        <input
          required
          autoComplete="off"
          value={user}
          onChange={(e) => setUser(e.target.value)}
          placeholder="Usuario de prueba"
        />
      </label>
      <label>
        Contraseña
        <input
          required
          type="password"
          maxLength={128}
          autoComplete="off"
          value={pass}
          onChange={(e) => setPass(e.target.value)}
        />
      </label>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <footer>
        {close && (
          <button className="outline" type="button" onClick={close}>
            Cancelar
          </button>
        )}
        <button className="primary" disabled={busy}>
          Entrar
        </button>
      </footer>
    </form>
  );
}
function token() {
  return document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
}
export default function Agenda() {
  const [data, replace] = useState(null),
    [now, setNow] = useState(null),
    [sel, select] = useState(""),
    [page, navigate] = useState("cal"),
    [view, mode] = useState("week");
  const [modal, dialog] = useState(null),
    [q, search] = useState(""),
    [hidden, setHidden] = useState([]),
    [status, filter] = useState(""),
    [toast, notify] = useState(""),
    [error, setError] = useState(""),
    [busy, lock] = useState(false);
  const [mobile, drawer] = useState(false),
    [adminMenu, expand] = useState(true),
    [picker, pop] = useState(false),
    [collapsed, collapse] = useState(false);
  const datebox = useRef(null);
  function clear() {
    setError("");
    dialog(null);
    pop(false);
    drawer(false);
    search("");
  }
  function open(kind, row = {}) {
    clear();
    dialog({ kind, row });
  }
  function go(name) {
    clear();
    navigate(name);
  }
  function show(a) {
    open("detail", a);
  }
  function edit(d = sel, slotId = null) {
    if (Array.isArray(slotId))
      return open("chooseSlot", { fecha: d, slots: slotId });
    if (
      slotId &&
      !data.slots.some(
        (x) =>
          x.id === slotId &&
          x.activo &&
          d + " " + x.inicio > now.today + " " + now.time,
      )
    )
      return;
    if (!data.slots.some((x) => x.activo))
      return notify("No hay horarios activos.");
    let fecha = d < now.today ? now.today : d;
    if (
      fecha === now.today &&
      !data.slots.some((x) => x.activo && x.inicio > now.time)
    )
      fecha = day(fecha, 1);
    open("meetings", {
      fecha,
      horario: slotId || "",
      equipo: data.teams.some((t) => t.activo && t.id === data.me.equipo)
        ? data.me.equipo
        : "",
    });
  }
  function pick(d) {
    go("cal");
    select(d);
    mode("day");
  }
  async function request(op) {
    const res = await fetch("/api/agenda", {
      cache: "no-store",
      ...(op
        ? {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              "X-Agenda": "1",
              "X-CSRFToken": token(),
            },
            body: JSON.stringify({ ...op, revision: data.revision }),
          }
        : {}),
    });
    if (res.redirected && res.url.includes("/entrar/")) {
      location.reload();
      return;
    }
    if (!res.headers.get("content-type")?.includes("json"))
      throw new Error("No se pudo abrir la agenda. Recarga la página.");
    const json = await res.json();
    if (!res.ok)
      throw new Error(json.error || "No se pudo guardar. Revisa los datos.");
    if (!op || ["switch", "logout", "reset"].includes(op.kind))
      setHidden(ocultosIniciales(json));
    replace(json);

    if (
      !op &&
      json.admin &&
      new URLSearchParams(location.search).get("vista") === "reporte"
    )
      navigate("report");
    if (!json.admin)
      navigate((prev) => (["cal", "list"].includes(prev) ? prev : "cal"));
  }
  useEffect(() => {
    const n = clock();
    setNow(n);
    select(n.today);
    const resize = () => {
      if (window.innerWidth > 1000) drawer(false);
    };
    resize();
    if (window.innerWidth < 790) mode("day");
    const timer = setInterval(() => setNow(clock()), 30000);
    const away = (e) => {
      if (!datebox.current?.contains(e.target)) pop(false);
    };
    const esc = (e) => {
      if (e.key === "Escape") {
        pop(false);
        drawer(false);
      }
    };
    const switched = (e) => {
      if (e.key === "agenda:perfil") location.reload();
    };
    window.addEventListener("storage", switched);
    window.addEventListener("resize", resize);
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", esc);
    request().catch((e) => setError(e.message));
    return () => {
      clearInterval(timer);
      window.removeEventListener("storage", switched);
      window.removeEventListener("resize", resize);
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", esc);
    };
  }, []);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => notify(""), 3200);
    return () => clearTimeout(t);
  }, [toast]);
  async function save(op) {
    if (busy) return;
    lock(true);
    setError("");
    try {
      await request(op);
      if (
        [
          "switch",
          "logout",
          "bulkSlots",
          "deleteMeeting",
          "deleteSlot",
        ].includes(op.kind)
      ) {
        clear();
        if (op.kind === "switch" || op.kind === "logout") {
          go("cal");
          select(now.today);
          filter("");
          try {
            window.localStorage.setItem("agenda:perfil", String(Date.now()));
          } catch {}
        }
        notify(
          {
            switch: "Sesión iniciada",
            deleteSlot: "Horario eliminado. Se conservaron las reuniones.",
            logout: "Sesión de prueba cerrada",
            deleteMeeting: "Reunión eliminada",
            bulkSlots:
              op.ids?.length +
              " horarios " +
              (op.activo ? "activados" : "desactivados"),
          }[op.kind],
        );
        return true;
      }
      if (op.kind === "reset") {
        go("cal");
        setHidden([]);
        filter("");
        select(now.today);
      }
      if (op.kind === "meetings" && !op.onlyStatus) {
        const target = data.slots.find((h) => h.id === op.horario);
        if (target)
          requestAnimationFrame(() => {
            const box = document.querySelector(".weekframe"),
              cell = box?.querySelector(".hour");
            const label = box?.querySelector(".ruler span");
            if (box && cell && label)
              box.scrollTop = Math.max(
                0,
                ((minutes(target.inicio) - minutes(label.textContent)) / 60 -
                  1) *
                  cell.offsetHeight,
              );
          });
        select(op.fecha);
        filter(op.estado === "cancelada" ? "cancelada" : "");
        if (!["cal", "list"].includes(page)) go("cal");
      }
      clear();
      notify(
        op.kind === "reset"
          ? "Datos de prueba restablecidos"
          : op.id
            ? "Cambios guardados"
            : cap(single[op.kind]) +
              (op.kind === "meetings" ? " guardada" : " creado"),
      );
    } catch (e) {
      setError(e.message);
    } finally {
      lock(false);
    }
  }
  if (!data || !now)
    return (
      <main className="loading">
        {error ? (
          <>
            <TriangleAlert />
            {error}
            <button className="outline" onClick={() => location.reload()}>
              Reintentar
            </button>
          </>
        ) : (
          <>
            <LoaderCircle className="spin" /> Cargando agenda…
          </>
        )}
      </main>
    );
  if (data.locked)
    return (
      <main className="locked">
        <section>
          <img src="/favicon.svg" alt="" width="42" />
          <h1>Agenda Centralizada</h1>
          <SwitchForm save={save} busy={busy} error={error} />
        </section>
      </main>
    );
  const { meetings, teams, me, admin, demo } = data;
  const team = (id) => teams.find((t) => t.id === id);

  const clean = meetings.filter((a) => !hidden.includes(a.equipo)).sort(ord);
  const items = clean.filter((a) =>
    status ? a.estado === status : page === "list" || a.estado !== "cancelada",
  );
  const upcoming = clean
    .filter(
      (a) =>
        a.fecha + " " + a.inicio > now.today + " " + now.time &&
        ["pendiente", "confirmada"].includes(a.estado),
    )
    .slice(0, 8);
  const catalog = admin && ["users", "teams", "slots"].includes(page);
  const daily = items.filter(
    (a) => a.fecha === sel && a.estado !== "cancelada",
  );
  const logout = demo ? (
    <button
      className="outline changeuser"
      disabled={busy}
      onClick={() => save({ kind: "logout" })}
    >
      <LogOut /> Cerrar sesión
    </button>
  ) : (
    <form method="post" action="/salir/">
      <input type="hidden" name="csrfmiddlewaretoken" value={token()} />
      <button className="outline changeuser">
        <LogOut /> Cerrar sesión
      </button>
    </form>
  );
  const shiftDate = (n) =>
    select(
      page === "cal" && view === "month"
        ? shift(sel, n)
        : day(sel, n * (view === "week" && page === "cal" ? 7 : 1)),
    );
  const nav = (k, I) => (
    <button
      className={"nav " + (k === page ? "active" : "")}
      aria-current={k === page ? "page" : undefined}
      onClick={() => go(k)}
    >
      <I />
      {labels[k]}
    </button>
  );
  const group = (
    <TeamFilters
      teams={teams.filter(
        (t) =>
          t.activo ||
          t.id === me.equipo ||
          meetings.some((m) => m.equipo === t.id),
      )}
      hidden={hidden}
      setHidden={setHidden}
    />
  );
  const r = modal?.row;
  return (
    <div
      className={
        "shell " + (mobile ? "drawer " : "") + (collapsed ? "closed" : "")
      }
    >
      {mobile && (
        <button
          className="shade"
          aria-label="Cerrar menú"
          onClick={() => drawer(false)}
        />
      )}
      <aside>
        <button className="brand" onClick={() => go("cal")}>
          <img
            alt=""
            width={42}
            height={42}
            src={demo ? "/favicon.svg" : "/static/favicon.svg"}
          />
          <span>
            Agenda
            <br />
            Centralizada
          </span>
        </button>
        <div className="sidescroll">
          <nav>
            {nav("cal", CalendarDays)}
            {nav("list", ListChecks)}
          </nav>
          {admin && (
            <section className="adminmenu">
              <button
                aria-expanded={adminMenu}
                className="between"
                onClick={() => expand(!adminMenu)}
              >
                <h3>Administración</h3>
                {adminMenu ? <ChevronDown /> : <ChevronRight />}
              </button>
              {adminMenu && (
                <nav>
                  <button onClick={() => location.assign("/gestion/usuarios/")}>
                    <Users /> Usuarios
                  </button>
                  <button
                    onClick={() => location.assign("/gestion/contactos/")}
                  >
                    <UserRound /> Contactos
                  </button>
                  <button onClick={() => location.assign("/gestion/citas/")}>
                    <ListChecks /> Seguimiento
                  </button>
                  <button onClick={() => location.assign("/gestion/diario/")}>
                    <Phone /> Llamadas por día
                  </button>
                  {nav("teams", UsersRound)}
                  {nav("slots", Clock3)}
                  {nav("report", ChartColumn)}
                  <button onClick={() => location.assign("/gestion/mapa/")}>
                    <MapPin /> Mapa de sesiones
                  </button>
                </nav>
              )}
            </section>
          )}
          {group}
        </div>
        <div className="switcher">
          {!modal && error && !catalog && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {logout}
        </div>
        <button className="profile" onClick={() => open("profile")}>
          <span className="avatar">{ini(me.nombre)}</span>
          <span>
            <b>{me.nombre}</b>
            <small>{admin ? "Administrador" : "Usuario"}</small>
          </span>
          <ChevronsUpDown />
        </button>
      </aside>
      <main>
        <header>
          <div className="flex headleft">
            <Icon label="Menú" extra="mobileonly" fn={() => drawer(true)}>
              <Menu />
            </Icon>
            <Icon
              label={collapsed ? "Mostrar menú" : "Ocultar menú"}
              extra="desktop collapse"
              fn={() => collapse(!collapsed)}
            >
              {collapsed ? <PanelLeftOpen /> : <PanelLeftClose />}
            </Icon>
            <h1>{labels[page]}</h1>
            {demo && (
              <button className="demo" onClick={() => open("demo")}>
                <FlaskConical />
                Modo de prueba
              </button>
            )}
          </div>
          <div className="flex headright">
            <Icon label="Buscar reuniones" fn={() => open("search")}>
              <Search />
            </Icon>
            <Icon
              label="Próximas reuniones"
              extra={upcoming.length ? "marked" : ""}
              fn={() => open("alerts")}
            >
              <Bell />
            </Icon>
            <div className="sep" />
            <button
              className="primary"
              onClick={() => (catalog ? open(page) : edit())}
            >
              <Plus />
              <span>{catalog ? "Crear " + single[page] : "Nueva reunión"}</span>
            </button>
          </div>
        </header>
        {(page === "cal" || page === "list") && (
          <div className="toolbar">
            <div className="datecontrols">
              <button
                className="outline todaybtn"
                onClick={() => select(now.today)}
              >
                Hoy
              </button>
              <div className="prevnext">
                <Icon label="Anterior" fn={() => shiftDate(-1)}>
                  <ChevronLeft />
                </Icon>
                <Icon label="Siguiente" fn={() => shiftDate(1)}>
                  <ChevronRight />
                </Icon>
              </div>
              <div ref={datebox} className="datebox">
                <button
                  className="datetitle"
                  aria-expanded={picker}
                  onClick={() => pop(!picker)}
                >
                  {page === "list" || view === "day" ? long(sel) : month(sel)}
                  <ChevronDown />
                </button>
                {picker && (
                  <div className="popup">
                    <MonthPick
                      selected={sel}
                      today={now.today}
                      choose={(d) => {
                        select(d);
                        pop(false);
                      }}
                    />
                  </div>
                )}
              </div>
            </div>
            <div className="viewcontrols">
              {page === "cal" && (
                <div className="segment">
                  {[
                    ["day", "Día"],
                    ["week", "Semana"],
                    ["month", "Mes"],
                  ].map(([v, l]) => (
                    <button
                      key={v}
                      aria-pressed={view === v}
                      onClick={() => mode(v)}
                    >
                      {l}
                    </button>
                  ))}
                </div>
              )}
              <button
                className={
                  "outline filter " +
                  (status || hidden.length ? "filtered" : "")
                }
                onClick={() => open("filters")}
              >
                <SlidersHorizontal />
                Filtros{(status || hidden.length > 0) && <i />}
              </button>
            </div>
          </div>
        )}
        {page === "cal" && (
          <CalendarView
            view={view}
            sel={sel}
            now={now}
            items={items}
            team={team}
            show={show}
            edit={edit}
            slots={data.slots}
            mostrarGrupo={(reuniones) => open("simultaneas", { reuniones })}
            pick={pick}
          />
        )}
        {page === "list" && (
          <div className="listwrap">
            <div className="listactions">
              <b>{daily.length} reuniones sin cancelar</b>
              <button
                disabled={!daily.length}
                className="outline"
                onClick={() => exportarDia(daily, team, sel)}
              >
                <Download />
                Exportar CSV
              </button>
              <button
                disabled={!daily.length}
                className="outline"
                onClick={() => window.print()}
              >
                <Printer />
                Imprimir
              </button>
            </div>
            <div className="printlist">
              <h2>
                Lista del día · {long(sel)} de {sel.slice(0, 4)}
              </h2>
              {daily.map((x) => (
                <section key={x.id}>
                  <b>
                    {x.inicio} – {x.fin} · {team(x.equipo)?.nombre} ·{" "}
                    {x.titulo || x.nombre}
                  </b>
                  <p>
                    {x.nombre} · {x.telefono} · {x.direccion}
                  </p>
                  <p>
                    {x.personas} asistentes · {states[x.estado]} · {x.notas}
                  </p>
                </section>
              ))}
            </div>
            <Meetings
              items={items.filter((a) => a.fecha === sel)}
              team={team}
              show={show}
            />
          </div>
        )}
        {catalog && (
          <Catalog
            save={save}
            busy={busy}
            error={modal ? null : error}
            key={page}
            kind={page}
            data={data}
            team={team}
            open={open}
          />
        )}
        {admin && page === "report" && (
          <Reporte data={data} sel={sel} actualizar={replace} Tag={Tag} />
        )}
      </main>
      {modal &&
        ["users", "teams", "slots", "meetings"].includes(modal.kind) && (
          <Editor
            key={modal.kind}
            kind={modal.kind}
            data={data}
            row={r}
            close={clear}
            save={save}
            busy={busy}
            now={now}
            error={error}
            setError={setError}
          />
        )}
      {modal?.kind === "simultaneas" && (
        <Modal title={etiquetaTurno(r.reuniones[0])} close={clear} size="large">
          <p>
            {long(r.reuniones[0].fecha)} · {r.reuniones.length} reuniones
          </p>
          <Meetings items={r.reuniones} team={team} show={show} />
        </Modal>
      )}
      {modal?.kind === "chooseSlot" && (
        <Modal title="Elegir horario activo" close={clear}>
          <div className="details">
            <p>{long(r.fecha)}</p>
            {r.slots.map((h) => (
              <button
                key={h.id}
                className="outline"
                onClick={() => edit(r.fecha, h.id)}
              >
                <Clock3 />
                {h.inicio} – {h.fin}
              </button>
            ))}
          </div>
        </Modal>
      )}
      {admin && modal?.kind === "deleteSlot" && (
        <Modal title="¿Eliminar horario?" close={clear}>
          <p>
            El turno de <b>{etiquetaTurno(r)}</b> dejará de estar disponible
            para nuevas reuniones.
          </p>
          <p>
            Las reuniones ya registradas conservarán su fecha, hora, distrito y
            demás datos.
          </p>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <footer>
            <button className="outline" onClick={clear}>
              Cancelar
            </button>
            <button
              className="primary danger"
              disabled={busy}
              onClick={() => save({ kind: "deleteSlot", id: r.id })}
            >
              <Trash2 />
              Eliminar horario
            </button>
          </footer>
        </Modal>
      )}
      {admin && modal?.kind === "delete" && (
        <Modal title="¿Eliminar esta reunión?" close={clear}>
          <p>
            Se eliminará de forma permanente la reunión {r.titulo || r.nombre}{" "}
            del {long(r.fecha)} a las {r.inicio}. Para conservarla en el
            historial, cambia su estado a Cancelada.
          </p>
          {error && <p role="alert">{error}</p>}
          <footer>
            <button className="outline" onClick={clear}>
              Volver
            </button>
            <button
              disabled={busy}
              className="primary danger"
              onClick={() => save({ kind: "deleteMeeting", id: r.id })}
            >
              Eliminar definitivamente
            </button>
          </footer>
        </Modal>
      )}
      {modal?.kind === "detail" && (
        <Modal title={r.titulo || r.nombre} close={clear}>
          <div className="details">
            <div className="between">
              <Tag item={team(r.equipo)} />
              <span className={"status " + r.estado}>{states[r.estado]}</span>
            </div>
            <p>
              <CalendarDays />
              {long(r.fecha)} de {r.fecha.slice(0, 4)}
            </p>
            <p>
              <Clock3 />
              {r.inicio} – {r.fin}
            </p>
            <p>
              <MapPin />
              {r.direccion}
            </p>
            <p>
              <UserRound />
              {r.nombre}
            </p>
            <p>
              <Phone />
              {r.telefono}
            </p>
            <p>
              <Users />
              {r.personas} asistentes
            </p>
            {r.notas && <div className="notes">{r.notas}</div>}
            <a href={"/gestion/citas/" + r.id + "/"}>
              Seguimiento, mapa y asistencia
            </a>
            <label>
              Cambiar estado
              <select
                value={r.estado}
                disabled={busy}
                onChange={(e) =>
                  save({
                    kind: "meetings",
                    id: r.id,
                    onlyStatus: true,
                    estado: e.target.value,
                  })
                }
              >
                {Object.entries(states).map(([k, label]) => (
                  <option key={k} value={k}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
            <footer>
              {admin && (
                <button className="deletebtn" onClick={() => open("delete", r)}>
                  <Trash2 />
                  Eliminar
                </button>
              )}
              <button className="outline" onClick={() => pick(r.fecha)}>
                Ver día
              </button>
              <button className="primary" onClick={() => open("meetings", r)}>
                <SquarePen />
                Editar reunión
              </button>
            </footer>
          </div>
        </Modal>
      )}
      {modal?.kind === "filters" && (
        <Modal title="Filtros" close={clear}>
          <div className="details">
            <label>
              Estado
              <select value={status} onChange={(e) => filter(e.target.value)}>
                <option value="">
                  {page === "list"
                    ? "Todos los estados"
                    : "Todas excepto canceladas"}
                </option>
                {Object.entries(states).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            {group}
            <footer>
              <button
                className="outline"
                onClick={() => {
                  setHidden(ocultosIniciales(data));
                  filter("");
                }}
              >
                Restablecer
              </button>
              <button className="primary" onClick={clear}>
                Ver resultados
              </button>
            </footer>
          </div>
        </Modal>
      )}
      {modal?.kind === "search" && (
        <Modal title="Buscar reuniones" close={clear} size="large">
          <label className="searchbox">
            <Search />
            <input
              autoFocus
              placeholder="Título, contacto, teléfono o dirección"
              value={q}
              onChange={(e) => search(e.target.value)}
            />
          </label>
          <Meetings
            team={team}
            items={
              q
                ? clean.filter(
                    (a) =>
                      match(a, q) ||
                      norm(team(a.equipo)?.nombre || "").includes(norm(q)),
                  )
                : upcoming
            }
            show={show}
            empty="No hay coincidencias."
          />
        </Modal>
      )}
      {modal?.kind === "alerts" && (
        <Modal title="Próximas reuniones" close={clear} size="large">
          <Meetings
            items={upcoming}
            team={team}
            show={show}
            empty="No hay reuniones pendientes."
          />
        </Modal>
      )}
      {modal?.kind === "demo" && (
        <Modal title="Modo de prueba" close={clear}>
          <div className="details">
            <p>
              Esta agenda privada guarda tus cambios de prueba. Utiliza datos
              ficticios. Las cuentas creadas aquí pueden usarse dentro de la
              demostración. El acceso al sitio sigue reservado a su titular.
            </p>
            {admin && (
              <p>
                Restablecer los datos reemplaza todos los cambios de la
                demostración por los ejemplos iniciales.
              </p>
            )}
            <footer>
              <button className="outline" onClick={clear}>
                Cerrar
              </button>
              {admin && (
                <button className="primary" onClick={() => open("reset")}>
                  <RotateCcw />
                  Restablecer datos
                </button>
              )}
            </footer>
          </div>
        </Modal>
      )}
      {admin && modal?.kind === "reset" && (
        <Modal title="¿Restablecer la agenda?" close={clear}>
          <p>
            Se eliminarán las reuniones, usuarios, distritos y horarios que
            agregaste a esta prueba.
          </p>
          {error && <p role="alert">{error}</p>}
          <footer>
            <button className="outline" onClick={clear}>
              Cancelar
            </button>
            <button
              disabled={busy}
              className="primary"
              onClick={() => save({ kind: "reset" })}
            >
              Sí, restablecer
            </button>
          </footer>
        </Modal>
      )}
      {modal?.kind === "profile" && (
        <Modal title={me.nombre} close={clear}>
          <div className="details">
            <p>
              <ShieldCheck />
              {admin ? "Administrador" : "Usuario"} · {me.usuario}
            </p>
            <p>
              <Clock3 />
              Mérida, Yucatán · GMT-6
            </p>
            {demo ? (
              <>
                {error && <p role="alert">{error}</p>}
                <button className="outline" onClick={() => open("demo")}>
                  <FlaskConical />
                  Modo de prueba
                </button>
              </>
            ) : (
              <>
                <a className="outline" href="/perfil/">
                  Mi perfil
                </a>
                <a className="outline" href="/clasica/">
                  Calendario clásico
                </a>
              </>
            )}
            {logout}
          </div>
        </Modal>
      )}
      {toast && (
        <div className="toast" role="status">
          <CheckCircle2 />
          {toast}
        </div>
      )}
    </div>
  );
}
