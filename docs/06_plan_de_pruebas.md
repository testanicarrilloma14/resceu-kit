# Fase 6 (UD6): Testing Automatizado con Pytest — rescEU-Kit

> UF2406 · Día 6 de 8 · **Entregable:** carpeta `tests/` con todas las pruebas en verde (100 % PASS).

## 1. Resumen

**104 pruebas, 100 % en verde** (el enunciado pide un mínimo de 8). Cada prueba usa una base de datos **nueva y en memoria**, así que no dependen unas de otras ni del orden de ejecución.

| Archivo | Qué prueba | Casos límite y excepciones |
| :--- | :--- | :--- |
| `test_calculadora.py` | Fórmulas de agua y kcal, días, recomendación de kits, necesidades especiales y consejos | Hogar vacío, negativos, 21 personas, 0 y 15 días, texto en lugar de número |
| `test_modelos_y_precios.py` | `Kit.__post_init__`, `tiene_stock`, IVA y familia numerosa | Precio 0, stock negativo, redondeo de medio céntimo |
| `test_carrito.py` | Añadir, sumar, actualizar, eliminar, resumen | Cantidad 0, "abc", 51 unidades, kit agotado, Alerta Roja |
| `test_pedido.py` | Checkout ACID, cifrado, descuento, reglas de alerta, log | Rollback si falla la 2.ª línea, stock bloqueado, WARNING en el log |
| `test_seguridad.py` | Cifrado, contraseñas, roles, bloqueo y reposición | Dato manipulado, clave distinta, rol sin permiso |
| `test_pdf.py` | Estructura del PDF y contenido de la guía | 3 páginas, paréntesis, ñ y € |
| `test_web.py` | La web completa con un navegador simulado | POST sin CSRF, pedido ajeno, panel sin login, almacén sin permiso, datos de salud fuera de la base de datos |

## 2. Fixtures (`tests/conftest.py`)

| Fixture | Para qué |
| :--- | :--- |
| `kit_familiar_valido` / `kit_sin_stock` | Kits en memoria, como en la guía del Día 6. |
| `conexion` | Base de datos SQLite en memoria con el catálogo de ejemplo. |
| `cifrador`, `datos_envio`, `hogar` | Datos válidos reutilizables. |
| `app`, `cliente` | Aplicación Flask con base de datos y log temporales. |
| `cliente_admin`, `cliente_almacen` | Cliente con la sesión de cada rol ya iniciada. |

## 3. Cómo ejecutarlas

```bash
pytest -v --color=yes          # cada prueba con su nombre, en color
pytest --cov=app tests/        # informe de cobertura por archivo
pytest --cov=app --cov-report=html tests/   # informe navegable en htmlcov/index.html
```

Haz una captura de la salida de `pytest -v` y otra de la cobertura para la memoria.

## 4. Las 5 pruebas más importantes para la defensa

1. `test_calculo_raciones_familia_4`: el Gherkin oficial (4 personas → 36 L y 24.000 kcal).
2. `test_atomicidad_si_falla_la_segunda_linea_no_se_descuenta_la_primera`: demuestra el ROLLBACK (ACID).
3. `test_alerta_roja_bloquea_venta_de_kits_medicos`: la regla principal de RF-04.
4. `test_datos_personales_se_guardan_cifrados`: RGPD.
5. `test_compra_aplica_descuento_familia_numerosa`: el ejemplo de la guía del Día 6.
