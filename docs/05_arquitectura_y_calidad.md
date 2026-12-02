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
| Type hints en todas las firmas | Todas las funciones públicas declaran tipos de parámetros y retorno. |
| Cero números mágicos | Constantes con nombre: `LITROS_PERSONA_DIA`, `KCAL_PERSONA_DIA`, `TIPO_IVA_PORCENTAJE`, `DESCUENTO_FAMILIA_NUMEROSA_PORCENTAJE`, `PERSONAS_POR_BOTIQUIN`... |
| PEP 8 verificado | Configuración en `.flake8` y `pyproject.toml` (línea máxima de 88). |

## 3. Comandos de auditoría

```bash
black app/ tests/              # formatea el código automáticamente
black --check app/             # comprueba sin cambiar nada (lo que pide la guía)
flake8 app/ --statistics       # debe terminar sin ningún error
```

> Ejecuta `black app/ tests/` **una vez** antes de `black --check`: Black puede reorganizar algunos saltos de línea a su estilo. No cambia lo que hace el código; después vuelve a lanzar `pytest` para confirmarlo.

## 4. Mejoras respecto al ejemplo de la guía

- **Céntimos en vez de `float`:** `precio_base * (1 + 0.21)` con decimales acumula errores de redondeo. Aquí todos los importes son enteros en céntimos y se redondea el ,5 hacia arriba (redondeo comercial, `precios.dividir_redondeando`).
- **El stock no se resta en memoria (`kit.stock -= cantidad`)**, sino en la base de datos dentro de una transacción. Si se restara en memoria, dos compras simultáneas podrían vender la misma última unidad.
- **Excepciones propias** en lugar de `ValueError` genérico para los errores de negocio (ver `07_excepciones_y_logging.md`).
