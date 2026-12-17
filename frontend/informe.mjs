import { PDFDocument, StandardFonts, rgb } from "pdf-lib";
import { clock, states } from "./calendario.mjs";
import {
  resumen,
  tramo,
  conActividad,
  sectores,
  porcentaje,
  escala,
  numero as format,
  fechaCorta as date,
} from "./estadisticas.mjs";
export { resumen };
const ink = "#24223a",
  purple = "#6846df",
  muted = "#605e78",
  gray = "#f5f5fa",
  line = "#e6e5ef";
const color = (hex) =>
  rgb(...[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255));

function graficasPDF({ page, box, txt, datos, pagina }) {
  const dias = tramo(datos, pagina);
  const izq = 38,
    fin = 574;
  const periodo = date(dias[0].fecha) + " al " + date(dias.at(-1).fecha);
  const marca = "#0b7b6c",
    suave = "#97dacb";
  function pintarSerie(campo, titulo, top, nota) {
    const max = Math.max(...dias.map((d) => d[campo]));
    const { tope, marcas } = escala(max);
    const eje = izq + Math.max(28, 5 * format(tope).length + 6);
    const paso = (fin - eje) / dias.length,
      alto = 64,
      base = top + 94;
    const x = (i) => eje + paso * (i + 0.5),
      y = (v) => base - (alto * v) / tope;
    const posicion = (v, i) => ({ x: x(i), y: 792 - y(v) });
    const ancho = Math.min(paso * 0.62, 34);
    txt(titulo, izq, top, 12.5, true);
    if (campo === "n") {
      box(398, top + 4, 7, 7, marca);
      txt("Realizadas", 410, top + 1, 9, false, muted);
      box(474, top + 4, 7, 7, suave);
      txt("Otras sin cancelar", 486, top + 1, 9, false, muted);
    } else txt(nota, fin, top + 2, 9.3, true, muted, 278, "right");
    for (const v of marcas) {
      box(eje, y(v), fin - eje, 0.65, line);
      txt(
        format(v),
        eje - 6,
        y(v) - 4.7,
        8,
        false,
        muted,
        eje - izq - 2,
        "right",
      );
    }
    const densidad = Math.ceil((5 * format(max).length + 4) / paso);
    const salto = Math.ceil(29 / paso);
    dias.forEach((d, i) => {
      const v = d[campo];
      if (campo === "acumulado") {
        if (i)
          page.drawLine({
            start: posicion(dias[i - 1][campo], i - 1),
            end: posicion(v, i),
            thickness: 1.75,
            color: color(purple),
          });
        page.drawCircle({
          ...posicion(v, i),
          size: 2.8,
          color: color(purple),
          borderColor: color("#ffffff"),
          borderWidth: 0.9,
        });
      } else {
        if (v > 0)
          box(
            x(i) - ancho / 2,
            y(v),
            ancho,
            base - y(v),
            campo === "n" ? suave : "#9476ed",
          );
        if (campo === "n" && d.r)
          box(x(i) - ancho / 2, y(d.r), ancho, base - y(d.r), marca);
      }
      if (
        (dias.length <= 14 || v > 0) &&
        (dias.length - 1 - i) % densidad === 0
      ) {
        const label = format(v),
          tam = paso < 25 ? 7.3 : 8.7;
        const anchoLabel = label.length * tam * 0.56;
        const cx = Math.min(
          fin - anchoLabel / 2,
          Math.max(eje + anchoLabel / 2, x(i)),
        );
        txt(label, cx, y(v) - 13, tam, true, ink, 100, "center");
      }
      if ((i % salto === 0 && dias.length - i > salto) || i === dias.length - 1)
        txt(
          date(d.fecha).slice(0, 5),
          Math.min(fin - 10, x(i)),
          base + 5,
          8,
          false,
          muted,
          28,
          "center",
        );
    });
  }
  pintarSerie("p", "Asistentes previstos por día", 141, periodo);
  pintarSerie(
    "acumulado",
    "Asistentes previstos acumulados",
    264,
    format(dias.at(-1).acumulado) + " previstos al " + date(dias.at(-1).fecha),
  );
  pintarSerie("n", "Reuniones por día", 387);
  box(38, 505, 536, 1, line);
  txt("Reuniones por distrito", 38, 515, 13.5, true);
  txt(
    date(datos.desde) +
      " al " +
      date(datos.hasta) +
      "  ·  " +
      format(datos.n) +
      " en total",
    574,
    517,
    9.3,
    true,
    muted,
    320,
    "right",
  );
  const activos = datos.distritos.filter((d) => d.n).sort((a, b) => b.n - a.n);
  const leyenda =
    activos.length <= 10
      ? activos
      : [
          ...activos.slice(0, 9),
          {
            nombre: "Otros " + (activos.length - 9) + " distritos",
            n: activos.slice(9).reduce((a, d) => a + d.n, 0),
            color: "#85879b",
          },
        ];
  const partes = sectores(leyenda, 81);
  const cy = 623,
    cx = 140;
  partes.forEach((d, i) => {
    page.drawSvgPath(d.path, {
      x: cx,
      y: 792 - cy,
      color: color(d.color),
      borderWidth: partes.length > 1 ? 1 : 0,
      borderColor: color("#ffffff"),
    });
    const fila = cy - partes.length * 8 + i * 16;
    if (i % 2 === 0) box(250, fila, 324, 16, gray);
    box(257, fila + 4, 8, 8, d.color);
    txt(d.nombre, 273, fila + 2.3, 9.3, true, ink, 177);
    txt(format(d.n), 497, fila + 2.3, 9.3, true, ink, 45, "right");
    txt(d.pct, 565, fila + 2.3, 9.3, false, muted, 58, "right");
  });
  txt(
    "El acumulado suma los asistentes previstos y puede incluir a una misma persona en varias reuniones.",
    38,
    714,
    9.2,
    false,
    muted,
  );
}

export async function informe(data, desde, hasta, id = "") {
  if (!data.admin && !data.reportes)
    throw new Error("Se requiere una cuenta administradora.");
  const datos = resumen(data, desde, hasta, id);
  const { scope, distritos, counts, n, p, r } = datos;
  const doc = await PDFDocument.create();
  doc.setTitle("Agenda Centralizada | Reporte ejecutivo de reuniones");
  doc.setAuthor("Agenda Centralizada");
  const regular = await doc.embedFont(StandardFonts.Helvetica),
    bold = await doc.embedFont(StandardFonts.HelveticaBold);
  const safe = new Set(regular.getCharacterSet()),
    { today, time } = clock();
  const cols = ["#16846c", "#3783dc", "#805ce3", "#d87035"];
  const groups = [distritos.slice(0, 9)];
  for (let i = 9; i < distritos.length; i += 14)
    groups.push(distritos.slice(i, i + 14));
  const paginas = conActividad(datos);
  const totalPaginas = groups.length + paginas.length;
  for (let idx = 0; idx < totalPaginas; idx++) {
    const rows = groups[idx];
    const page = doc.addPage([612, 792]);
    function box(x, y, w, h, c) {
      page.drawRectangle({
        x,
        y: 792 - y - h,
        width: w,
        height: h,
        color: color(c),
      });
    }
    function txt(
      value,
      x,
      y,
      size = 11,
      weight = false,
      c = ink,
      max = 530,
      align = "left",
    ) {
      const font = weight ? bold : regular;
      let t = Array.from(String(value).normalize("NFC"))
        .map((ch) => (safe.has(ch.codePointAt(0)) ? ch : "?"))
        .join("");
      const width = (t) => font.widthOfTextAtSize(t, size);
      if (width(t) > max) {
        while (t && width(t + "…") > max) t = t.slice(0, -1);
        t += "…";
      }
      page.drawText(t, {
        x:
          x -
          (align === "right"
            ? width(t)
            : align === "center"
              ? width(t) / 2
              : 0),
        y: 792 - y - size,
        size,
        font,
        color: color(c),
      });
    }
    box(0, 0, 612, 6, purple);
    box(38, 30, 27, 26, purple);
    box(43, 36, 17, 15, "#ffffff");
    box(43, 39, 17, 2, purple);
    for (let i = 0; i < 3; i++) box(45 + i * 5, 44, 3, 3, purple);
    txt("Agenda Centralizada", 75, 35, 13, true);
    txt(
      data.demo ? "DATOS DE PRUEBA" : "USO INTERNO",
      574,
      36,
      9,
      true,
      purple,
      190,
      "right",
    );
    txt(
      rows ? "Reporte ejecutivo de reuniones" : "Avance diario y distribución",
      38,
      76,
      24,
      true,
    );
    txt(date(desde) + " al " + date(hasta), 38, 114, 11, true, muted);
    txt(scope, 574, 114, 11, true, purple, 355, "right");
    if (!rows) {
      graficasPDF({
        page,
        box,
        txt,
        datos,
        pagina: paginas[idx - groups.length],
      });
    } else {
      if (!idx) {
        const kpis = [
          [n, "Reuniones"],
          [p, "Asistentes previstos"],
          [r, "Realizadas"],
          [distritos.filter((d) => d.n).length, "Distritos con actividad"],
        ];
        kpis.forEach(([val, label], i) => {
          let x = 38 + 136 * i;
          box(x, 149, 128, 70, i === 0 ? purple : gray);
          txt(
            format(val),
            x + 10,
            157,
            String(val).length > 7 ? 15 : 22,
            true,
            i === 0 ? "#ffffff" : ink,
            110,
          );
          txt(label, x + 10, 192, 9.3, false, i === 0 ? "#ffffff" : muted, 112);
        });
        txt("Estado de las reuniones", 38, 241, 14, true);
        box(38, 270, 536, 10, line);
        let x = 38;
        counts.forEach((count, i) => {
          const w = n ? (count / n) * 536 : 0;
          if (w) box(x, 270, w, 10, cols[i]);
          x += w;
          const ix = 38 + i * 135;
          box(ix, 297, 7, 7, cols[i]);
          txt(
            ["Realizadas", "Confirmadas", "Pendientes", "No asistió"][i],
            ix + 13,
            293,
            9.6,
            false,
            muted,
          );
          txt(format(count), ix + 116, 292, 10, true, ink, 45, "right");
        });
      }
      const top = idx ? 151 : 333;
      txt(
        idx
          ? "Resultados por distrito · continuación"
          : "Resultados por distrito",
        38,
        top,
        15,
        true,
      );
      box(38, top + 28, 536, 26, "#eeeafb");
      txt("DISTRITO", 48, top + 36, 8.3, true, purple);
      txt("% DEL TOTAL", 297, top + 36, 8.3, true, purple, 60, "right");
      for (const [j, key] of ["REUNIONES", "PREVISTOS", "REALIZADAS"].entries())
        txt(key, [378, 475, 564][j], top + 36, 8.3, true, purple, 88, "right");
      let y = top + 54;
      rows.forEach((d, j) => {
        if (j % 2 === 1) box(38, y, 536, 31, gray);
        box(48, y + 10, 8, 10, d.color);
        txt(d.nombre, 64, y + 9, 10, true, ink, 174);
        txt(porcentaje(d.n, n), 297, y + 9, 9, false, muted, 45, "right");
        [d.n, d.p, d.r].forEach((v, j) =>
          txt(
            format(v),
            [378, 475, 564][j],
            y + 9,
            10,
            false,
            ink,
            84,
            "right",
          ),
        );
        y += 31;
      });
      if (idx === groups.length - 1) {
        box(38, y, 536, 30, "#eeebfc");
        txt("Total del periodo", 48, y + 8, 10, true, purple);
        [n, p, r].forEach((v, j) =>
          txt(
            format(v),
            [378, 475, 564][j],
            y + 8,
            10,
            true,
            purple,
            84,
            "right",
          ),
        );
      }
      txt(
        n
          ? "Los asistentes previstos se suman por reunión. Se excluyen las reuniones canceladas."
          : "No hay reuniones vigentes para el periodo y los distritos seleccionados.",
        38,
        715,
        9.6,
        false,
        muted,
      );
    }
    box(38, 741, 536, 1, line);
    txt(
      "Generado el " + date(today) + " a las " + time + " · Mérida, Yucatán",
      38,
      753,
      9,
      false,
      muted,
    );
    txt(
      "Página " + (idx + 1) + " de " + totalPaginas,
      574,
      753,
      9,
      true,
      muted,
      120,
      "right",
    );
  }
  return doc.save();
}
export function descargar(file, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = file;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
export function exportarDia(rows, team, sel) {
  const values = [
    [
      "Inicio",
      "Fin",
      "Distrito",
      "Título",
      "Nombre",
      "Teléfono",
      "Dirección",
      "Asistentes",
      "Estado",
      "Notas",
    ],
    ...rows
      .filter((m) => m.estado !== "cancelada")
      .map((m) => [
        m.inicio,
        m.fin,
        team(m.equipo)?.nombre,
        m.titulo,
        m.nombre,
        m.telefono,
        m.direccion,
        m.personas,
        states[m.estado],
        m.notas,
      ]),
  ];
  const csv = values
    .map((r) =>
      r
        .map(
          (c) =>
            '"' +
            String(c ?? "")
              .replace(/^([\t\r\s]*[=+@-])/, "'$1")
              .replaceAll('"', '""') +
            '"',
        )
        .join(","),
    )
    .join("\r\n");
  descargar(
    "reuniones-" + sel + ".csv",
    "\ufeff" + csv,
    "text/csv;charset=utf-8",
  );
}
