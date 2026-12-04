"""Cálculo de importes: descuento de familia numerosa e IVA (UD5).

Los precios del catálogo son precios finales con el IVA del 21 % incluido,
como en cualquier tienda para particulares. Aquí solo se calcula el
desglose que aparece en el resumen del pedido.

Todo se calcula en céntimos (números enteros) para no arrastrar errores de
redondeo de los decimales.
"""

from dataclasses import dataclass

TIPO_IVA_PORCENTAJE = 21
DESCUENTO_FAMILIA_NUMEROSA_PORCENTAJE = 15


def dividir_redondeando(dividendo: int, divisor: int) -> int:
    """Divide enteros positivos redondeando el ,5 hacia arriba (redondeo comercial).

    ``round()`` de Python usa el redondeo bancario: round(1348.5) da 1348.
    En una factura, 1348,5 céntimos deben ser 1349.

    Args:
        dividendo: Número entero mayor o igual que 0.
        divisor: Número entero mayor que 0.

    Returns:
        int: El cociente redondeado al entero más próximo (,5 hacia arriba).
    """
    return (2 * dividendo + divisor) // (2 * divisor)


@dataclass(frozen=True)
class Totales:
    """Desglose de importes de un pedido, en céntimos."""

    subtotal: int
    descuento: int
    total: int
    base_imponible: int
    iva: int


def calcular_totales(subtotal_centimos: int, familia_numerosa: bool = False) -> Totales:
    """Aplica el descuento (si procede) y desglosa el IVA incluido.

    Args:
        subtotal_centimos: Suma de las líneas del carrito, IVA incluido.
        familia_numerosa: True si el cliente acredita familia numerosa.

    Returns:
        Totales: Subtotal, descuento, total a pagar, base imponible e IVA.

    Raises:
        ValueError: si el subtotal es negativo.
    """
    if subtotal_centimos < 0:
        raise ValueError("El subtotal no puede ser negativo.")
    descuento = 0
    if familia_numerosa:
        descuento = dividir_redondeando(
            subtotal_centimos * DESCUENTO_FAMILIA_NUMEROSA_PORCENTAJE, 100
        )
    total = subtotal_centimos - descuento
    base_imponible = dividir_redondeando(total * 100, 100 + TIPO_IVA_PORCENTAJE)
    return Totales(
        subtotal=subtotal_centimos,
        descuento=descuento,
        total=total,
        base_imponible=base_imponible,
        iva=total - base_imponible,
    )
