"""Consultas SQL sobre categorías y kits."""
import sqlite3

from app.exceptions import KitNoEncontradoError
from app.models import Categoria, ElementoKit, Kit

_SELECT_KIT = """
    SELECT k.*, c.slug AS categoria_slug, c.nombre AS categoria_nombre
    FROM kits k JOIN categorias c ON c.id = k.categoria_id
"""


def _elementos(conexion: sqlite3.Connection, ids: list[int]) -> dict[int, tuple]:
    """Carga en una sola consulta los elementos de varios kits."""
    if not ids:
        return {}
    marcadores = ",".join("?" for _ in ids)
    resultado: dict[int, list[ElementoKit]] = {kit_id: [] for kit_id in ids}
    for fila in conexion.execute(
        f"SELECT * FROM elementos_kit WHERE kit_id IN ({marcadores}) ORDER BY id", ids
    ):
        resultado[fila["kit_id"]].append(
            ElementoKit(
                fila["nombre_articulo"], fila["cantidad"], bool(fila["es_critico"])
            )
        )
    return {kit_id: tuple(lista) for kit_id, lista in resultado.items()}


def _a_kits(conexion: sqlite3.Connection, filas: list[sqlite3.Row]) -> list[Kit]:
    """Convierte filas de la base de datos en objetos ``Kit`` con sus elementos."""
    elementos = _elementos(conexion, [fila["id"] for fila in filas])
    return [_a_kit(fila, elementos[fila["id"]]) for fila in filas]


def _a_kit(fila: sqlite3.Row, elementos: tuple[ElementoKit, ...]) -> Kit:
    """Convierte una fila de la base de datos en un objeto ``Kit``."""
    return Kit(
        id=fila["id"],
        categoria_slug=fila["categoria_slug"],
        categoria_nombre=fila["categoria_nombre"],
        sku=fila["sku"],
        nombre=fila["nombre"],
        descripcion=fila["descripcion"],
        elementos=elementos,
        precio_centimos=fila["precio_centimos"],
        stock=fila["stock"],
        stock_bloqueado=fila["stock_bloqueado"],
        litros_agua=fila["litros_agua"],
        raciones=fila["raciones"],
        peso_kg=fila["peso_kg"],
        vida_util_meses=fila["vida_util_meses"],
    )


def listar_categorias(conexion: sqlite3.Connection) -> list[Categoria]:
    """Devuelve las categorías en el orden de presentación.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.

    Returns:
        list[Categoria]: Las categorías ordenadas.
    """
    filas = conexion.execute(
        "SELECT id, slug, nombre, descripcion FROM categorias ORDER BY orden"
    ).fetchall()
    return [Categoria(**dict(fila)) for fila in filas]


def listar_kits(
    conexion: sqlite3.Connection, categoria_slug: str | None = None
) -> list[Kit]:
    """Devuelve los kits, opcionalmente filtrados por categoría.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        categoria_slug: Categoría por la que filtrar (None = todas).

    Returns:
        list[Kit]: Kits con sus elementos.
    """
    if categoria_slug:
        filas = conexion.execute(
            _SELECT_KIT + " WHERE c.slug = ? ORDER BY c.orden, k.precio_centimos",
            (categoria_slug,),
        ).fetchall()
    else:
        filas = conexion.execute(
            _SELECT_KIT + " ORDER BY c.orden, k.precio_centimos"
        ).fetchall()
    return _a_kits(conexion, filas)


def obtener_kit(conexion: sqlite3.Connection, kit_id: int) -> Kit:
    """Devuelve un kit por su id.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.

    Returns:
        Kit: El kit con sus elementos.

    Raises:
        KitNoEncontradoError: si no existe.
    """
    fila = conexion.execute(_SELECT_KIT + " WHERE k.id = ?", (kit_id,)).fetchone()
    if fila is None:
        raise KitNoEncontradoError(f"Kit id={kit_id} no existe")
    return _a_kits(conexion, [fila])[0]


def obtener_kits_por_sku(
    conexion: sqlite3.Connection, skus: list[str]
) -> dict[str, Kit]:
    """Devuelve un diccionario ``{sku: Kit}`` con los SKU pedidos que existan.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        skus: Lista de códigos SKU.

    Returns:
        dict[str, Kit]: Kits encontrados por SKU.
    """
    if not skus:
        return {}
    marcadores = ",".join("?" for _ in skus)
    filas = conexion.execute(
        _SELECT_KIT + f" WHERE k.sku IN ({marcadores})", skus
    ).fetchall()
    return {kit.sku: kit for kit in _a_kits(conexion, filas)}


def obtener_kits_por_id(
    conexion: sqlite3.Connection, ids: list[int]
) -> dict[int, Kit]:
    """Devuelve un diccionario ``{id: Kit}`` con los ids pedidos que existan.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        ids: Lista de identificadores de kit.

    Returns:
        dict[int, Kit]: Kits encontrados por id.
    """
    if not ids:
        return {}
    marcadores = ",".join("?" for _ in ids)
    filas = conexion.execute(
        _SELECT_KIT + f" WHERE k.id IN ({marcadores})", ids
    ).fetchall()
    return {kit.id: kit for kit in _a_kits(conexion, filas)}


def descontar_stock(conexion: sqlite3.Connection, kit_id: int, cantidad: int) -> bool:
    """Resta unidades vendidas solo si hay stock libre suficiente.

    La condición va dentro del propio UPDATE: comprobar y restar ocurre en
    un único paso, así dos compras simultáneas no pueden vender la misma
    unidad (no hay "stock fantasma").

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.

    Returns:
        bool: True si se descontó; False si no había unidades suficientes.
    """
    cursor = conexion.execute(
        "UPDATE kits SET stock = stock - :cantidad "
        "WHERE id = :id AND stock - stock_bloqueado >= :cantidad",
        {"cantidad": cantidad, "id": kit_id},
    )
    return cursor.rowcount == 1


def bloquear_stock(conexion: sqlite3.Connection, kit_id: int, cantidad: int) -> bool:
    """Reserva unidades libres para Protección Civil (RF-04).

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.

    Returns:
        bool: True si se bloqueó; False si no había unidades libres.
    """
    cursor = conexion.execute(
        "UPDATE kits SET stock_bloqueado = stock_bloqueado + :cantidad "
        "WHERE id = :id AND stock - stock_bloqueado >= :cantidad",
        {"cantidad": cantidad, "id": kit_id},
    )
    return cursor.rowcount == 1


def liberar_stock(conexion: sqlite3.Connection, kit_id: int, cantidad: int) -> bool:
    """Devuelve a la venta unidades que estaban reservadas.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.

    Returns:
        bool: True si se liberó; False si no había tantas bloqueadas.
    """
    cursor = conexion.execute(
        "UPDATE kits SET stock_bloqueado = stock_bloqueado - :cantidad "
        "WHERE id = :id AND stock_bloqueado >= :cantidad",
        {"cantidad": cantidad, "id": kit_id},
    )
    return cursor.rowcount == 1


def despachar_stock_bloqueado(
    conexion: sqlite3.Connection, kit_id: int, cantidad: int
) -> bool:
    """Registra la salida física de unidades reservadas hacia la emergencia.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.

    Returns:
        bool: True si se registró; False si no había tantas bloqueadas.
    """
    cursor = conexion.execute(
        "UPDATE kits SET stock = stock - :cantidad, "
        "stock_bloqueado = stock_bloqueado - :cantidad "
        "WHERE id = :id AND stock_bloqueado >= :cantidad",
        {"cantidad": cantidad, "id": kit_id},
    )
    return cursor.rowcount == 1


def reponer_stock(conexion: sqlite3.Connection, kit_id: int, cantidad: int) -> bool:
    """Suma unidades recibidas del proveedor (Administrador de Almacén).

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        kit_id: Identificador del kit en la base de datos.
        cantidad: Número de unidades.

    Returns:
        bool: True si el kit existe y se actualizó.
    """
    cursor = conexion.execute(
        "UPDATE kits SET stock = stock + :cantidad WHERE id = :id",
        {"cantidad": cantidad, "id": kit_id},
    )
    return cursor.rowcount == 1
