"""Consultas SQL sobre pedidos y sus líneas."""

import sqlite3

from app.models import Hogar
from app.services.precios import Totales


def insertar_pedido(
    conexion: sqlite3.Connection,
    codigo: str,
    creado_en: str,
    datos_cifrados: dict[str, str],
    totales: Totales,
    hogar: Hogar,
    referencia_pago: str,
    dias_autonomia: int,
    token_envio: str | None = None,
) -> int:
    """Guarda la cabecera del pedido y devuelve su id.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        codigo: Código público del pedido (por ejemplo RK-8F3A2C1D).
        creado_en: Fecha y hora de creación en formato ISO 8601.
        datos_cifrados: Nombre, email, teléfono y dirección ya cifrados.
        totales: Desglose de importes del pedido.
        hogar: Composición del hogar.
        referencia_pago: Referencia devuelta por la pasarela de pago simulada.
        dias_autonomia: Días de autonomía elegidos en la calculadora.
        token_envio: Código único del formulario (evita pedidos duplicados).

    Returns:
        int: Identificador interno del pedido creado.
    """
    cursor = conexion.execute(
        """INSERT INTO pedidos (codigo, creado_en, nombre_cifrado, email_cifrado,
               telefono_cifrado, direccion_cifrada,
               subtotal_centimos, descuento_centimos, total_centimos,
               referencia_pago, dias_autonomia, token_envio,
               adultos, ninos, ancianos, bebes, mascotas)
           VALUES (:codigo, :creado_en, :nombre, :email, :telefono, :direccion,
                   :subtotal, :descuento, :total, :referencia, :dias, :token,
                   :adultos, :ninos, :ancianos, :bebes, :mascotas)""",
        {
            "codigo": codigo,
            "creado_en": creado_en,
            **datos_cifrados,
            "subtotal": totales.subtotal,
            "descuento": totales.descuento,
            "total": totales.total,
            "referencia": referencia_pago,
            "dias": dias_autonomia,
            "token": token_envio,
            **hogar.como_dict(),
        },
    )
    return cursor.lastrowid


def insertar_linea(
    conexion: sqlite3.Connection,
    pedido_id: int,
    kit_id: int,
    cantidad: int,
    precio_unitario_centimos: int,
) -> None:
    """Guarda una línea del pedido con el precio del momento de la compra.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        pedido_id: Identificador interno del pedido.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.
        precio_unitario_centimos: Precio por unidad en el momento de la compra.
    """
    conexion.execute(
        "INSERT INTO lineas_pedido (pedido_id, kit_id, cantidad, "
        "precio_unitario_centimos) VALUES (?, ?, ?, ?)",
        (pedido_id, kit_id, cantidad, precio_unitario_centimos),
    )


def obtener_pedido(conexion: sqlite3.Connection, codigo: str) -> sqlite3.Row | None:
    """Devuelve la fila del pedido o None si el código no existe.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        codigo: Código público del pedido (por ejemplo RK-8F3A2C1D).

    Returns:
        sqlite3.Row | None: La fila del pedido o None.
    """
    return conexion.execute(
        "SELECT * FROM pedidos WHERE codigo = ?", (codigo,)
    ).fetchone()


def obtener_lineas(conexion: sqlite3.Connection, pedido_id: int) -> list[sqlite3.Row]:
    """Devuelve las líneas del pedido con el nombre de cada kit.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        pedido_id: Identificador interno del pedido.

    Returns:
        list[sqlite3.Row]: Líneas con cantidad, precio, nombre y SKU.
    """
    return conexion.execute(
        """SELECT l.cantidad, l.precio_unitario_centimos, k.nombre, k.sku
           FROM lineas_pedido l JOIN kits k ON k.id = l.kit_id
           WHERE l.pedido_id = ? ORDER BY l.id""",
        (pedido_id,),
    ).fetchall()


def contar_pedidos(conexion: sqlite3.Connection) -> int:
    """Número total de pedidos (para el panel de administración).

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Returns:
        int: Número de pedidos.
    """
    return conexion.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]


def buscar_codigo_por_token(
    conexion: sqlite3.Connection, token_envio: str
) -> str | None:
    """Devuelve el código del pedido creado con ese formulario, si existe.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        token_envio: Código único del formulario de checkout.

    Returns:
        str | None: El código del pedido o None si todavía no existe.
    """
    fila = conexion.execute(
        "SELECT codigo FROM pedidos WHERE token_envio = ?", (token_envio,)
    ).fetchone()
    return fila["codigo"] if fila else None
