"""Panel de Protección Civil: bloqueo de stock y Alerta Roja (RF-04).

Cada operación se hace en una transacción y deja dos rastros:
una fila en la tabla ``auditoria`` (visible en el panel) y una línea en el
archivo de log.
"""

import logging
import sqlite3
from collections.abc import Callable

from app.database import transaccion
from app.exceptions import BloqueoInvalidoError
from app.repositories import admin_repository, kit_repository
from app.services.carrito_service import convertir_cantidad
from app.utils import ahora_iso

logger = logging.getLogger(__name__)

CLAVE_ALERTA = "alerta_roja"
CLAVE_ZONA = "alerta_zona"
LONGITUD_MAXIMA_ZONA = 80  # caracteres del nombre de la zona afectada


def ejecutar_operacion_stock(
    conexion: sqlite3.Connection,
    operacion: Callable[[sqlite3.Connection, int, int], bool],
    accion: str,
    kit_id: int,
    cantidad: int | str,
    usuario: str,
) -> None:
    """Plantilla común a todas las operaciones de stock del panel.

    Valida la cantidad, ejecuta la operación en una transacción, la anota en
    la tabla de auditoría y escribe una línea en el log.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        operacion: Función del repositorio que modifica el stock.
        accion: Nombre de la acción auditada (por ejemplo BLOQUEO).
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        usuario: Nombre de usuario del personal autorizado.

    Raises:
        CantidadInvalidaError, KitNoEncontradoError, BloqueoInvalidoError
    """
    cantidad = convertir_cantidad(cantidad)
    with transaccion(conexion):
        kit = kit_repository.obtener_kit(conexion, kit_id)
        if not operacion(conexion, kit_id, cantidad):
            raise BloqueoInvalidoError(
                f"{accion} imposible en '{kit.nombre}': cantidad={cantidad}, "
                f"stock={kit.stock}, bloqueado={kit.stock_bloqueado}"
            )
        admin_repository.registrar_auditoria(
            conexion, ahora_iso(), usuario, accion, kit_id, cantidad
        )
    logger.warning("%s: %s x%d por %s", accion, kit.sku, cantidad, usuario)


def bloquear(
    conexion: sqlite3.Connection, kit_id: int, cantidad: int | str, usuario: str
) -> None:
    """Congela unidades libres para envíos de Protección Civil.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        usuario: Nombre de usuario del personal autorizado.
    """
    ejecutar_operacion_stock(
        conexion, kit_repository.bloquear_stock, "BLOQUEO", kit_id, cantidad, usuario
    )


def liberar(
    conexion: sqlite3.Connection, kit_id: int, cantidad: int | str, usuario: str
) -> None:
    """Devuelve a la venta unidades bloqueadas.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        usuario: Nombre de usuario del personal autorizado.
    """
    ejecutar_operacion_stock(
        conexion, kit_repository.liberar_stock, "LIBERACION", kit_id, cantidad, usuario
    )


def despachar(
    conexion: sqlite3.Connection, kit_id: int, cantidad: int | str, usuario: str
) -> None:
    """Registra que unidades bloqueadas han salido hacia la zona afectada.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        usuario: Nombre de usuario del personal autorizado.
    """
    ejecutar_operacion_stock(
        conexion,
        kit_repository.despachar_stock_bloqueado,
        "ENVIO_EMERGENCIA",
        kit_id,
        cantidad,
        usuario,
    )


def alerta_activa(conexion: sqlite3.Connection) -> bool:
    """Indica si hay una Alerta Roja declarada.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Returns:
        bool: True si hay una Alerta Roja declarada.
    """
    return admin_repository.leer_ajuste(conexion, CLAVE_ALERTA, "0") == "1"


def zona_alerta(conexion: sqlite3.Connection) -> str:
    """Zona afectada por la alerta (texto libre).

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Returns:
        str: Zona afectada o texto vacío.
    """
    return admin_repository.leer_ajuste(conexion, CLAVE_ZONA, "")


def cambiar_alerta(
    conexion: sqlite3.Connection, activar: bool, zona: str, usuario: str
) -> None:
    """Activa o desactiva la Alerta Roja global y la audita.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        activar: True para activar la alerta, False para desactivarla.
        zona: Zona afectada por la emergencia (texto libre).
        usuario: Nombre de usuario del personal autorizado.
    """
    zona = zona.strip()[:LONGITUD_MAXIMA_ZONA]
    with transaccion(conexion):
        admin_repository.guardar_ajuste(conexion, CLAVE_ALERTA, "1" if activar else "0")
        admin_repository.guardar_ajuste(conexion, CLAVE_ZONA, zona if activar else "")
        accion = "ALERTA_ACTIVADA" if activar else "ALERTA_DESACTIVADA"
        admin_repository.registrar_auditoria(
            conexion, ahora_iso(), usuario, accion, detalle=zona
        )
    logger.critical("%s por %s (zona: %s)", accion, usuario, zona or "-")
