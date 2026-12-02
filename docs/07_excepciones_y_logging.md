# Fase 7 (UD7): Tratamiento de Excepciones y Logging — rescEU-Kit

> UF2406 · Día 7 de 8 · **Entregable:** módulo de excepciones en `app/exceptions/`, logger operativo y fichero de log con trazas reales.

## 1. Jerarquía de excepciones de dominio

Archivo: `app/exceptions/errores_resceu.py`. Todas heredan de `RescEUError`, que hereda de `Exception`.

```text
Exception
└── RescEUError                      (base de la plataforma)
    ├── ConfiguracionError           falta una clave en el .env
    ├── DatosHogarInvalidosError     datos de la calculadora no válidos
    ├── CarritoError
    │   ├── CantidadInvalidaError
    │   └── CarritoVacioError
    ├── StockError
    │   ├── KitNoEncontradoError
    │   ├── StockInsuficienteError   (nombre exigido por el enunciado)
    │   ├── BloqueoInvalidoError
    │   ├── LimiteAlertaExcedidoError
    │   └── AlertaCatastrofeActivaError   kit reservado por Alerta Roja
    ├── PagoRechazadoError
    ├── DatosContactoInvalidosError  teléfono, email o dirección incorrectos
    ├── AutenticacionError
    ├── PermisoDenegadoError
    └── CifradoError
```

**Dos mensajes por excepción:**
- `str(error)` es el mensaje **técnico**, que va al log. Ejemplo: `Stock insuficiente para 'Kit Blackout Solar': solicitado=5, disponible=4`.
- `error.mensaje_usuario` es el mensaje **amable**, que se ve en la web. Ejemplo: `Solo quedan 4 unidades de «Kit Blackout Solar». Ajusta la cantidad e inténtalo de nuevo.`

Un único manejador en `app/__init__.py` (`@app.errorhandler(RescEUError)`) convierte cualquier error de negocio en un aviso en pantalla. El ciudadano nunca ve un error técnico.

## 2. Logger

Archivo: `app/logging_config.py`.

| Destino | Nivel mínimo | Uso |
| :--- | :--- | :--- |
| `logs/resceu_sistema.log` | INFO | Auditoría técnica. Rota al llegar a 1 MB y guarda 5 copias antiguas. |
| Consola | DEBUG | Ver qué pasa mientras desarrollas. |

Formato: `[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s`, el mismo de la guía.

### Criterio de niveles

| Nivel | Cuándo se usa en rescEU-Kit |
| :--- | :--- |
| DEBUG | Inicio y fin de la transacción del checkout. |
| INFO | Funcionamiento normal: pedido confirmado, cobro simulado, inicio de sesión, usuario creado. |
| WARNING | Algo esperado pero anómalo: falta de stock, login fallido, kit bloqueado por alerta, bloqueo de stock. |
| ERROR | Fallo inesperado en el checkout (se guarda la traza completa con `exc_info=True`). |
| CRITICAL | Activación de la Alerta Roja y errores internos del servidor (500). |

## 3. `try / except / else / finally`

En `app/services/pedido_service.py`, función `confirmar_pedido()`:

```python
try:
    with transaccion(conexion):          # BEGIN ... COMMIT / ROLLBACK
        ...                              # reservar stock, cobrar, guardar
except (StockError, PagoRechazadoError) as error:
    logger.warning("Checkout rechazado: %s", error)    # error de negocio esperado
    raise
except Exception as error:
    logger.error("Fallo inesperado en el checkout: %s", error, exc_info=True)
    raise
else:
    logger.info("Pedido %s confirmado: ...", codigo)   # solo si no hubo error
    return codigo
finally:
    logger.debug("Fin del checkout: transacción cerrada")   # siempre
```

**Ningún `except: pass`.** Todos los errores se registran y se vuelven a lanzar (`raise`) para que la capa web los muestre.

## 4. Trazas reales (evidencia)

Contenido real de `logs/resceu_sistema.log` tras una sesión de prueba: un pedido, un intento de comprar más stock del que hay, un login fallido, un bloqueo de stock, la activación de la Alerta Roja y un intento de comprar un botiquín durante la alerta.

```text
[2026-12-02 19:59:41,982] [INFO] [app]: Usuario 'proteccion_civil' creado con rol coordinador_pc
[2026-12-02 19:59:42,020] [INFO] [app]: Usuario 'almacen' creado con rol almacen
[2026-12-02 19:59:42,027] [INFO] [app]: Aplicación iniciada (BD: resceu_kit.db)
[2026-12-02 19:59:42,055] [INFO] [app.services.pago_service]: Cobro simulado aceptado: SIM-3FEBCAADC5 por 27970 céntimos
[2026-12-02 19:59:42,056] [INFO] [app.services.pedido_service]: Pedido RK-F6D16DBB confirmado: unidades=3, total=27970 céntimos, pago=SIM-3FEBCAADC5
[2026-12-02 19:59:42,058] [WARNING] [app]: StockInsuficienteError: Stock insuficiente para 'Kit Blackout Solar': solicitado=9, disponible=4
[2026-12-02 19:59:42,090] [WARNING] [app.services.seguridad]: Login fallido para el usuario 'proteccion_civil'
[2026-12-02 19:59:42,123] [INFO] [app.services.seguridad]: Inicio de sesión de 'proteccion_civil' con rol coordinador_pc
[2026-12-02 19:59:42,127] [WARNING] [app.services.proteccion_civil_service]: BLOQUEO: BLK-SOL x3 por proteccion_civil
[2026-12-02 19:59:42,130] [CRITICAL] [app.services.proteccion_civil_service]: ALERTA_ACTIVADA por proteccion_civil (zona: Valencia)
[2026-12-02 19:59:42,133] [WARNING] [app]: AlertaCatastrofeActivaError: Venta individual bloqueada por Alerta Roja: 'Botiquín Familiar Certificado'
```

**RGPD:** el log no contiene nombres, emails, teléfonos ni direcciones. Lo comprueban las pruebas `test_compra_completa_de_principio_a_fin` y `test_checkout_rechazado_queda_en_el_log`.

> Para la memoria: arranca la web, haz un pedido y un intento fallido, abre `logs/resceu_sistema.log` y haz una captura con **tus** trazas.
