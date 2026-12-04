"""Acceso a la base de datos SQLite y control de transacciones (RNF-03)."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from flask import current_app, g

from app.exceptions import ConfiguracionError

RUTA_ESQUEMA = Path(__file__).with_name("schema.sql")


def conectar(ruta: str) -> sqlite3.Connection:
    """Abre una conexión SQLite configurada para el proyecto.

    ``isolation_level=None`` desactiva las transacciones automáticas de
    Python: así somos nosotros quienes decidimos cuándo empieza (BEGIN) y
    cuándo termina (COMMIT/ROLLBACK) cada transacción.

    Args:
        ruta: Ruta del archivo .env.

    Returns:
        sqlite3.Connection: Conexión configurada.
    """
    conexion = sqlite3.connect(ruta, isolation_level=None)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


def crear_esquema(conexion: sqlite3.Connection) -> None:
    """Crea las tablas si todavía no existen.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
    """
    conexion.executescript(RUTA_ESQUEMA.read_text(encoding="utf-8"))


def comprobar_version_esquema(conexion: sqlite3.Connection) -> None:
    """Detecta una base de datos creada con una versión antigua del esquema.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Raises:
        ConfiguracionError: con la instrucción para regenerarla.
    """
    columnas = {fila["name"] for fila in conexion.execute("PRAGMA table_info(kits)")}
    columnas_pedido = {
        fila["name"] for fila in conexion.execute("PRAGMA table_info(pedidos)")
    }
    antigua = "contenido" in columnas or (
        columnas_pedido and "token_envio" not in columnas_pedido
    )
    if antigua:
        raise ConfiguracionError(
            "La base de datos es de una versión anterior. Borra el archivo "
            "resceu_kit.db y vuelve a arrancar: se crea de nuevo automáticamente."
        )


def esquema_existe(conexion: sqlite3.Connection) -> bool:
    """Indica si la base de datos ya tiene la tabla de kits creada.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Returns:
        bool: True si la tabla de kits ya existe.
    """
    fila = conexion.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='kits'"
    ).fetchone()
    return fila is not None


@contextmanager
def transaccion(conexion: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Ejecuta un bloque como una única transacción ACID.

    ``BEGIN IMMEDIATE`` reserva la escritura desde el principio: si dos
    personas compran la última unidad a la vez, la segunda espera a que la
    primera termine y ya no encontrará stock. Si algo falla dentro del
    bloque, se deshace todo (ROLLBACK) y la excepción sigue su camino.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Yields:
        Iterator[sqlite3.Connection]: La misma conexión, dentro de la transacción.
    """
    conexion.execute("BEGIN IMMEDIATE")
    try:
        yield conexion
    except BaseException:
        conexion.rollback()
        raise
    conexion.commit()


def obtener_conexion() -> sqlite3.Connection:
    """Devuelve la conexión de la petición web actual (una por petición).

    Returns:
        sqlite3.Connection: Conexión de esta petición.
    """
    if "db" not in g:
        g.db = conectar(current_app.config["DATABASE"])
    return g.db


def cerrar_conexion(_error: BaseException | None = None) -> None:
    """Cierra la conexión al terminar la petición web.

    Args:
        _error: Excepción de la petición, si la hubo (no se usa).
    """
    conexion = g.pop("db", None)
    if conexion is not None:
        conexion.close()
