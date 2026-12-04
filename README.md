# rescEU-Kit: Plataforma de Resiliencia y Emergencias Humanitarias

Proyecto Integrador E2 · UF2406 *El ciclo de vida del desarrollo de aplicaciones* · Certificado IFCD0210.

## Descripción

Aplicación web diseñada bajo las directivas europeas de protección civil (Informe Niinistö, 2024) para que las familias calculen y adquieran sus kits de preparación para 72 horas, y para que Protección Civil reserve stock estratégico durante una catástrofe.

**Funciones principales**
- **Calculadora** de agua y comida para el número de días elegido (3 por defecto), con recomendación de kits y botón para añadirlos al carrito con un solo clic.
- **Catálogo** de 4 categorías certificadas, con el estado del stock en texto e icono.
- **Carrito y checkout** con transacciones ACID, IVA desglosado y descuento para familias numerosas (pago simulado).
- **Guía de resiliencia en PDF**, personalizada y descargada automáticamente al terminar la compra.
- **Panel interno con dos roles:**
  - *Coordinador de Protección Civil:* Alerta Roja y bloqueo de stock.
  - *Administrador de Almacén:* reposición de inventario.
- **Diseño inclusivo (mejora HU-09):** necesidades especiales opcionales (higiene menstrual, equipo médico eléctrico, medicación, movilidad, embarazo, dieta, discapacidad sensorial), kits de bebé, mascota e higiene íntima, consejos personalizados y página para niños en la guía. Los datos de salud no se guardan.
- **Accesibilidad WCAG 2.1 AA:** modo alto contraste, texto grande, modo oscuro automático y navegación completa por teclado.

## Requisitos previos

- Python 3.10 o superior instalado.
- No hace falta instalar ninguna base de datos: SQLite viene con Python.

## Instalación y puesta en marcha en local

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/TU_USUARIO/resceu-kit.git
   cd resceu-kit
   ```
2. Crear y activar el entorno virtual:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Linux / Mac
   .venv\Scripts\activate         # Windows
   ```
3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Generar las claves secretas y las contraseñas del panel (crea el archivo `.env`):
   ```bash
   python scripts/generar_env.py
   ```
   Mientras escribes las contraseñas no se ve nada en pantalla: es normal.
5. Ejecutar la batería de pruebas automatizadas:
   ```bash
   pytest -v
   ```
6. Iniciar la aplicación web:
   ```bash
   python run.py
   ```
   Abre en el navegador: http://127.0.0.1:5000
7. (Opcional, taller UD4) Calculadora de escritorio con Tkinter:
   ```bash
   python app_gui_resceu.py
   ```
   Usa la misma lógica que la web. En Linux puede hacer falta `sudo apt install python3-tk`.

La base de datos `resceu_kit.db` y el catálogo de ejemplo se crean solos en el primer arranque. Si vienes de una versión anterior y aparece un aviso sobre la base de datos, borra `resceu_kit.db` y vuelve a arrancar.

**Usuarios del panel** (http://127.0.0.1:5000/admin)

| Usuario | Rol | Puede |
| :--- | :--- | :--- |
| `proteccion_civil` | Coordinador de Protección Civil | Activar la Alerta Roja; bloquear, liberar y enviar stock |
| `almacen` | Administrador de Almacén | Reponer stock |

## Calidad del código

```bash
pytest -v --color=yes          # 112 pruebas, 100 % en verde (94 % de cobertura)
pytest --cov=app tests/        # cobertura
black app/ escritorio/         Calculadora de escritorio Tkinter (presentador + ventana)
app_gui_resceu.py   Lanzador de la versión de escritorio
tests/              # formato automático (PEP 8, línea de 88)
flake8 app/ --statistics       # cero errores
```

## Estructura del proyecto (arquitectura en 3 capas)

```
app/
├── routes/         Presentación: rutas Flask (sin reglas de negocio)
├── templates/      HTML5 semántico (Jinja2)
├── static/         estilos.css · app.js · calculadora.js
├── services/       Negocio: calculadora, carrito, pedidos, precios, alerta, PDF, cifrado
├── repositories/   Datos: el único sitio con SQL
├── models/         Dataclasses tipadas y la enumeración CategoriaKit
├── exceptions/     errores_resceu.py: jerarquía de excepciones de dominio
├── database.py     Conexión y transacciones ACID
├── schema.sql      Tablas con restricciones CHECK
└── logging_config.py
escritorio/         Calculadora de escritorio Tkinter (presentador + ventana)
app_gui_resceu.py   Lanzador de la versión de escritorio
tests/              112 pruebas pytest
docs/               Documentación de cada día (01 a 09), diagramas UML y wireframes
logs/               resceu_sistema.log
scripts/            generar_env.py
run.py              Punto de entrada
```

## Documentación por fases

| Día | UD | Documento |
| :---: | :--- | :--- |
| 1 | Ciclo de vida y Scrum | [`docs/01_ciclo_de_vida_scrum.md`](docs/01_ciclo_de_vida_scrum.md) · [`docs/02_tablero_kanban_backlog.md`](docs/02_tablero_kanban_backlog.md) |
| 2 | Requisitos y trazabilidad | [`docs/03_ers_requisitos_trazabilidad.md`](docs/03_ers_requisitos_trazabilidad.md) |
| 3 | UML | [`docs/04_modelado_uml.md`](docs/04_modelado_uml.md) |
| 4 | Interfaz gráfica y usabilidad | La propia aplicación · [`docs/09_interfaz_y_usabilidad.md`](docs/09_interfaz_y_usabilidad.md) · calculadora de escritorio `app_gui_resceu.py` |
| 5 | Arquitectura y PEP 8 | [`docs/05_arquitectura_y_calidad.md`](docs/05_arquitectura_y_calidad.md) |
| 6 | Testing | [`docs/06_plan_de_pruebas.md`](docs/06_plan_de_pruebas.md) |
| 7 | Excepciones y logging | [`docs/07_excepciones_y_logging.md`](docs/07_excepciones_y_logging.md) |
| 8 | Documentación | Este README · [`docs/08_manual_de_usuario.md`](docs/08_manual_de_usuario.md) |

## Decisiones técnicas

| Decisión | Motivo |
| :--- | :--- |
| Precios en céntimos (enteros) y redondeo comercial | Evitar errores de redondeo de los decimales |
| `UPDATE ... WHERE stock - bloqueado >= n` | Comprobar y reservar en un solo paso: nunca hay stock fantasma |
| `BEGIN IMMEDIATE` + `ROLLBACK` | Pedido atómico: o se guarda todo o nada (RNF-03) |
| Restricciones `CHECK` en SQL | Segunda red de seguridad si el código fallase |
| Datos personales cifrados y firmados (HMAC-SHA256) | RGPD (RNF-04); el log nunca guarda datos personales |
| HTML generado en el servidor y JavaScript solo como mejora | Carga rápida en 3G (RNF-01) y funciona sin JavaScript |
| Calculadora en Python **y** en JavaScript con las mismas fórmulas | Resultado instantáneo en el navegador; el servidor es la fuente oficial |
| Dos mensajes por excepción (técnico y amable) | El ciudadano nunca ve un error técnico |

## Rendimiento (RNF-01)

Medición con Chrome → F12 → Lighthouse → Móvil (o pestaña Network → *Fast 3G*). La página no usa fuentes, imágenes ni librerías externas.

> *Pega aquí tu captura de Lighthouse con el tiempo obtenido.*

## Autoevaluación con la rúbrica oficial (100 puntos)

| Bloque | Pts | Evidencia |
| :--- | :---: | :--- |
| 1. Ingeniería y requisitos (UD1-UD2) | 15 | Justificación Scrum, backlog de 8 HU, ERS con 6 RF y 5 RNF medibles, HU INVEST con Gherkin y matriz RTM completa (`docs/01`–`03`). |
| 2. Modelado UML (UD3) | 15 | Casos de uso con include/extend y 3 actores, clases con tipos y multiplicidades, secuencia del checkout con `alt`/`loop` (`docs/04`). |
| 3. Web y calculadora (UD4) | 20 | Calculadora con resultado instantáneo, catálogo responsive, modo alto contraste sin recarga, checkout simulado y PDF. |
| 4. Calidad y PEP 8 (UD5) | 15 | 3 capas desacopladas, type hints en todas las firmas, constantes y Enum, Black + Flake8. |
| 5. Testing (UD6) | 15 | 112 pruebas en verde y 94 % de cobertura, fixtures en `conftest.py`, casos límite y excepciones. |
| 6. Excepciones y logging (UD7) | 10 | Paquete `app/exceptions/`, `try/except/else/finally`, `logs/resceu_sistema.log` con 5 niveles. |
| 7. Documentación (UD8) | 10 | Este README, docstrings Google en todas las funciones públicas y manual de usuario. |

## Ramas Git

`main` (versiones entregadas) · `develop` (integración) · `feature/huXX-...` (una por historia de usuario). Commits en formato *Conventional Commits* (`feat:`, `fix:`, `test:`, `docs:`).

## Autores y licencia

Desarrollado para la Evaluación E2 de la UF2406. Licencia MIT.
