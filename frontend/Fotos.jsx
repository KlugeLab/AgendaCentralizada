import React, { useState, useRef, useEffect } from "react";
import {
  Camera,
  Images,
  X,
  Trash2,
  ScanText,
  RefreshCw,
  Download,
  Check,
  Maximize2,
  ImagePlus,
} from "lucide-react";

function error(texto) {
  throw new Error(texto);
}
function leer(f) {
  return new Promise((ok, fallo) => {
    const i = new Image(),
      url = URL.createObjectURL(f);
    i.onload = () => {
      URL.revokeObjectURL(url);
      ok(i);
    };
    i.onerror = () => {
      URL.revokeObjectURL(url);
      fallo(
        new Error("No se pudo abrir esa imagen. Elige un JPG, PNG o WebP."),
      );
    };
    i.src = url;
  });
}
async function convertir(fuente) {
  const w = fuente.videoWidth || fuente.naturalWidth,
    h = fuente.videoHeight || fuente.naturalHeight;
  if (!w || !h || w * h > 64000000)
    error("Usa una foto de hasta 64 megapíxeles.");
  const c = document.createElement("canvas"),
    factor = Math.min(1, 2304 / Math.max(w, h));
  c.width = Math.max(1, Math.round(w * factor));
  c.height = Math.max(1, Math.round(h * factor));
  const g = c.getContext("2d", { alpha: false });
  g.fillStyle = "#fff";
  g.fillRect(0, 0, c.width, c.height);
  g.drawImage(fuente, 0, 0, c.width, c.height);
  for (const q of [0.89, 0.78, 0.66, 0.54]) {
    const blob = await new Promise((done) => c.toBlob(done, "image/jpeg", q));
    if (blob?.size && blob.size <= 2000000) return blob;
  }
  error("No se pudo preparar la foto. Prueba con una imagen más pequeña.");
}
function Mini({ foto, abrir, quitar, deshabilitar }) {
  const [src, asignar] = useState("");
  useEffect(() => {
    const url = URL.createObjectURL(foto);
    asignar(url);
    return () => URL.revokeObjectURL(url);
  }, [foto]);
  return (
    <div className="f7mini">
      {src && (
        <button
          type="button"
          aria-label="Ampliar foto pendiente"
          onClick={() => abrir({ url: src })}
        >
          <img alt="Vista previa" src={src} />
        </button>
      )}
      <button
        type="button"
        className="f7borrar"
        aria-label="Quitar foto antes de guardar"
        disabled={deshabilitar}
        onClick={quitar}
      >
        <X />
      </button>
    </div>
  );
}
function Visor({ foto, cerrar, borrar, ocupado, mensaje, ocr }) {
  const ref = useRef(null);
  const [confirmar, set] = useState(false);
  useEffect(() => {
    const nodo = ref.current;
    nodo.showModal();
    return () => nodo.close();
  }, []);
  return (
    <dialog
      className="visor7"
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        if (!ocupado) cerrar();
      }}
    >
      <div className="f7enc">
        <strong>{foto.fecha || "Vista previa"}</strong>
        <button
          type="button"
          aria-label="Cerrar fotografía"
          onClick={cerrar}
          disabled={ocupado}
          className="btn7"
        >
          <X />
        </button>
      </div>
      <img alt="Fotografía ampliada" src={foto.url} />
      {foto.id && (
        <div className="f7acciones">
          {confirmar ? (
            <>
              <strong>¿Eliminar esta foto guardada?</strong>
              <button
                className="btn7"
                type="button"
                disabled={ocupado}
                onClick={() => set(false)}
              >
                Cancelar
              </button>
              <button
                className="btn7 rojo7"
                type="button"
                disabled={ocupado}
                onClick={() => borrar(foto.id)}
              >
                Sí, eliminar
              </button>
            </>
          ) : (
            <>
              <a
                href={foto.url}
                download={"foto-" + foto.id + ".jpg"}
                className="btn7"
              >
                <Download />
                Descargar
              </a>
              {ocr && (
                <button
                  className="btn7"
                  type="button"
                  onClick={() => ocr(foto.id)}
                  disabled={ocupado}
                >
                  <ScanText />
                  Extraer texto
                </button>
              )}
              {foto.borrable && (
                <button
                  type="button"
                  className="btn7 rojo7"
                  disabled={ocupado}
                  onClick={() => set(true)}
                >
                  <Trash2 />
                  Eliminar
                </button>
              )}
            </>
          )}
        </div>
      )}
      {mensaje && (
        <div role="status" className="f7aviso">
          {mensaje}
        </div>
      )}
    </dialog>
  );
}
const parar = (s) => s?.getTracks().forEach((t) => t.stop());
export function Fotos({
  tipo,
  lista = [],
  subir,
  eliminar,
  ocr,
  activa = true,
  busy = false,
  demo = false,
}) {
  const [fotos, cambiar] = useState([]),
    [ver, abrir] = useState(null),
    [abierta, mostrar] = useState(false),
    [listo, preparada] = useState(false),
    [procesando, espera] = useState(false),
    [mensaje, avisar] = useState(""),
    [respaldo, alternativa] = useState(false);
  const video = useRef(null),
    flujo = useRef(null),
    archivo = useRef(null),
    camara = useRef(null),
    solicitud = useRef(0),
    frente = useRef(false);
  const bloqueado = procesando || busy,
    maximo = Math.min(4, 10 - lista.length),
    lleno = fotos.length >= maximo;
  function apagar() {
    solicitud.current++;
    parar(flujo.current);
    flujo.current = null;
    if (video.current) video.current.srcObject = null;
    preparada(false);
    mostrar(false);
  }
  useEffect(() => {
    const oculto = () => {
      if (document.hidden) apagar();
    };
    document.addEventListener("visibilitychange", oculto);
    window.addEventListener("pagehide", apagar);
    return () => {
      solicitud.current++;
      parar(flujo.current);
      document.removeEventListener("visibilitychange", oculto);
      window.removeEventListener("pagehide", apagar);
    };
  }, []);
  async function iniciar(cambiarCamara = false) {
    apagar();
    avisar("");
    alternativa(false);
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
      avisar(
        "La vista en vivo necesita HTTPS o localhost y permiso de cámara. Puedes elegir una imagen de tu dispositivo.",
      );
      alternativa(true);
      return;
    }
    const n = solicitud.current;
    mostrar(true);
    if (cambiarCamara) frente.current = !frente.current;
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: { ideal: frente.current ? "user" : "environment" },
          width: { ideal: 2560 },
          height: { ideal: 1920 },
        },
      });
      if (n !== solicitud.current || !video.current) {
        parar(media);
        return;
      }
      flujo.current = media;
      video.current.srcObject = media;
      media.getVideoTracks()[0].onended = () => {
        if (n === solicitud.current) {
          apagar();
          avisar("La cámara dejó de estar disponible.");
        }
      };
      await video.current.play();
    } catch (e) {
      if (n !== solicitud.current) return;
      apagar();
      alternativa(true);
      avisar(
        e.name === "NotAllowedError"
          ? "Se denegó el permiso de cámara. Revisa los permisos del navegador o sube una foto."
          : "No se pudo abrir la cámara. Revisa si está conectada o en uso. También puedes subir una foto.",
      );
    }
  }
  async function preparar(archivos) {
    if (!archivos.length || bloqueado) return;
    if (archivos.length + fotos.length > maximo) {
      avisar(
        "Puedes elegir hasta " +
          (maximo - fotos.length) +
          " fotos más en esta carga.",
      );
      return;
    }
    espera(true);
    avisar("Preparando fotos…");
    try {
      const nuevas = [];
      for (const f of archivos) {
        if (
          f !== video.current &&
          (!/^image\/(jpeg|png|webp)$/i.test(f.type) ||
            f.size > 16000000 ||
            !f.size)
        )
          error("Elige JPG, PNG o WebP de hasta 16 MB por archivo.");
        const fuente = f === video.current ? f : await leer(f);
        nuevas.push(await convertir(fuente));
      }
      cambiar((prev) => [...prev, ...nuevas]);
      avisar("");
      alternativa(false);
    } catch (e) {
      avisar(e.message || "No se pudo preparar la imagen.");
    } finally {
      espera(false);
      apagar();
    }
  }
  function seleccionar(e) {
    const files = [...e.target.files];
    e.target.value = "";
    preparar(files);
  }
  async function enviar(id) {
    if (bloqueado) return;
    espera(true);
    avisar(id ? "Eliminando…" : "Guardando fotos…");
    try {
      const ok = await (id ? eliminar(id) : subir(fotos));
      if (!ok)
        error(
          "No se pudo guardar el cambio. Revisa el aviso de la página e inténtalo de nuevo.",
        );
      if (id) abrir(null);
      else cambiar([]);
      avisar(
        id
          ? "Se eliminó la fotografía."
          : "Fotos guardadas en " +
              (tipo === "cita" ? "la cita." : "el pase de asistencia."),
      );
    } catch (e) {
      avisar(
        e.message || "No se pudo completar la operación. Revisa tu conexión.",
      );
    } finally {
      espera(false);
    }
  }
  return (
    <section className="foto7">
      <div className="f7enc">
        <h2>
          <Images />
          {tipo === "cita" ? "Fotos de la cita" : "Fotos de asistencia"}
        </h2>
        <span>{lista.length} / 10</span>
      </div>
      {activa && (
        <>
          <p>
            {demo ? "Usa fotos de prueba sin datos personales. " : ""}
            {tipo === "asistencia"
              ? "Adjunta la lista o una foto del pase. Guardar una imagen no registra asistentes."
              : "Adjunta fotos de la reunión con autorización de las personas que aparecen."}
          </p>
          <input
            hidden
            ref={archivo}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            onChange={seleccionar}
            aria-label="Seleccionar fotos de archivos"
          />
          <input
            hidden
            ref={camara}
            type="file"
            accept="image/*"
            capture="environment"
            onChange={seleccionar}
            aria-label="Cámara del dispositivo"
          />
          {!abierta && !lleno && (
            <div className="f7acciones">
              <button
                type="button"
                className="btn7 fuerte7"
                disabled={bloqueado}
                onClick={() => iniciar()}
              >
                <Camera />
                Abrir cámara
              </button>
              <button
                type="button"
                className="btn7"
                disabled={bloqueado}
                onClick={() => archivo.current.click()}
              >
                <ImagePlus />
                Subir fotos
              </button>
              {respaldo && (
                <button
                  type="button"
                  className="btn7"
                  disabled={bloqueado}
                  onClick={() => camara.current.click()}
                >
                  Usar cámara del dispositivo
                </button>
              )}
            </div>
          )}
          <div hidden={!abierta} className="f7cam">
            <video
              autoPlay
              playsInline
              muted
              ref={video}
              onLoadedData={() => preparada(true)}
              aria-label="Cámara en vivo"
            />
            {!listo && <p>Esperando la cámara y el permiso del dispositivo…</p>}
            <div className="f7acciones">
              <button
                type="button"
                className="btn7 fuerte7"
                disabled={bloqueado || !listo}
                onClick={() => preparar([video.current])}
              >
                <Camera />
                Tomar foto
              </button>
              <button
                type="button"
                className="btn7"
                disabled={bloqueado || !listo}
                onClick={() => iniciar(true)}
              >
                <RefreshCw />
                Cambiar cámara
              </button>
              <button
                type="button"
                className="btn7"
                disabled={bloqueado}
                onClick={apagar}
              >
                Cerrar cámara
              </button>
            </div>
          </div>
          <p className="f7ayuda">
            {lista.length >= 10
              ? "Se alcanzó el límite de 10 fotos."
              : "JPG, PNG o WebP · Hasta 16 MB por imagen y 4 por carga."}
          </p>
          {fotos.length > 0 && (
            <div className="f7cola">
              <strong>Por guardar · {fotos.length}</strong>
              <div className="f7grid">
                {fotos.map((f, i) => (
                  <Mini
                    key={i}
                    foto={f}
                    abrir={abrir}
                    deshabilitar={bloqueado}
                    quitar={() => cambiar(fotos.filter((x) => x !== f))}
                  />
                ))}
              </div>
              <button
                type="button"
                className="btn7 fuerte7"
                disabled={bloqueado || abierta}
                onClick={() => enviar()}
              >
                <Check />
                {fotos.length === 1 ? "Guardar foto" : "Guardar fotos"}
              </button>
            </div>
          )}
        </>
      )}
      {mensaje && (
        <div role="status" className="f7aviso">
          {mensaje}
        </div>
      )}
      {lista.length > 0 && (
        <>
          <div className="f7grid">
            {lista.map((f, i) => (
              <div className="f7mini" key={f.id}>
                <button
                  type="button"
                  onClick={() => {
                    apagar();
                    avisar("");
                    abrir(f);
                  }}
                  aria-label={"Ver foto " + (i + 1) + " · " + f.fecha}
                >
                  <img
                    loading="lazy"
                    src={f.url}
                    alt={"Foto de " + tipo + " " + (i + 1)}
                  />
                  <span>
                    <Maximize2 />
                  </span>
                </button>
              </div>
            ))}
          </div>
          {ocr && (
            <p className="f7ayuda">
              Abre una foto y elige «Extraer texto» para leer una lista impresa.
            </p>
          )}
        </>
      )}
      {ver && (
        <Visor
          foto={ver}
          cerrar={() => abrir(null)}
          ocupado={bloqueado}
          borrar={enviar}
          mensaje={mensaje}
          ocr={ocr}
        />
      )}
    </section>
  );
}
