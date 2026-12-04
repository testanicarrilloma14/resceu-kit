"""Operaciones del Administrador de Almacén: actualizar el inventario."""

import sqlite3

from app.repositories import kit_repository
from app.services.proteccion_civil_service import ejecutar_operacion_stock


def reponer(
    conexion: sqlite3.Connection, kit_id: int, cantidad: int | str, usuario: str
) -> None:
    """Suma al stock las unidades recibidas del proveedor y lo audita.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Unidades recibidas del proveedor.
        usuario: Nombre de usuario del personal autorizado.
    """
    ejecutar_operacion_stock(
        conexion, kit_repository.reponer_stock, "REPOSICION", kit_id, cantidad, usuario
    )
