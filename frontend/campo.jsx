import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { Mapa } from "./Mapa.jsx";
import { Fotos } from "./Fotos.jsx";

const mapa = document.getElementById("mapa-sesiones");
if (mapa) {
  const datos = JSON.parse(document.getElementById("datos-mapa").textContent);
  createRoot(mapa).render(
    <Mapa
      {...datos}
      base={mapa.dataset.base}
      abrir={(id) => location.assign(mapa.dataset.citas + id + "/")}
    />,
  );
}
const galeria = document.getElementById("fotos-campo");
function GaleriaLocal({ api, tipo }) {
  const [contenido, guardar] = useState(null),
    [fallo, avisar] = useState("");
  const form = document.getElementById("ocr-foto");
  async function solicitar(cuerpo) {
    const respuesta = await fetch(api, {
      cache: "no-store",
      credentials: "same-origin",
      ...(cuerpo
        ? {
            method: "POST",
            headers: {
              "X-CSRFToken": document.querySelector(
                "input[name=csrfmiddlewaretoken]",
              ).value,
            },
            body: cuerpo,
          }
        : {}),
    });
    if (!respuesta.headers.get("content-type")?.includes("json"))
      throw Error(
        respuesta.status === 413
          ? "La carga supera el límite del servidor. Intenta con menos fotos."
          : "Comprueba tus permisos y vuelve a abrir la cita.",
      );
    const json = await respuesta.json();
    if (!respuesta.ok) throw Error(json.error || "Error al guardar las fotos.");
    guardar(json);
    return true;
  }
  useEffect(() => {
    solicitar().catch((e) => avisar(e.message));
  }, [api]);
  function subir(fotos) {
    const cuerpo = new FormData();
    cuerpo.append("accion", "agregar");
    for (const f of fotos) cuerpo.append("archivos", f, "foto.jpg");
    return solicitar(cuerpo);
  }
  function eliminar(id) {
    const cuerpo = new FormData();
    cuerpo.append("accion", "quitar");
    cuerpo.append("foto", id);
    return solicitar(cuerpo);
  }
  function ocr(id) {
    const entrada = document.querySelector("textarea[name=texto]");
    if (
      entrada?.value.trim() &&
      !window.confirm("Se reemplazará la transcripción actual. ¿Continuar?")
    )
      return;
    form.elements.namedItem("foto").value = id;
    form.requestSubmit();
  }
  if (fallo)
    return (
      <div role="alert" className="aviso7">
        {fallo}
      </div>
    );
  if (!contenido) return <p>Cargando galería…</p>;
  return (
    <Fotos
      {...contenido}
      {...{ tipo, subir, eliminar }}
      ocr={form ? ocr : null}
    />
  );
}
if (galeria) createRoot(galeria).render(<GaleriaLocal {...galeria.dataset} />);
