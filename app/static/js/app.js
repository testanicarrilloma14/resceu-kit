/*
 * rescEU-Kit · Mejora progresiva.
 * La web funciona entera SIN este archivo. Si el navegador lo carga, añade
 * comodidades: botones -/+ en la calculadora, foco en errores e imprimir.
 */
(function () {
  "use strict";
  document.documentElement.classList.add("js");

  // 1. Contadores -/+ con objetivos táctiles grandes.
  function crearBoton(texto, etiqueta, paso, input) {
    var boton = document.createElement("button");
    boton.type = "button";
    boton.className = "contador__boton";
    boton.textContent = texto;
    boton.setAttribute("aria-label", etiqueta);
    boton.addEventListener("click", function () {
      var minimo = Number(input.min || 0);
      var maximo = Number(input.max || 99);
      var valor = Number(input.value || 0) + paso;
      input.value = Math.min(maximo, Math.max(minimo, valor));
    });
    return boton;
  }

  document.querySelectorAll("input[data-contador]").forEach(function (input) {
    var nombre = document.querySelector('label[for="' + input.id + '"]').textContent.trim();
    var control = document.createElement("div");
    control.className = "contador__control";
    input.parentNode.insertBefore(control, input);
    control.appendChild(crearBoton("−", "Quitar uno: " + nombre, -1, input));
    control.appendChild(input);
    control.appendChild(crearBoton("+", "Añadir uno: " + nombre, 1, input));
  });

  // 2. Llevar el foco al resumen de errores o al resultado (lectores de pantalla).
  var destino = document.querySelector("[data-enfocar]");
  if (destino) {
    destino.focus();
  }

  // 3. Modo alto contraste ("modo emergencia") al instante, sin recargar.
  //    El formulario se sigue enviando en segundo plano para que el
  //    servidor guarde la preferencia en una cookie.
  var conmutador = document.querySelector(".conmutador");
  if (conmutador && window.fetch) {
    conmutador.addEventListener("submit", function (evento) {
      evento.preventDefault();
      var raiz = document.documentElement;
      var activo = raiz.getAttribute("data-tema") === "alto-contraste";
      if (activo) {
        raiz.removeAttribute("data-tema");
      } else {
        raiz.setAttribute("data-tema", "alto-contraste");
      }
      conmutador.querySelector("button").setAttribute("aria-pressed", String(!activo));
      fetch(conmutador.action, {
        method: "POST",
        body: new FormData(conmutador),
        credentials: "same-origin"
      }).catch(function (error) {
        console.warn("No se pudo guardar la preferencia de contraste:", error);
      });
    });
  }

  // 4. Botón de imprimir la lista de la calculadora.
  document.querySelectorAll("[data-imprimir]").forEach(function (boton) {
    boton.addEventListener("click", function () { window.print(); });
  });
})();
