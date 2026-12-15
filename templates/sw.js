// Sin conexión muestra un aviso. No guarda datos privados en el celular.
self.addEventListener("fetch", (e) => {
  if (e.request.mode !== "navigate") return;
  e.respondWith(
    fetch(e.request).catch(
      () =>
        new Response("<meta charset='utf-8'><h1>Sin conexión</h1><p>Revisa tu internet.</p>", {
          headers: { "Content-Type": "text/html; charset=utf-8" },
        }),
    ),
  );
});
