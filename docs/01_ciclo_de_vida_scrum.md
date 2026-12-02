# Fase 1 (UD1): Ciclo de Vida del Software y Planificación Ágil con Scrum — rescEU-Kit

> **Proyecto Integrador:** `rescEU-Kit` — Plataforma de Comercio Electrónico y Resiliencia Humanitaria  
> **Marco Institucional:** Directivas Europeas de Preparación Civil (Informe Niinistö / rescEU — Autonomía ciudadana de 72 horas)  
> **Módulo / Unidad Formativa:** MF0226_3 · UF2406 (UD1: El Ciclo de Vida del Desarrollo de Aplicaciones)

---

## 1. Justificación del Modelo de Proceso: ¿Por qué Scrum Ágil y no Cascada?

En el contexto de una **plataforma de emergencias humanitarias y preparación civil (rescEU-Kit)**, elegir el modelo de ciclo de vida adecuado es una decisión crítica de ingeniería:

1. **Volatilidad de requisitos y normativa europea:** Ante crisis climáticas, apagones eléctricos prolongados o ciberataques a infraestructuras críticas, las recomendaciones de Protección Civil (raciones, tipos de kits certificados, protocolos de bloqueo de stock) evolucionan rápidamente. Un modelo en **Cascada (Waterfall)** congelaría la especificación al inicio y entregaría valor demasiado tarde.
2. **Necesidad de un Producto Mínimo Viable (MVP) temprano:** La ciudadanía necesita disponer cuanto antes de las funcionalidades esenciales (consultar kits certificados y calcular sus necesidades de 72 horas), sin esperar a que el panel administrativo completo o la auditoría avanzada estén terminados.
3. **Mitigación de riesgos técnicos mediante iteraciones cortas:** Trabajar con **Sprints cortos** permite validar la arquitectura en 3 capas, las transacciones ACID en SQLite y la accesibilidad WCAG 2.1 AA de forma incremental, reduciendo el riesgo de defectos ocultos al final del proyecto.
4. **Colaboración y mejora continua:** Las ceremonias Scrum (Sprint Planning, Daily, Sprint Review y Retrospectiva) encajan de forma natural con la programación en parejas y el desarrollo asistido por IA (*Vibe Coding*), permitiendo revisar y refactorizar cada incremento antes de avanzar.

### Comparativa Aplicada a rescEU-Kit

| Criterio | Modelo en Cascada (Descartado) | Modelo Ágil Scrum (Seleccionado) |
| :--- | :--- | :--- |
| **Entrega de valor** | Única entrega al final del proyecto. | Entregas incrementales funcionales en cada Sprint (MVP desde el Sprint 1). |
| **Gestión de cambios** | Rígida; cambiar un requisito de Protección Civil obliga a reabrir fases cerradas. | Flexible; el *Product Backlog* se reprioriza entre Sprints sin bloquear el avance. |
| **Detección de errores** | Tarde, en la fase final de pruebas. | Continua, validando cada historia de usuario con criterios de aceptación y tests. |
| **Adecuación al contexto 72h** | Baja: lento para responder a alertas o nuevas directivas. | Alta: permite lanzar catálogo + calculadora rápido y sumar capacidades críticas después. |

---

## 2. Roadmap de Entregas e Hitos (3 Sprints)

Siguiendo la descomposición incremental del proyecto, el desarrollo se organiza en tres hitos principales:

- **Hito MVP (Sprint 1 — Base Funcional Ciudadana):**
  - Estructura modular en 3 capas (`models`, `services`, `templates/static`).
  - Catálogo básico con las 4 categorías certificadas (Kit 72h Familiar, Kit Médico/Trauma, Kit Blackout Energético y Mochila de Evacuación Rápida "Go Bag") — `RF-02`.
  - Calculadora interactiva de necesidades de 72 horas (3 L de agua/persona/día y 2.000 kcal/persona/día según adultos, niños y ancianos) — `RF-01`.
  - Modo de alto contraste WCAG 2.1 AA y navegación accesible — `RNF-02`.
- **Hito Incremento 2 (Sprint 2 — Flujo Transaccional y Resiliencia):**
  - Carrito de compra, ajuste de cantidades y validación de stock disponible — `RF-03`.
  - Checkout simulado con transacciones ACID en SQLite para evitar venta de stock fantasma — `RNF-03`.
  - Descarga automática de la Ficha de Resiliencia en PDF al completar el pedido — `RF-05`.
- **Hito Incremento 3 (Sprint 3 — Protección Civil, Seguridad y Observabilidad):**
  - Panel administrativo de **Bloqueo por Alerta Roja** para congelar stock individual y destinarlo a envíos masivos — `RF-04`.
  - Cifrado de datos personales de envío y teléfonos en reposo (RGPD) — `RNF-04`.
  - Jerarquía de excepciones de dominio (`StockInsuficienteError`), registro estructurado en `logs/` y suite automatizada `pytest` (`tests/`).

---

## 3. Roles del Equipo Scrum (Dinámica de Aula)

| Rol Scrum | Responsabilidad Principal en `rescEU-Kit` |
| :--- | :--- |
| **Product Owner (PO)** | Representa las necesidades del ciudadano y de Protección Civil; define, ordena por prioridad y valida las historias de usuario del *Product Backlog*. |
| **Scrum Master (SM)** | Vela por el cumplimiento de la metodología Scrum, las convenciones Git, la calidad del código (PEP 8) y la eliminación de bloqueos del equipo. |
| **Equipo de Desarrollo (Developers)** | Diseña, implementa (en parejas y con apoyo de *Vibe Coding*), prueba con `pytest` y documenta los incrementos funcionales de cada Sprint. |

---

## 4. Convención de Ramas Git y Flujo de Trabajo

Para garantizar la estabilidad del código y el trabajo ordenado en equipo desde el Día 1:

- **`main`**: Rama principal protegida. Solo contiene versiones estables y validadas (entregas de fin de Sprint / MVP).
- **`develop`**: Rama de integración continua donde convergen las funcionalidades completadas durante el Sprint en curso.
- **`feature/<id-corta>`**: Ramas temporales creadas desde `develop` para implementar una historia de usuario o tarea específica (por ejemplo, `feature/hu01-calculadora-72h`), que se fusionan de vuelta a `develop` tras validar sus pruebas.
