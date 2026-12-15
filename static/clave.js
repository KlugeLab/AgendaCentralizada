// Ojito para ver lo que escribes en los campos de contraseña
document.addEventListener("DOMContentLoaded", function () {
  var ABIERTO =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.600-7 10-7 10 7 10 7-3.600 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  var CERRADO =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3l18 18M10.600 5.100A10 10 0 0112 5c6.400 0 10 7 10 7a17 17 0 01-3.200 4.100M6.600 6.600A17 17 0 002 12s3.600 7 10 7a10 10 0 005.400-1.600M9.900 9.900a3 3 0 004.200 4.200"/></svg>';
  document.querySelectorAll("input[type=password]").forEach(function (campo) {
    if (campo.closest(".lg-clave")) return; // el inicio de sesión ya tiene su botón
    var caja = document.createElement("div");
    caja.className = "clave-caja";
    campo.parentNode.insertBefore(caja, campo);
    caja.appendChild(campo);
    var b = document.createElement("button");
    b.type = "button";
    b.className = "ojo";
    b.setAttribute("aria-label", "Mostrar contraseña");
    b.title = "Mostrar contraseña";
    b.innerHTML = ABIERTO;
    b.addEventListener("click", function () {
      var ver = campo.type === "password";
      campo.type = ver ? "text" : "password";
      b.innerHTML = ver ? CERRADO : ABIERTO;
      b.title = b.ariaLabel = ver ? "Ocultar contraseña" : "Mostrar contraseña";
      b.setAttribute("aria-label", b.title);
    });
    caja.appendChild(b);
  });
});
