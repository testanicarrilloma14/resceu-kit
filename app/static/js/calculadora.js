/*
 * rescEU-Kit · Calculadora 72h en el navegador (guía del Día 4).
 *
 * Calcula al instante, sin recargar la página, mientras el usuario cambia
 * los números. Usa EXACTAMENTE las mismas reglas que el servidor
 * (app/services/calculadora.py), que sigue siendo la fuente oficial: si el
 * navegador no tiene JavaScript, el formulario funciona igual.
 */
(function () {
  "use strict";

  var LITROS_PERSONA_DIA = 3;
  var LITROS_MASCOTA_DIA = 1;
  var KCAL_PERSONA_DIA = 2000;
  var KCAL_POR_RACION = 500;
  var PERSONAS_POR_BOTIQUIN = 4;

  /**
   * Calcula los suministros necesarios.
   * @param {Object} hogar - {adultos, ninos, ancianos, bebes, mascotas, dias}
   * @returns {Object} personas, dias, aguaLitros, caloriasKcal, raciones, botiquines
   */
  function calcularSuministros72h(hogar) {
    var personas = hogar.adultos + hogar.ninos + hogar.ancianos + hogar.bebes;
    var aguaLitros = (personas * LITROS_PERSONA_DIA + hogar.mascotas * LITROS_MASCOTA_DIA) * hogar.dias;
    var caloriasKcal = personas * KCAL_PERSONA_DIA * hogar.dias;
    return {
      personas: personas,
      dias: hogar.dias,
      aguaLitros: aguaLitros,
      caloriasKcal: caloriasKcal,
      raciones: Math.ceil(caloriasKcal / KCAL_POR_RACION),
      botiquines: Math.ceil(personas / PERSONAS_POR_BOTIQUIN)
    };
  }

  function leerNumero(nombre) {
    var campo = document.querySelector('[name="' + nombre + '"]');
    var valor = campo ? parseInt(campo.value, 10) : 0;
    return isNaN(valor) || valor < 0 ? 0 : valor;
  }

  function actualizarVistaPrevia() {
    var resultado = calcularSuministros72h({
      adultos: leerNumero("adultos"),
      ninos: leerNumero("ninos"),
      ancianos: leerNumero("ancianos"),
      bebes: leerNumero("bebes"),
      mascotas: leerNumero("mascotas"),
      dias: leerNumero("dias") || 3
    });
    var agua = document.querySelector("[data-previa-agua]");
    var kcal = document.querySelector("[data-previa-kcal]");
    if (!agua || !kcal) {
      return;
    }
    if (leerNumero("adultos") + leerNumero("ancianos") === 0) {
      agua.textContent = "—";
      kcal.textContent = "indica al menos un adulto o una persona mayor";
      return;
    }
    agua.textContent = resultado.aguaLitros + " litros";
    kcal.textContent = resultado.caloriasKcal.toLocaleString("es-ES") + " kcal (" +
      resultado.raciones + " raciones)";
  }

  document.addEventListener("DOMContentLoaded", function () {
    var formulario = document.querySelector(".formulario-calculadora");
    if (!formulario) {
      return;
    }
    formulario.addEventListener("input", actualizarVistaPrevia);
    formulario.addEventListener("click", function () {
      // Los botones -/+ cambian el valor sin evento "input": esperamos un instante.
      window.setTimeout(actualizarVistaPrevia, 0);
    });
    actualizarVistaPrevia();
  });

  // Se expone para poder probarla en la consola del navegador.
  window.calcularSuministros72h = calcularSuministros72h;
})();
