"""Configuración del registro de eventos (UD7).

Dos destinos, como pide la guía del Día 7:

* Archivo ``logs/resceu_sistema.log`` (nivel INFO): auditoría técnica.
  Rota al llegar a 1 MB para no llenar nunca el disco.
* Consola (nivel DEBUG): para ver lo que pasa mientras desarrollas.

Niveles usados en el proyecto:
    DEBUG    detalles internos (inicio y fin de transacciones).
    INFO     funcionamiento normal (pedido confirmado, usuario creado).
    WARNING  algo esperado pero anómalo (sin stock, login fallido, bloqueo).
    ERROR    una operación falla por un motivo inesperado.
    CRITICAL eventos graves (Alerta Roja activada, error interno del servidor).
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

NOMBRE_ARCHIVO = "resceu_sistema.log"
FORMATO = "[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s"
TAMANO_MAXIMO_BYTES = 1_000_000
COPIAS_ANTIGUAS = 5


def configurar_logging(carpeta: str, consola: bool = True) -> logging.Logger:
    """Configura el logger raíz de la aplicación (``app``).

    Si se llama varias veces (por ejemplo en los tests), sustituye los
    manejadores anteriores en lugar de duplicar cada línea.

    Args:
        carpeta: Carpeta donde se creará ``resceu_sistema.log``.
        consola: Si es True, también muestra los mensajes en la terminal.

    Returns:
        logging.Logger: El logger ``app`` ya configurado.
    """
    logger = logging.getLogger("app")
    for anterior in [h for h in logger.handlers if getattr(h, "_resceu", False)]:
        logger.removeHandler(anterior)
        anterior.close()

    Path(carpeta).mkdir(parents=True, exist_ok=True)
    formato = logging.Formatter(FORMATO)

    archivo = RotatingFileHandler(
        Path(carpeta) / NOMBRE_ARCHIVO,
        maxBytes=TAMANO_MAXIMO_BYTES,
        backupCount=COPIAS_ANTIGUAS,
        encoding="utf-8",
    )
    archivo.setLevel(logging.INFO)
    archivo.setFormatter(formato)
    archivo._resceu = True
    logger.addHandler(archivo)

    if consola:
        terminal = logging.StreamHandler()
        terminal.setLevel(logging.DEBUG)
        terminal.setFormatter(formato)
        terminal._resceu = True
        logger.addHandler(terminal)

    logger.setLevel(logging.DEBUG)
    return logger
