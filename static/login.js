/* Pantalla de entrada: botón Mostrar / Ocultar contraseña. */
const boton = document.getElementById("ver");
const campo = document.getElementById("id_password");

boton.addEventListener("click", () => {
  const oculta = campo.type === "password";
  campo.type = oculta ? "text" : "password";
  boton.textContent = oculta ? "Ocultar" : "Mostrar";
});
