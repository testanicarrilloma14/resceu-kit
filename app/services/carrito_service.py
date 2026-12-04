"""Reglas del carrito de compra (RF-03).

El carrito es un diccionario sencillo ``{id_kit: cantidad}`` que la web
guarda en la sesión. Estas funciones no saben nada de Flask: reciben el
diccionario y devuelven uno nuevo, por eso son fáciles de probar.
"""

from app.exceptions import (
    CantidadInvalidaError,
    AlertaCatastrofeActivaError,
    StockInsuficienteError,
)
from app.models import Kit, LineaCarrito, Recomendacion, ResumenCarrito

CANTIDAD_MAXIMA_POR_KIT = 50


def convertir_cantidad(texto: str | int) -> int:
    """Convierte la cantidad del formulario a entero positivo.

    Args:
        texto: Cantidad tal como llega del formulario.

    Returns:
        int: La cantidad como número entero.

    Raises:
        CantidadInvalidaError: si no es un entero entre 1 y 50.
    """
    try:
        cantidad = int(texto)
    except (TypeError, ValueError) as error:
        raise CantidadInvalidaError(f"Cantidad no numérica: {texto!r}") from error
    if not 1 <= cantidad <= CANTIDAD_MAXIMA_POR_KIT:
        raise CantidadInvalidaError(f"Cantidad fuera de rango: {cantidad}")
    return cantidad


def comprobar_venta_permitida(kit: Kit, alerta_activa: bool) -> None:
    """Durante la Alerta Roja los kits prioritarios no se venden (RF-04).

    Args:
        kit: Kit del catálogo.
        alerta_activa: True si hay una Alerta Roja declarada.

    Raises:
        AlertaCatastrofeActivaError: si el kit está reservado para Protección Civil.
    """
    if alerta_activa and kit.es_prioritario:
        raise AlertaCatastrofeActivaError(kit.nombre)


def anadir(
    carrito: dict[int, int], kit: Kit, cantidad: int | str, alerta_activa: bool = False
) -> dict[int, int]:
    """Añade unidades de un kit, sumándolas si ya estaba en el carrito.

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.
        kit: Kit del catálogo.
        cantidad: Unidades que se añaden (texto o número).
        alerta_activa: True si hay una Alerta Roja declarada.

    Returns:
        dict[int, int]: Carrito nuevo.

    Raises:
        AlertaCatastrofeActivaError: si hay Alerta Roja y el kit es prioritario.
        CantidadInvalidaError: si la cantidad no es válida.
        StockInsuficienteError: si se pide más de lo disponible.
    """
    comprobar_venta_permitida(kit, alerta_activa)
    cantidad = convertir_cantidad(cantidad)
    total = carrito.get(kit.id, 0) + cantidad
    if not kit.tiene_stock(total):
        raise StockInsuficienteError(kit.nombre, total, kit.disponible)
    return {**carrito, kit.id: total}


def actualizar(
    carrito: dict[int, int], kit: Kit, cantidad: int | str, alerta_activa: bool = False
) -> dict[int, int]:
    """Cambia la cantidad de un kit. Con cantidad 0 lo elimina.

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.
        kit: Kit del catálogo.
        cantidad: Nueva cantidad (0 elimina la línea).
        alerta_activa: True si hay una Alerta Roja declarada.

    Returns:
        dict[int, int]: Carrito nuevo.
    """
    if str(cantidad).strip() == "0":
        return eliminar(carrito, kit.id)
    comprobar_venta_permitida(kit, alerta_activa)
    cantidad = convertir_cantidad(cantidad)
    if not kit.tiene_stock(cantidad):
        raise StockInsuficienteError(kit.nombre, cantidad, kit.disponible)
    return {**carrito, kit.id: cantidad}


def eliminar(carrito: dict[int, int], kit_id: int) -> dict[int, int]:
    """Quita un kit del carrito (si no estaba, no pasa nada).

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.
        kit_id: Identificador del kit en la base de datos.

    Returns:
        dict[int, int]: Carrito nuevo sin ese kit.
    """
    return {k: v for k, v in carrito.items() if k != kit_id}


def anadir_recomendacion(
    carrito: dict[int, int],
    recomendaciones: list[Recomendacion],
    kits_por_sku: dict[str, Kit],
    alerta_activa: bool = False,
) -> tuple[dict[int, int], list[str]]:
    """Añade de una vez todos los kits recomendados ("un solo clic").

    Si un kit no tiene stock suficiente, se añade lo que haya y se avisa.
    Durante la Alerta Roja, los kits prioritarios se saltan con un aviso.

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.
        recomendaciones: Kits recomendados por la calculadora.
        kits_por_sku: Kits del catálogo indexados por SKU.
        alerta_activa: True si hay una Alerta Roja declarada.

    Returns:
        tuple[dict[int, int], list[str]]: El carrito nuevo y los avisos para
        mostrar al usuario.
    """
    avisos = []
    for recomendacion in recomendaciones:
        kit = kits_por_sku.get(recomendacion.sku)
        if kit is None:
            continue
        if alerta_activa and kit.es_prioritario:
            avisos.append(
                f"«{kit.nombre}» está reservado para Protección Civil "
                "por la Alerta Roja."
            )
            continue
        libre = kit.disponible - carrito.get(kit.id, 0)
        cantidad = min(recomendacion.cantidad, libre)
        if cantidad < recomendacion.cantidad:
            avisos.append(
                f"Solo había {max(cantidad, 0)} de {recomendacion.cantidad} "
                f"unidades de «{kit.nombre}»."
            )
        if cantidad > 0:
            carrito = {**carrito, kit.id: carrito.get(kit.id, 0) + cantidad}
    return carrito, avisos


def resumir(carrito: dict[int, int], kits_por_id: dict[int, Kit]) -> ResumenCarrito:
    """Construye el resumen del carrito con los datos actuales de cada kit.

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.
        kits_por_id: Kits del catálogo indexados por id.

    Returns:
        ResumenCarrito: Líneas con totales y peso.
    """
    lineas = tuple(
        LineaCarrito(kits_por_id[kit_id], cantidad)
        for kit_id, cantidad in carrito.items()
        if kit_id in kits_por_id
    )
    return ResumenCarrito(lineas)


def desde_sesion(datos: dict | None) -> dict[int, int]:
    """La sesión guarda claves de texto; aquí las pasamos a enteros.

    Args:
        datos: Carrito tal como se guarda en la sesión (claves de texto).

    Returns:
        dict[int, int]: Carrito con claves enteras.
    """
    return {int(k): int(v) for k, v in (datos or {}).items()}


def a_sesion(carrito: dict[int, int]) -> dict[str, int]:
    """Prepara el carrito para guardarlo en la sesión (claves de texto).

    Args:
        carrito: Carrito como diccionario {id_kit: cantidad}.

    Returns:
        dict[str, int]: Carrito con claves de texto.
    """
    return {str(k): v for k, v in carrito.items()}
