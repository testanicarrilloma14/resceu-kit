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

  // 3. Preferencias visuales al instante, sin recargar: alto contraste
  //    ("modo emergencia") y texto grande. El formulario se sigue enviando en
  //    segundo plano para que el servidor guarde la preferencia en una cookie.
  if (window.fetch) {
    document.querySelectorAll(".conmutador").forEach(function (formulario) {
      formulario.addEventListener("submit", function (evento) {
        evento.preventDefault();
        var raiz = document.documentElement;
        var atributo = formulario.getAttribute("data-atributo");
        var valor = formulario.getAttribute("data-valor");
        var activo = raiz.getAttribute(atributo) === valor;
        if (activo) {
          raiz.removeAttribute(atributo);
        } else {
          raiz.setAttribute(atributo, valor);
        }
        formulario.querySelector("button").setAttribute("aria-pressed", String(!activo));
        fetch(formulario.action, {
          method: "POST",
          body: new FormData(formulario),
          credentials: "same-origin"
        }).catch(function (error) {
          console.warn("No se pudo guardar la preferencia:", error);
        });
      });
    });
  }

  // 4. Validación inmediata al salir de cada campo (UD4, capítulo 9.2).
  //    Mismas reglas y mismos mensajes que el servidor (pedido_service.py),
  //    que sigue validando siempre: esto solo avisa antes.
  var REGLAS = {
    nombre: [/^.{2,80}$/, "Escribe tu nombre y apellidos (entre 2 y 80 caracteres)."],
    email: [/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/, "Escribe un correo válido, por ejemplo: nombre@correo.es"],
    telefono: [/^\+?[0-9 ]{9,17}$/, "Escribe un teléfono de 9 a 15 cifras, por ejemplo: 600 123 456"],
    direccion: [/^[\s\S]{10,200}$/, "Escribe la dirección completa: calle, número, código postal y ciudad."]
  };

  function marcarCampo(input, mensaje) {
    var caja = input.closest(".campo");
    var idError = "error-" + input.name;
    var error = document.getElementById(idError);
    var descritoPor = (input.getAttribute("aria-describedby") || "")
      .split(" ").filter(function (id) { return id && id !== idError; });
    if (mensaje) {
      if (!error) {
        error = document.createElement("p");
        error.className = "error-campo";
        error.id = idError;
        input.parentNode.insertBefore(error, input);
      }
      error.innerHTML = '<span class="visualmente-oculto">Error:</span> ' + mensaje;
      input.setAttribute("aria-invalid", "true");
      descritoPor.push(idError);
      caja.classList.add("campo--error");
    } else {
      if (error) { error.remove(); }
      input.removeAttribute("aria-invalid");
      caja.classList.remove("campo--error");
    }
    input.setAttribute("aria-describedby", descritoPor.join(" "));
  }

  document.querySelectorAll("form[data-validar] [name]").forEach(function (input) {
    var regla = REGLAS[input.name];
    if (!regla) { return; }
    input.addEventListener("blur", function () {
      var valor = input.value.trim();
      if (valor === "") { return; }  // no regañar antes de que escriba nada
      marcarCampo(input, regla[0].test(valor) ? "" : regla[1]);
    });
  });

  // 5. Visibilidad del estado del sistema (Nielsen 1) y prevención del doble
  //    clic: el botón avisa de que se está procesando y no se puede repetir.
  //    El servidor también bloquea los envíos duplicados (token_envio).
  document.querySelectorAll("form[data-procesando]").forEach(function (formulario) {
    formulario.addEventListener("submit", function () {
      var boton = formulario.querySelector("button[type=submit]");
      if (!boton) { return; }
      boton.disabled = true;
      boton.textContent = formulario.getAttribute("data-procesando");
      formulario.setAttribute("aria-busy", "true");
    });
  });

  // 6. Batería baja (menos del 10 %): se propone el modo emergencia, que
  //    gasta menos en pantallas OLED. Solo en navegadores con Battery API.
  function proponerModoEmergencia() {
    var raiz = document.documentElement;
    var mensajes = document.querySelector(".mensajes");
    var conmutador = document.querySelector('.conmutador[data-atributo="data-tema"]');
    if (!mensajes || !conmutador || raiz.getAttribute("data-tema")) { return; }
    try {
      if (window.sessionStorage.getItem("aviso-bateria")) { return; }
      window.sessionStorage.setItem("aviso-bateria", "1");
    } catch (error) { /* sin almacenamiento: se avisa igualmente */ }
    var aviso = document.createElement("p");
    aviso.className = "mensaje mensaje--aviso";
    aviso.innerHTML = "<span>Tu batería está por debajo del 10 %. El modo emergencia " +
      "(alto contraste) se lee mejor y gasta menos.</span> ";
    var boton = document.createElement("button");
    boton.type = "button";
    boton.className = "boton boton--secundario boton--compacto";
    boton.textContent = "Activar modo emergencia";
    boton.addEventListener("click", function () {
      conmutador.requestSubmit();
      aviso.remove();
    });
    aviso.appendChild(boton);
    mensajes.appendChild(aviso);
  }

  if (navigator.getBattery) {
    navigator.getBattery().then(function (bateria) {
      function revisar() {
        if (bateria.level < 0.1 && !bateria.charging) { proponerModoEmergencia(); }
      }
      revisar();
      bateria.addEventListener("levelchange", revisar);
    }).catch(function () { /* el navegador no da acceso a la batería */ });
  }

  // 7. Botón de imprimir la lista de la calculadora.
  document.querySelectorAll("[data-imprimir]").forEach(function (boton) {
    boton.addEventListener("click", function () { window.print(); });
  });
})();
