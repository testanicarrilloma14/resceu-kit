"""Pasarela de pago SIMULADA (el enunciado pide un checkout simulado).

No se conecta con ningún banco. Existe para que el flujo del checkout tenga
el mismo paso que en una tienda real (verificar stock → cobrar → registrar),
tal como aparece en el diagrama de secuencia. Cambiarla por una pasarela de
verdad solo exigiría reescribir esta función.
"""

import logging
import secrets

from app.exceptions import PagoRechazadoError

logger = logging.getLogger(__name__)

IMPORTE_MAXIMO_CENTIMOS = 500_000  # 5.000 € por pedido: límite de seguridad
BYTES_REFERENCIA_PAGO = 5  # 10 caracteres hexadecimales


def procesar_cobro(total_centimos: int) -> str:
    """Simula el cobro y devuelve una referencia de pago.

    Args:
        total_centimos: Importe total a cobrar en céntimos.

    Returns:
        str: Referencia del pago (por ejemplo SIM-3F9A1C2B7D).

    Raises:
        PagoRechazadoError: si el importe es 0, negativo o supera el máximo.
    """
    if not 0 < total_centimos <= IMPORTE_MAXIMO_CENTIMOS:
        raise PagoRechazadoError(f"Importe no válido para el cobro: {total_centimos}")
    referencia = "SIM-" + secrets.token_hex(BYTES_REFERENCIA_PAGO).upper()
    logger.info(
        "Cobro simulado aceptado: %s por %d céntimos", referencia, total_centimos
    )
    return referencia
