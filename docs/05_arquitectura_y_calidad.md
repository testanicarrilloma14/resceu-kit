# Fase 5 (UD5): Arquitectura Limpia y Calidad PEP 8 — rescEU-Kit

> UF2406 · Día 5 de 8 · **Entregable:** módulos `models/` y `services/` formateados con Black y con cero errores en Flake8.

## 1. Arquitectura en 3 capas

| Capa | Carpeta | Responsabilidad | Prohibido |
| :--- | :--- | :--- | :--- |
| **Presentación** | `app/routes/`, `app/templates/`, `app/static/` | Leer el formulario, llamar al servicio y mostrar la plantilla. | Reglas de negocio y SQL. |
| **Negocio** | `app/services/` | Reglas: calculadora, carrito, pedidos, precios, alerta, cifrado, PDF. | HTML y SQL. |
| **Datos** | `app/repositories/` | El único sitio con SQL. | Reglas de negocio. |
| *Dominio* | `app/models/` | Dataclasses tipadas (`Kit`, `Hogar`, `DatosEnvio`...) y la enumeración `CategoriaKit`. | Acceso a base de datos. |

Una petición siempre baja en el mismo orden: **ruta → servicio → repositorio → SQLite**.

**Prueba de que funciona:** los servicios se prueban sin navegador ni Flask (`tests/test_calculadora.py`, `tests/test_pedido.py`), con una base de datos en memoria.

## 2. Checklist del Día 5

| Punto de la guía | Dónde se cumple |
| :--- | :--- |
| Dataclasses con validaciones | `Kit.__post_init__` lanza `ValueError` si el precio es ≤ 0, el stock es negativo o el bloqueado supera al stock. |
| Enumeraciones | `CategoriaKit` (FAMILIAR, MEDICO, BLACKOUT, GO_BAG). |
| Servicio de negocio desacoplado | `pedido_service.confirmar_pedido()` y `precios.calcular_totales()` (IVA del 21 % y 15 % de descuento por familia numerosa). |
| Type hints en todas las firmas | Las **172 funciones** del proyecto (`app/`, `escritorio/` y scripts) declaran el tipo de cada parámetro y del retorno. Comprobado con un script que recorre el código (`ast`). |
| Cero números mágicos | Constantes con nombre en cada módulo: `LITROS_PERSONA_DIA`, `KCAL_PERSONA_DIA`, `TIPO_IVA_PORCENTAJE`, `DESCUENTO_FAMILIA_NUMEROSA_PORCENTAJE`, `PERSONAS_POR_BOTIQUIN`, `NOMBRE_MIN`/`NOMBRE_MAX`, `LIMITE_ALERTA_POR_DEFECTO`, `BYTES_TOKEN_CSRF`... Los códigos HTTP usan la enumeración `http.HTTPStatus` (`HTTPStatus.NOT_FOUND` en vez de `404`) y la ventana Tkinter tiene sus medidas en constantes (`TAMANO_TEXTO`, `ESPACIO_M`...). |
| PEP 8 verificado | **flake8: 0 errores** y **Black: 48 archivos sin cambios** (ver apartado 3). Configuración en `.flake8` y `pyproject.toml` (línea máxima de 88). |

## 3. Comandos de auditoría

```bash
black app/ tests/              # formatea el código automáticamente
black --check app/             # comprueba sin cambiar nada (lo que pide la guía)
flake8 app/ --statistics       # debe terminar sin ningún error
```

> Ejecuta `black app/ tests/` **una vez** antes de `black --check`: Black puede reorganizar algunos saltos de línea a su estilo. No cambia lo que hace el código; después vuelve a lanzar `pytest` para confirmarlo.

### Resultado de la auditoría (Día 5)

```
$ flake8 app/ --max-line-length=88 --statistics
$ flake8 . --count
0
$ black --check app/
All done! ✨ 🍰 ✨
32 files would be left unchanged.
$ black --check .
All done! ✨ 🍰 ✨
48 files would be left unchanged.
$ pytest
105 passed
```

**Qué encontró la primera auditoría y cómo se corrigió:**

| Hallazgo | Corrección |
| :--- | :--- |
| Black reformateaba 42 archivos (sobre todo saltos de línea en llamadas largas). | `black .` una vez; las 105 pruebas siguen pasando: el formato no cambia el comportamiento. |
| flake8: 6 avisos de líneas en blanco (E302, E303, E305) y 1 línea de 91 caracteres (E501). | Corregidos; la línea larga se partió con una variable intermedia (`nombre_archivo`). |
| Números escritos a mano en la lógica (`80`, `200`, `[-10:]`, `token_hex(16)`, `400`, `404`...). | Constantes con nombre y `HTTPStatus`. |

## 4. Mejoras respecto al ejemplo de la guía

- **Céntimos en vez de `float`:** `precio_base * (1 + 0.21)` con decimales acumula errores de redondeo. Aquí todos los importes son enteros en céntimos y se redondea el ,5 hacia arriba (redondeo comercial, `precios.dividir_redondeando`).
- **El stock no se resta en memoria (`kit.stock -= cantidad`)**, sino en la base de datos dentro de una transacción. Si se restara en memoria, dos compras simultáneas podrían vender la misma última unidad.
- **IVA incluido en el precio:** en España el precio que ve el consumidor final ya lleva el IVA. El ejemplo de la guía lo suma encima (`base * 1,21`); aquí se muestra el total con IVA y se desglosa la base imponible y la cuota en el resumen del pedido.
- **Excepciones propias** en lugar de `ValueError` genérico para los errores de negocio (ver `07_excepciones_y_logging.md`).
