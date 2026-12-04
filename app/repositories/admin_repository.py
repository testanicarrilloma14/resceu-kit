"""Consultas SQL de administración: usuarios, auditoría y ajustes globales."""

import sqlite3

LIMITE_AUDITORIAS = 15  # acciones que se muestran en el panel


def guardar_administrador(
    conexion: sqlite3.Connection, usuario: str, hash_password: str, rol: str
) -> None:
    """Crea el usuario del panel o actualiza su contraseña y rol si ya existe.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        usuario: Nombre de usuario del personal autorizado.
        hash_password: Hash PBKDF2 de la contraseña.
        rol: Rol del usuario: 'coordinador_pc' o 'almacen'.
    """
    conexion.execute(
        "INSERT INTO administradores (usuario, hash_password, rol) VALUES (?, ?, ?) "
        "ON CONFLICT(usuario) DO UPDATE SET hash_password = excluded.hash_password, "
        "rol = excluded.rol",
        (usuario, hash_password, rol),
    )


def obtener_credenciales(
    conexion: sqlite3.Connection, usuario: str
) -> tuple[str, str] | None:
    """Devuelve (hash, rol) del usuario, o None si no existe.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        usuario: Nombre de usuario del personal autorizado.

    Returns:
        tuple[str, str] | None: (hash, rol) o None si no existe.
    """
    fila = conexion.execute(
        "SELECT hash_password, rol FROM administradores WHERE usuario = ?", (usuario,)
    ).fetchone()
    return (fila["hash_password"], fila["rol"]) if fila else None


def registrar_auditoria(
    conexion: sqlite3.Connection,
    creado_en: str,
    usuario: str,
    accion: str,
    kit_id: int | None = None,
    cantidad: int | None = None,
    detalle: str = "",
) -> None:
    """Añade una entrada al registro de auditoría.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        creado_en: Fecha y hora de creación en formato ISO 8601.
        usuario: Nombre de usuario del personal autorizado.
        accion: Nombre de la acción auditada (por ejemplo BLOQUEO).
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        detalle: Información adicional (por ejemplo la zona afectada).
    """
    conexion.execute(
        "INSERT INTO auditoria (creado_en, usuario, accion, kit_id, cantidad, "
        "detalle) VALUES (?, ?, ?, ?, ?, ?)",
        (creado_en, usuario, accion, kit_id, cantidad, detalle),
    )


def ultimas_auditorias(
    conexion: sqlite3.Connection, limite: int = LIMITE_AUDITORIAS
) -> list:
    """Devuelve las últimas acciones registradas, de la más reciente a la más antigua.

    Args:
        conexion: Conexión abierta a la base de datos.
        limite: Número máximo de filas.

    Returns:
        list: Filas con fecha, usuario, acción, cantidad, detalle y nombre del kit.
    """
    return conexion.execute(
        """SELECT a.creado_en, a.usuario, a.accion, a.cantidad, a.detalle,
                  k.nombre AS kit_nombre
           FROM auditoria a LEFT JOIN kits k ON k.id = a.kit_id
           ORDER BY a.id DESC LIMIT ?""",
        (limite,),
    ).fetchall()


def leer_ajuste(conexion: sqlite3.Connection, clave: str, defecto: str = "") -> str:
    """Lee un ajuste global.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        clave: Nombre del ajuste.
        defecto: Valor que se devuelve si el ajuste no existe.

    Returns:
        str: Valor guardado o el valor por defecto.
    """
    fila = conexion.execute(
        "SELECT valor FROM ajustes WHERE clave = ?", (clave,)
    ).fetchone()
    return fila["valor"] if fila else defecto


def guardar_ajuste(conexion: sqlite3.Connection, clave: str, valor: str) -> None:
    """Crea o actualiza un ajuste global.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        clave: Nombre del ajuste.
        valor: Valor del ajuste.
    """
    conexion.execute(
        "INSERT INTO ajustes (clave, valor) VALUES (?, ?) "
        "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
        (clave, valor),
    )
