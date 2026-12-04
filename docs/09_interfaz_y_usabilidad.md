# 09 · Interfaz gráfica y usabilidad (UD4)

> **En pocas palabras:** la UD4 pide que la aplicación sea fácil de usar, que no deje equivocarse y que funcione para todo el mundo. Aquí explicamos qué leyes de diseño seguimos, cómo cumplimos las 10 heurísticas de Nielsen, cómo están organizados los componentes y qué añadimos tras leer la guía: protección contra el doble clic, validación al salir de cada campo, página de ayuda y una calculadora de escritorio con Tkinter.

## 1. Leyes de diseño aplicadas

| Ley | Qué dice | Dónde se aplica en rescEU-Kit |
|---|---|---|
| **Fitts** | Cuanto más grande y cercano es un botón, más fácil es pulsarlo. | Botones principales de 48 px de alto y a todo el ancho en móvil; botones `+`/`−` de 44 px (WCAG 2.5.5); botón "Calcular" grande en la versión Tkinter. |
| **Hick** | Cuantas más opciones, más se tarda en decidir. | Menú con solo 4 entradas; una única acción principal por pantalla; las necesidades especiales van plegadas en un `<details>` opcional. |
| **Miller** | La memoria de trabajo retiene unos 7 ± 2 elementos. | La calculadora tiene 6 campos; el formulario de envío, 4 datos más 2 casillas; el catálogo se filtra por categorías. |

## 2. Las 10 heurísticas de Nielsen

| # | Heurística | Cómo la cumplimos | Dónde |
|---|---|---|---|
| 1 | Visibilidad del estado del sistema | Contador del carrito en la cabecera; vista previa en vivo de la calculadora; botón **"Procesando tu pedido…"** al confirmar; mensajes flash de éxito y error. | `base.html`, `calculadora.js`, `app.js` §5 |
| 2 | Relación con el mundo real | Litros, kcal y raciones; iconos de agua, botiquín y rayo; lenguaje de Protección Civil ("72 horas", "112"). | `macros.html` (`icono`), `carrito.html`, `checkout.html` |
| 3 | Control y libertad del usuario | **"Cancelar y volver al catálogo (tu carrito se guarda)"**; "Modificar el carrito"; quitar líneas del carrito. | `checkout.html`, `carrito.html` |
| 4 | Consistencia y estándares | Mismos componentes (macros) en todas las páginas; mismo cálculo en la web y en el escritorio (un solo Modelo). | `macros.html`, `escritorio/` |
| 5 | Prevención de errores | Límites en los contadores; **al menos un adulto o mayor responsable**; aviso si eliges menos de 3 días; **token de envío único** que impide pedidos duplicados; tope de 2 unidades en Alerta Roja. | `calculadora.py`, `pedido_service.py`, `schema.sql` |
| 6 | Reconocer mejor que recordar | Etiquetas visibles siempre (sin placeholders como única pista); resumen del pedido junto al formulario. | `campo_texto`, `checkout.html` |
| 7 | Flexibilidad y eficiencia | Enter para calcular (escritorio); "Añadir todo el kit al carrito" de un clic; preferencias de texto y contraste recordadas. | `ventana.py`, `calculadora.html`, `publico.py` |
| 8 | Diseño estético y minimalista | Una acción principal por pantalla; información secundaria plegada; sin carruseles ni anuncios. | Todas las plantillas |
| 9 | Ayudar a reconocer y corregir errores | Mensajes en lenguaje claro con ejemplo ("por ejemplo: nombre@correo.es"); **validación al salir de cada campo** con los mismos textos que el servidor; `aria-invalid` para lectores de pantalla. | `app.js` §4, `pedido_service.py` |
| 10 | Ayuda y documentación | Nueva página **/ayuda** con las primeras 72 horas y preguntas frecuentes; manual de usuario; declaración de accesibilidad. | `ayuda.html`, `docs/08_manual_de_usuario.md` |

## 3. Accesibilidad: principios POUR (WCAG 2.1 AA)

| Principio | Qué significa | Ejemplos en el proyecto |
|---|---|---|
| **Perceptible** | Se puede ver u oír. | Contraste ≥ 4,5:1; modo alto contraste; texto grande (125 %); iconos siempre acompañados de texto. |
| **Operable** | Se puede usar con teclado. | Enlace "Saltar al contenido"; foco visible amarillo; orden de tabulación natural; zonas táctiles ≥ 44 px. |
| **Comprensible** | Se entiende. | `lang="es"`; frases cortas; errores con ejemplo de corrección; avisos antes de que haya problemas. |
| **Robusto** | Funciona con tecnologías de apoyo. | HTML semántico; `aria-live` en la vista previa; `aria-invalid` y `aria-describedby` en errores; mejora progresiva (todo funciona sin JavaScript). |

**Extra de emergencia:** si la batería del dispositivo baja del 10 % y no está cargando, la web propone activar el modo emergencia (alto contraste), que se lee mejor con poco brillo y gasta menos en pantallas OLED. Solo aparece en navegadores que dan acceso a la batería.

## 4. Atomic Design: de átomos a páginas

| Nivel | Componente en rescEU-Kit | Archivo |
|---|---|---|
| **Átomos** | Icono (`icono`), botón (`.boton`), etiqueta de estado | `macros.html`, `estilos.css` |
| **Moléculas** | `campo_contador` = **SelectorCantidad** (− número +); `campo_texto` = **CampoFormulario** (etiqueta + pista + error + input); `estado_stock` = **IndicadorStock** | `macros.html` |
| **Organismos** | Cabecera con navegación y conmutadores; tarjeta de kit; resumen del pedido; panel de resultados | `base.html`, `catalogo.html`, `checkout.html` |
| **Plantillas** | `base.html` (cabecera + contenido + pie) | `base.html` |
| **Páginas** | Calculadora, catálogo, carrito, checkout, ayuda, panel de administración | `app/templates/*.html` |

## 5. MVC: una lógica, dos interfaces

```
              ┌───────────────────────────────┐
              │ MODELO                        │
              │ app/services/calculadora.py   │
              │ app/models/*.py               │
              └───────────────┬───────────────┘
                 ┌────────────┴─────────────┐
   Controlador web (Flask)           Presentador escritorio
   app/routes/publico.py             escritorio/presentador.py
                 │                          │
   Vista web (Jinja + CSS)           Vista Tkinter
   app/templates/calculadora.html    escritorio/ventana.py
```

La calculadora de escritorio (`python app_gui_resceu.py`) **no copia** ni una fórmula: llama a las mismas funciones que la web. Si mañana cambia la recomendación de agua, cambia en las dos a la vez. El presentador no importa Tkinter, así que se prueba con pytest sin abrir ventanas (`tests/test_escritorio.py`).

### Actividad 10 de la guía: requisito → dónde se cumple

| Lo que pide el taller (10.1) | Cómo lo hace `escritorio/ventana.py` |
|---|---|
| Aplicación de escritorio nativa con Tkinter | `python app_gui_resceu.py` |
| Cálculo dinámico de raciones para 72 horas | Llama a `calcular_necesidades()` y `recomendar_kits()`, las mismas funciones que la web |
| Valida entradas en tiempo real | Cada cambio en un campo (`StringVar.trace_add`) recalcula y, si hay un error, lo muestra en rojo en el panel |
| Actualiza la interfaz reactivamente | El panel "Estimación de suministros" cambia solo, sin pulsar el botón |
| Conmutador de modo emergencia de alto contraste | Botón "Modo emergencia" ↔ "Modo normal": negro, amarillo y blanco |
| Gestor `grid()`, Spinbox y paneles con marco | `grid()` en todo el formulario, `ttk.Spinbox` con límites y `LabelFrame` "Composición del hogar" y "Estimación de suministros" |
| Al menos un adulto responsable | Validación del Modelo: adulto **o persona mayor** responsable |
| Mínimo 3 días | Se permiten de 1 a 14 días (igual que la web), pero con menos de 3 aparece el aviso de la recomendación europea |
| Mejora sobre el ejemplo | También cuenta personas mayores, bebés y mascotas, da consejos y recomienda kits concretos del catálogo |

Buenas prácticas de Tkinter aplicadas: `grid()` para alinear etiquetas y campos, Enter para calcular, orden de tabulación natural, errores en `messagebox`, modo emergencia negro y amarillo, barra de desplazamiento en los resultados y ningún cálculo lento que bloquee el bucle de eventos.

## 6. Internacionalización (i18n) y localización (l10n)

**Estado actual:** la interfaz está en español de España. Ya está localizado: precios con coma decimal y símbolo € detrás (`169,90 €`), miles con punto (`24.000 kcal`), fechas `dd/mm/aaaa` y teléfono de emergencias 112 (válido en toda la UE).

**Trabajo futuro** (rescEU es europeo): extraer los textos con Flask-Babel (`gettext`), crear catálogos `.po` por idioma, usar `lang` dinámico en `<html>` y revisar los textos que se alargan en alemán o francés para que no rompan los botones.

## 7. Wireframes de baja fidelidad

Se dibujaron antes de programar para decidir la estructura sin distraerse con colores.

| Calculadora | Catálogo |
|---|---|
| ![Calculadora](wireframes/01_calculadora.png) | ![Catálogo](wireframes/02_catalogo.png) |

| Checkout | Escritorio (Tkinter) |
|---|---|
| ![Checkout](wireframes/03_checkout.png) | ![Tkinter](wireframes/04_escritorio_tkinter.png) |

Resultado real de la versión de escritorio:

| Modo normal | Modo emergencia |
|---|---|
| ![Tkinter normal](wireframes/05_tkinter_real_normal.png) | ![Tkinter emergencia](wireframes/06_tkinter_real_emergencia.png) |

## 8. Qué añadimos tras revisar la guía de la UD4

| Recomendación de la guía | Antes | Ahora |
|---|---|---|
| Evitar el doble envío (9.1) | Solo había protección de stock. | Botón deshabilitado + "Procesando…" y **token único en la base de datos**: dos clics = un pedido y un cobro. |
| Validación inmediata (9.2) | Solo validaba el servidor al enviar. | Aviso al salir de cada campo, con los mismos mensajes; el servidor sigue validando siempre. |
| Salida clara (Nielsen 3) | Solo "Modificar el carrito". | Enlace "Cancelar y volver al catálogo (tu carrito se guarda)". |
| Ayuda (Nielsen 10) | Manual en `docs/`. | Página **/ayuda** dentro de la web. |
| Prevención de errores (Nielsen 5) | Se aceptaba un hogar solo con niños. | Exige un adulto o mayor responsable; aviso si eliges menos de 3 días. |
| Taller Tkinter | No había. | Calculadora de escritorio que reutiliza el Modelo (MVC). |
