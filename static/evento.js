/* Formulario de reunión: los botones "Usar" de las sugerencias
   rellenan el horario y/o el equipo. */
document.querySelectorAll(".sug").forEach((boton) =>
  boton.addEventListener("click", () => {
    if (boton.dataset.horario) document.getElementById("id_horario").value = boton.dataset.horario;
    if (boton.dataset.equipo) document.getElementById("id_equipo").value = boton.dataset.equipo;
    document.querySelector(".ficha .boton").focus();
    document.querySelectorAll(".sug").forEach((x) => x.classList.toggle("elegida", x === boton));
  }),
);
