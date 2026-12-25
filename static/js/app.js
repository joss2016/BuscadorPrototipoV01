/*
===============================================================================
PROYECTO: Prototipo de búsqueda de trabajos de grado
ARCHIVO: static/js/app.js
VERSIÓN: 1.1
FECHA: 08/12/2026

DESCRIPCIÓN:
    JavaScript mínimo del prototipo.

    Responsabilidades actuales:

        1. Actualizar el valor visible de cada control de relevancia
           (escala de 1 a 10) mientras el usuario lo arrastra.
        2. Marcar el botón de guardado de relevancia como pendiente
           cuando todavía no existe el endpoint del servidor.
        3. Vaciar todos los campos del formulario de carga con el
           botón Limpiar.
        4. Mostrar el estado de procesamiento al cargar un PDF.

    NOTA:
        No se utiliza ningún framework ni librería externa. Todo el
        comportamiento crítico funciona sin JavaScript: los formularios
        son envíos HTML tradicionales. Este archivo solo mejora la
        experiencia de usuario.
===============================================================================
*/

(function () {
    "use strict";

    /* ========================================================================
       1. ACTUALIZAR EL VALOR VISIBLE DEL CONTROL DE RELEVANCIA

       Cada control <input type="range" class="control-relevancia"> tiene
       al lado un elemento <output class="valor-relevancia">. Al mover el
       control, se actualiza el valor mostrado.
       ====================================================================== */

    function conectarControlesDeRelevancia() {

        var controles = document.querySelectorAll(".control-relevancia");

        controles.forEach(function (control) {

            // Se busca la salida (<output>) dentro del mismo contenedor
            // para no confundirla con la de otra tarjeta.
            var contenedor = control.closest(
                ".evaluacion-resultado, .accion-relevancia"
            );

            var salida = contenedor
                ? contenedor.querySelector(".valor-relevancia")
                : null;

            if (!salida) {
                return;
            }

            // Valor inicial.
            salida.textContent = control.value;

            // Valor mientras el usuario arrastra el control.
            control.addEventListener("input", function () {
                salida.textContent = control.value;
            });
        });
    }

    /* ========================================================================
       2. BOTÓN DE GUARDADO DE RELEVANCIA

       Envía el juicio de relevancia (1 a 10) al servidor mediante fetch
       y actualiza la interfaz sin recargar la página.

       ENDPOINT: POST /evaluacion/relevancia

       DATOS ENVIADOS:
           id_consulta, id_documento, relevancia, metodo_observado

       RESPUESTA (JSON):
           { guardado, relevancia, relevante, umbral, evaluados,
             total, metricas, mensaje }| { guardado: false, error }

       COMPORTAMIENTO:
           1. Desactiva el botón mientras se envía.
           2. Muestra "Guardado" o el error.
           3. Actualiza el indicador de estado del juicio.
           4. Actualiza el contador de documentos evaluados.
       ====================================================================== */

    function conectarBotonesDeGuardado() {

        var botones = document.querySelectorAll(".boton-guardar-relevancia");

        botones.forEach(function (boton) {

            boton.addEventListener("click", function () {

                var idDocumento = boton.getAttribute("data-id-documento");
                var idConsulta = boton.getAttribute("data-id-consulta");
                var metodo = boton.getAttribute("data-metodo");
                var idControl = boton.getAttribute("data-control");

                if (!idConsulta) {
                    boton.textContent = "Sin consulta";
                    return;
                }

                var control = document.getElementById(idControl);

                if (!control) {
                    return;
                }

                // ------------------------------------------------------
                // Estado previo del botón, para restaurarlo en error.
                // ------------------------------------------------------

                var textoOriginal = boton.textContent;

                boton.disabled = true;
                boton.textContent = "Guardando...";

                fetch("/evaluacion/relevancia", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        id_consulta: idConsulta,
                        id_documento: idDocumento,
                        relevancia: control.value,
                        metodo_observado: metodo
                    })
                })
                    .then(function (respuesta) {

                        if (!respuesta.ok) {
                            throw new Error("Error HTTP " + respuesta.status);
                        }

                        return respuesta.json();
                    })
                    .then(function (datos) {

                        if (!datos.guardado) {
                            throw new Error(
                                (datos.error && datos.error.join(" ")) ||
                                "No se pudo guardar"
                            );
                        }

                        boton.textContent = "Guardado";

                        // -------------------------------
                        // Actualizar indicador del juicio.
                        // -------------------------------

                        var indicador = document.querySelector(
                            '[data-estado-id="' + idControl + '"]'
                        );

                        if (indicador) {

                            indicador.textContent =
                                "Evaluado: " + datos.relevancia + "/10 " +
                                (datos.relevante
                                    ? "— relevante"
                                    : "— no relevante");

                            indicador.classList.toggle(
                                "juicio-relevante",
                                datos.relevante
                            );
                        }

                        // -------------------------------
                        // Actualizar contador.
                        // -------------------------------

                        var contador = document.querySelector(
                            ".contador-evaluados"
                        );

                        if (contador) {
                            contador.textContent = datos.evaluados;
                        }

                        setTimeout(function () {
                            boton.textContent = "Guardar";
                            boton.disabled = false;
                        }, 1200);
                    })
                    .catch(function (error) {

                        boton.textContent = "Error";
                        boton.disabled = false;

                        window.alert(
                            "No se pudo guardar la relevancia: " +
                            error.message
                        );

                        setTimeout(function () {
                            boton.textContent = textoOriginal;
                        }, 1500);
                    });
            });
        });
    }

    /* ========================================================================
       3. BOTÓN LIMPIAR DEL FORMULARIO DE CARGA

       Vacía todos los campos del formulario sin enviarlo al servidor.

       Cómo funciona:
           1. Se recorre el formulario y se restablece cada campo.
           2. Los campos de solo lectura (ruta, nombre de archivo y
              texto combinado) también quedan vacíos.
           3. Se restablecen los selectores a su primera opción.
           4. Se quita la marca de revisión manual.
       ====================================================================== */

    function conectarBotonLimpiar() {

        var boton = document.getElementById("boton-limpiar");

        if (!boton) {
            return;
        }

        boton.addEventListener("click", function () {

            if (!window.confirm(
                "¿Vaciar todos los campos del formulario? " +
                "Los datos no guardados se perderán."
            )) {
                return;
            }

            var formulario = document.getElementById("formulario-documento");

            if (!formulario) {
                return;
            }

            formulario.reset();

            // Los controles con valor escrito en el atributo value
            // no se limpian con reset(): se vacían explícitamente.
            formulario.querySelectorAll("input, textarea").forEach(function (control) {

                if (control.type === "checkbox" || control.type === "radio") {
                    control.checked = false;
                    return;
                }

                if (control.type === "file") {
                    return;
                }

                control.value = "";
            });

            formulario.querySelectorAll("select").forEach(function (control) {
                control.selectedIndex = 0;
            });
        });
    }

    /* ========================================================================
       4. ESTADO DE CARGA DEL PDF

       Al enviar el formulario de carga del PDF, se muestra un aviso
       textual y se desactiva el botón para evitar envíos duplicados
       mientras el servidor procesa el documento.
       ====================================================================== */

    function conectarEstadoDeCarga() {

        var formulario = document.querySelector(".formulario-carga");

        if (!formulario) {
            return;
        }

        formulario.addEventListener("submit", function () {

            var estado = formulario.querySelector(".estado-carga");

            var boton = formulario.querySelector("button[type=submit]");

            if (estado) {
                estado.textContent =
                    "Procesando el PDF. La extracción puede tardar unos segundos...";
            }

            if (boton) {
                boton.disabled = true;
                boton.textContent = "Procesando...";
            }
        });
    }

    /* ========================================================================
       5. INICIALIZACIÓN
       ====================================================================== */

    document.addEventListener("DOMContentLoaded", function () {
        conectarControlesDeRelevancia();
        conectarBotonesDeGuardado();
        conectarBotonLimpiar();
        conectarEstadoDeCarga();
    });

})();
