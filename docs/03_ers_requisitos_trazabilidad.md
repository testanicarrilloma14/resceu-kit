# Fase 2 (UD2): Especificación de Requisitos (ERS) y Trazabilidad — rescEU-Kit

> **Proyecto Integrador:** `rescEU-Kit` · UF2406 · Día 2 de 8
> **Estándar:** IEEE 830 (estructura simplificada) · Clasificación de RNF según **FURPS+**
> **Entregable del día:** 5 RF, 4 RNF medibles, historias de usuario INVEST con Gherkin y matriz de trazabilidad (RTM).

---

## 1. Introducción

### 1.1 Propósito
Este documento define **qué** debe hacer la plataforma `rescEU-Kit` y **con qué calidad**, de forma que cada requisito se pueda comprobar con una prueba automática o una medición.

### 1.2 Alcance
`rescEU-Kit` es una tienda web que:
- permite a los ciudadanos calcular sus necesidades de autonomía (72 horas por defecto) y comprar los kits recomendados;
- permite a **Protección Civil** reservar stock y declarar una **Alerta Roja**;
- permite al **Administrador de Almacén** actualizar el inventario.

### 1.3 Actores (usuarios del sistema)

| Actor | Descripción | Acceso |
| :--- | :--- | :--- |
| **Ciudadano** | Persona que prepara a su hogar para una emergencia. | Público, sin registro |
| **Coordinador de Protección Civil** | Gestiona la Alerta Roja y el stock reservado para emergencias. | Usuario `proteccion_civil` |
| **Administrador de Almacén** | Mantiene el inventario al día (reposiciones de proveedores). | Usuario `almacen` |

### 1.4 Restricciones tecnológicas (el "+" de FURPS+)
- Lenguaje **Python 3.10+**, base de datos **SQLite**, framework web **Flask**, pruebas con **pytest**.
- Arquitectura en **3 capas** (rutas → servicios → repositorios).
- Estilo **PEP 8** verificado con Flake8 y Black (línea máxima de 88 caracteres).

### 1.5 Supuestos (ambigüedades del enunciado resueltas)

| Id | Lo que no dice el enunciado | Decisión adoptada |
| :--- | :--- | :--- |
| S-01 | ¿Varían las kcal con la edad? | **No.** 2.000 kcal por persona y día para todas las edades, como en el Gherkin oficial (4 personas → 24.000 kcal). |
| S-02 | ¿Qué es una "ración"? | 1 ración = 500 kcal. Siempre se redondea hacia arriba. |
| S-03 | ¿Son fijos los 3 días? | 3 días por defecto (72 h); el usuario puede elegir entre 1 y 14. |
| S-04 | ¿Qué kits bloquea la Alerta Roja? | La **venta a particulares de los kits médicos**; el resto se limita a 2 unidades por kit y hogar. |
| S-05 | ¿Quién accede al panel de RF-04? | Requisito derivado **RF-06**: acceso con usuario, contraseña y rol. |
| S-06 | ¿Cómo es el pago? | **Pasarela simulada**: no se cobra dinero real (el enunciado pide checkout simulado). |
| S-07 | Agua de mascotas | Mejora propia: 1 L por mascota y día. |
| S-08 | ¿Se pregunta el sexo de las personas? | **No.** Se pregunta directamente por la necesidad (higiene menstrual, embarazo o lactancia). Es más preciso y respeta la minimización de datos del RGPD. |
| S-09 | ¿Se guardan los datos de salud? | **No.** Solo se usan para calcular; viven en la sesión del navegador (RGPD, art. 9). |

---

## 2. Requisitos Funcionales (RF)

| ID | Nombre | Descripción verificable | Prioridad |
| :--- | :--- | :--- | :---: |
| **RF-01** | Calculadora de necesidades | Dado el número de adultos, niños, mayores, bebés y mascotas, y los días de autonomía (1–14, por defecto 3), el sistema calculará: **agua = personas × 3 L × días** (+ 1 L por mascota y día), **energía = personas × 2.000 kcal × días** y **raciones = kcal / 500** redondeado hacia arriba. Mostrará el kit recomendado con su precio y un botón para añadirlo al carrito con un solo clic. | Must |
| **RF-02** | Catálogo segmentado | El catálogo mostrará los kits de **4 categorías certificadas** (Kit 72h Familiar, Kit Médico/Trauma, Kit Blackout Energético y Mochila Go Bag), filtrables por categoría, con precio, contenido y estado del stock en texto. | Must |
| **RF-03** | Carrito y checkout | El usuario podrá añadir, modificar y eliminar kits. El sistema rechazará cualquier cantidad superior al stock disponible. El checkout pedirá datos de envío, aplicará el 15 % de descuento a familias numerosas, desglosará el IVA del 21 % y mostrará el resumen con un código de pedido. | Must |
| **RF-04** | Bloqueo por Alerta Roja | El Coordinador de Protección Civil podrá **bloquear, liberar y enviar** unidades de cada kit y **activar la Alerta Roja**. Con la alerta activa, los kits médicos no se venderán a particulares y el resto se limitará a 2 unidades por kit y pedido. Toda acción quedará en un registro de auditoría. | Must |
| **RF-05** | Ficha de Resiliencia en PDF | Al confirmar el pedido, el navegador descargará automáticamente (a los 2 s, con aviso y botón de respaldo) una guía PDF personalizada con las necesidades del hogar, la lista de comprobación y la fecha de revisión del kit. | Should |
| **RF-07** *(mejora, HU-09)* | Necesidades especiales | La calculadora tendrá un bloque **opcional** para indicar necesidades del hogar sin preguntar el sexo de nadie: número de personas que usan productos de higiene menstrual, equipo médico eléctrico, medicación diaria, movilidad reducida, embarazo o lactancia, dieta especial y discapacidad sensorial. Con ellas recomendará kits adicionales (mochila infantil por niño; kits de bebé y mascota, uno cada 3 días; kit de higiene íntima por persona; Blackout Solar si hay equipo médico) y mostrará consejos personalizados en pantalla y en la guía PDF. Estos datos **no se guardarán en la base de datos** (RGPD, art. 9). | Should |
| **RF-06** *(derivado)* | Acceso por roles | El panel interno exigirá usuario y contraseña. El rol *Coordinador* gestiona la alerta y el bloqueo; el rol *Almacén* repone stock. Un rol no podrá ejecutar las acciones del otro. | Must |

---

## 3. Requisitos No Funcionales (RNF · FURPS+)

| ID | Categoría FURPS+ | Requisito | Métrica de aceptación |
| :--- | :--- | :--- | :--- |
| **RNF-01** | **P**erformance (Rendimiento) | La calculadora y el catálogo cargan rápido en redes móviles degradadas. | Carga completa **< 1,2 s** con el perfil *Fast 3G* de Chrome DevTools. Página inicial **< 100 KB** sin contar caché. **0** recursos externos (fuentes, CDN). |
| **RNF-02** | **U**sabilidad / Accesibilidad | Cumplimiento WCAG 2.1 nivel AA con modo de alto contraste. | Contraste de texto **≥ 4,5:1** y de componentes **≥ 3:1**. **100 %** de funciones usables solo con teclado. Objetivos táctiles **≥ 44 px**. Lighthouse Accesibilidad **≥ 95**. |
| **RNF-03** | **R**eliability (Fiabilidad) | Integridad transaccional ACID en SQLite: nunca se vende stock que no existe. | **0** ventas por encima del stock en las pruebas. Si falla una línea del pedido, **0** cambios en la base de datos (rollback total). |
| **RNF-04** | **F**uncionalidad · Seguridad (RGPD) | Los datos personales se guardan cifrados. | **100 %** de los campos personales (nombre, email, teléfono, dirección) cifrados en reposo. **0** datos personales en el log. Contraseñas con PBKDF2 de **200.000** iteraciones. |
| *RNF-05* | **S**upportability (Mantenibilidad) | Código mantenible y probado. | **0** avisos de Flake8; Black sin cambios pendientes; **≥ 8** pruebas pytest al 100 % (hay 93). |

---

## 4. Historias de Usuario (INVEST + Gherkin)

Numeración idéntica al Product Backlog del Día 1 (`02_tablero_kanban_backlog.md`).

**Por qué cumplen INVEST:**
- **I**ndependiente: cada historia se puede desarrollar en su propia rama `feature/*`.
- **N**egociable: el *qué* está fijado; el *cómo* lo decide el equipo.
- **V**aliosa: cada una aporta algo visible al ciudadano o a Protección Civil.
- **E**stimable: todas tienen puntos de historia (1–8).
- **S**mall (pequeña): ninguna supera 8 puntos, así que cabe en un sprint.
- **T**estable: cada una tiene escenarios Gherkin y un test automático (ver RTM).

### HU-01 · Calculadora de necesidades 72h (RF-01) · 5 PH · Sprint 1

**COMO** ciudadano preocupado por las alertas meteorológicas extremas,
**QUIERO** introducir el número de convivientes de mi hogar y los días de autonomía deseados,
**PARA** obtener la cantidad exacta de agua potable y alimentos recomendada por rescEU.

```gherkin
Escenario 1: Hogar estándar de 4 personas para 3 días (72h)
  Dado que el usuario introduce 4 personas y 3 días de emergencia
  Cuando pulsa el botón "Calcular mis necesidades"
  Entonces el sistema muestra 36 litros de agua y 24.000 kcal de alimentos
  Y recomienda el "Kit 72h Familiar Plus (4 personas)" con precio y botón de añadir al carrito

Escenario 2: Autonomía de una semana
  Dado que el usuario introduce 1 adulto y 7 días
  Cuando pulsa "Calcular mis necesidades"
  Entonces el sistema muestra 21 litros de agua y 14.000 kcal

Escenario 3: Datos no válidos
  Dado que el usuario escribe "abc" en el campo Adultos
  Cuando pulsa "Calcular mis necesidades"
  Entonces el sistema muestra "Revisa los datos del hogar"
  Y no muestra ningún resultado
```

### HU-02 · Catálogo segmentado (RF-02, RNF-01) · 3 PH · Sprint 1

**COMO** ciudadano que busca suministros,
**QUIERO** explorar un catálogo rápido segmentado en 4 categorías certificadas,
**PARA** elegir el equipamiento adecuado sin perder tiempo.

```gherkin
Escenario 1: Filtrar por categoría
  Dado que estoy en el catálogo
  Cuando pulso el filtro "Kit Médico / Trauma"
  Entonces veo solo los 2 kits médicos

Escenario 2: Kit agotado
  Dado que la "Mochila Go Bag Infantil" tiene 0 unidades
  Entonces veo el texto "Agotado" junto a un icono
  Y no aparece el botón "Añadir"
```

### HU-03 · Modo alto contraste y teclado (RNF-02) · 2 PH · Sprint 1

**COMO** usuario navegando durante un apagón o con baja visión,
**QUIERO** activar un modo de alto contraste y navegar con el teclado,
**PARA** consultar y comprar kits con total accesibilidad.

```gherkin
Escenario 1: Activar el modo alto contraste
  Dado que estoy en cualquier página
  Cuando pulso el botón "Alto contraste"
  Entonces la página cambia a fondo negro con texto blanco y amarillo sin recargarse
  Y el botón queda marcado como pulsado (aria-pressed="true")
  Y la preferencia se recuerda en mi próxima visita

Escenario 2: Navegación por teclado
  Dado que acabo de abrir la portada
  Cuando pulso la tecla Tab
  Entonces el primer elemento enfocado es "Saltar al contenido principal"
  Y el foco se ve siempre con un contorno amarillo
```

### HU-04 · Carrito con validación de stock (RF-03) · 5 PH · Sprint 2

**COMO** comprador,
**QUIERO** añadir kits al carrito, modificar cantidades y ver la disponibilidad real,
**PARA** preparar mi pedido antes de confirmar la compra.

```gherkin
Escenario 1: Añadir dos veces el mismo kit
  Dado que tengo 2 "Botiquín Familiar Certificado" en el carrito
  Cuando añado 3 más
  Entonces el carrito muestra 5 unidades de ese kit

Escenario 2: Superar el stock
  Dado que quedan 4 unidades del "Kit Blackout Solar"
  Cuando intento añadir 5
  Entonces veo "Solo quedan 4 unidades de «Kit Blackout Solar»"
  Y el carrito no cambia
```

### HU-05 · Checkout ACID (RF-03, RNF-03) · 8 PH · Sprint 2

**COMO** comprador,
**QUIERO** completar un checkout simulado respaldado por transacciones ACID,
**PARA** tener la garantía de que no compro stock fantasma cuando hay mucha demanda.

```gherkin
Escenario 1: Compra correcta
  Dado que el "Kit 72h Familiar Plus" tiene 25 unidades
  Y tengo 2 en el carrito
  Cuando relleno mis datos y pulso "Confirmar pedido"
  Entonces el stock pasa a 23
  Y veo "Pedido confirmado" con un código RK-XXXXXXXX y la referencia del pago simulado

Escenario 2: Falla una línea del pedido (atomicidad)
  Dado que tengo 3 botiquines y 99 "Kit Blackout Solar" (solo hay 4) en el carrito
  Cuando confirmo el pedido
  Entonces veo "Solo quedan 4 unidades de «Kit Blackout Solar»"
  Y el stock de botiquines NO cambia

Escenario 3: Familia numerosa
  Dado que el subtotal es 89,90 €
  Cuando marco "Tengo título de familia numerosa" y confirmo
  Entonces se aplica un descuento de 13,49 € y el total es 76,41 €
```

### HU-06 · Ficha de Resiliencia en PDF (RF-05) · 3 PH · Sprint 2

**COMO** ciudadano que finaliza su compra,
**QUIERO** descargar automáticamente la Ficha de Resiliencia en PDF,
**PARA** tener la guía de supervivencia de mi familia guardada o impresa, sin depender de internet.

```gherkin
Escenario 1: Descarga automática
  Dado que acabo de confirmar el pedido RK-1A2B3C4D
  Entonces veo el aviso de que la guía en PDF se descargará automáticamente
  Y a los 2 segundos se descarga "guia-resiliencia-RK-1A2B3C4D.pdf"
  Y la guía incluye mis litros de agua, mis raciones y la lista de comprobación

Escenario 2: Pedido de otra persona
  Cuando intento abrir la guía de un pedido que no es mío
  Entonces veo "Página no encontrada"
```

### HU-07 · Panel de Alerta Roja (RF-04, RF-06) · 5 PH · Sprint 3

**COMO** coordinador de Protección Civil,
**QUIERO** congelar stock y declarar la Alerta Roja desde un panel,
**PARA** priorizar los envíos oficiales ante una catástrofe declarada.

```gherkin
Escenario 1: Activar la Alerta Roja
  Dado que he iniciado sesión como Coordinador de Protección Civil
  Cuando escribo la zona "Valencia" y pulso "Activar Alerta Roja"
  Entonces todas las páginas muestran "Alerta Roja declarada: Valencia"
  Y los kits médicos muestran "Reservado por Alerta Roja" y no se pueden comprar

Escenario 2: Bloquear más de lo disponible
  Dado que el "Kit Blackout Solar" tiene 4 unidades libres
  Cuando intento bloquear 5
  Entonces veo "No se puede bloquear o liberar esa cantidad de stock"
  Y el stock no cambia

Escenario 3: Rol sin permiso
  Dado que he iniciado sesión como Administrador de Almacén
  Cuando intento activar la Alerta Roja
  Entonces veo "Tu perfil no tiene permiso para hacer esta operación"
```

### HU-08 · Cifrado RGPD, excepciones y logs (RNF-04, UD7) · 3 PH · Sprint 3

**COMO** responsable de sistemas y privacidad,
**QUIERO** que los datos personales se guarden cifrados y que los errores de negocio queden registrados en un log,
**PARA** cumplir el RGPD y poder auditar el sistema.

```gherkin
Escenario 1: Datos cifrados
  Dado que un ciudadano confirma un pedido con el teléfono "611222333"
  Cuando consulto la tabla de pedidos
  Entonces el teléfono no aparece en claro

Escenario 2: Error de negocio registrado
  Dado que un pedido se rechaza por falta de stock
  Entonces logs/resceu_sistema.log contiene una línea WARNING con el motivo
  Y no contiene ningún dato personal
```

### HU-09 · Necesidades especiales del hogar (RF-07) · 5 PH · Sprint 3 · *mejora añadida por el Product Owner*

**COMO** persona que cuida de un hogar con bebés, mayores, mascotas o alguien con un tratamiento médico,
**QUIERO** indicar esas necesidades en la calculadora sin dar más datos de los necesarios,
**PARA** recibir un kit y unos consejos adaptados a mi familia real.

```gherkin
Escenario 1: Paciente con equipo médico eléctrico
  Dado que marco "Equipo médico que funciona con electricidad"
  Cuando pulso "Calcular mis necesidades"
  Entonces se recomienda el "Kit Blackout Solar" en lugar del "Kit Blackout Básico"
  Y el primer consejo indica avisar a la compañía eléctrica y al centro de salud

Escenario 2: Bebés y mascotas durante una semana
  Dado un hogar con 2 adultos, 1 bebé, 2 mascotas y 7 días de autonomía
  Cuando pulso "Calcular mis necesidades"
  Entonces se recomiendan 3 "Kit Bebé 72h" y 6 "Kit Mascota 72h"

Escenario 3: Privacidad de los datos de salud
  Dado que he marcado "Medicación diaria" y he confirmado un pedido
  Cuando se consulta la base de datos
  Entonces no aparece ningún dato sobre medicación ni equipos médicos
```

---

## 5. Matriz de Trazabilidad de Requisitos (RTM)

| ID Requisito | Descripción | HU | Clase / Archivo | Test asociado |
| :--- | :--- | :---: | :--- | :--- |
| RF-01 | Calculadora 72h | HU-01 | `app/services/calculadora.py` · `calcular_necesidades()` | `test_calculo_raciones_familia_4()` |
| RF-01 | Recomendación de kits | HU-01 | `app/services/calculadora.py` · `recomendar_kits()` | `test_recomendacion_familia_4_usa_un_kit_plus()` |
| RF-02 | Catálogo segmentado | HU-02 | `app/repositories/kit_repository.py` · `CategoriaKit` | `test_catalogo_muestra_las_4_categorias_y_filtra()` |
| RF-03 | Validación de stock en el carrito | HU-04 | `app/services/carrito_service.py` | `test_no_se_puede_anadir_mas_que_el_stock()` |
| RF-03 | Rechazo de pedido sin stock | HU-05 | `app/services/pedido_service.py` | `test_rechazo_pedido_sin_stock()` |
| RF-03 | Descuento familia numerosa e IVA | HU-05 | `app/services/precios.py` | `test_compra_aplica_descuento_familia_numerosa()` |
| RF-04 | Bloqueo de stock | HU-07 | `app/services/proteccion_civil_service.py` | `test_bloquear_liberar_y_despachar()` |
| RF-04 | Alerta Roja bloquea kits médicos | HU-07 | `app/services/pedido_service.py` · `comprobar_reglas_alerta()` | `test_alerta_roja_bloquea_venta_de_kits_medicos()` |
| RF-05 | Ficha de Resiliencia PDF | HU-06 | `app/services/guia_service.py` · `pdf_service.py` | `test_guia_personalizada_con_bebes_y_mascotas()` |
| RF-06 | Acceso por roles | HU-07 | `app/services/seguridad.py` · `routes/admin.py` | `test_almacen_no_puede_activar_la_alerta()` |
| RNF-01 | Rendimiento < 1,2 s | HU-02 | `templates/` · `static/css/estilos.css` | Medición Lighthouse (*Fast 3G*) en el README |
| RNF-02 | Alto contraste WCAG 2.1 AA | HU-03 | `static/css/estilos.css` · `static/js/app.js` | `test_contraste_wcag_accesible()` |
| RNF-03 | Integridad ACID | HU-05 | `app/database.py` · `transaccion()` | `test_atomicidad_si_falla_la_segunda_linea_no_se_descuenta_la_primera()` |
| RNF-04 | Cifrado RGPD | HU-08 | `app/services/cifrado_service.py` | `test_datos_personales_se_guardan_cifrados()` |
| RF-07 | Necesidades especiales y consejos | HU-09 | `app/services/calculadora.py` · `recomendar_kits()`, `generar_consejos()` | `test_equipo_medico_electrico_recomienda_blackout_solar()` |
| RF-07 | Privacidad de los datos de salud | HU-09 | `app/models/hogar.py` · `NecesidadesEspeciales` (solo en sesión) | `test_datos_de_salud_no_se_guardan_en_la_base_de_datos()` |
| RNF-05 | Sin pedidos duplicados (doble clic) | HU-05 | `pedido_service.confirmar_pedido()` · `token_envio UNIQUE` | `test_doble_clic_en_confirmar_no_duplica_el_pedido()` |
| UD4 | Usabilidad (Nielsen) y calculadora de escritorio | HU-01 | `static/js/app.js` · `ayuda.html` · `escritorio/` | `test_pagina_de_ayuda()` · `test_mismo_resultado_que_la_web()` |
| UD7 | Excepciones y log | HU-08 | `app/exceptions/errores_resceu.py` · `logging_config.py` | `test_checkout_rechazado_queda_en_el_log()` |
