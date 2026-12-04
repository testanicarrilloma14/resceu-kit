"""Confirmación de pedidos con transacción ACID (RF-03, RNF-03, RNF-04)."""

import logging
import re
import secrets
import sqlite3

from app.database import transaccion
from app.exceptions import (
    AlertaCatastrofeActivaError,
    CarritoVacioError,
    DatosContactoInvalidosError,
    LimiteAlertaExcedidoError,
    PagoRechazadoError,
    PedidoDuplicadoError,
    StockError,
    StockInsuficienteError,
)
from app.models import DatosEnvio, Hogar, Kit
from app.repositories import kit_repository, pedido_repository
from app.services import pago_service, precios
from app.services.cifrado_service import Cifrador
from app.config import LIMITE_ALERTA_POR_DEFECTO
from app.services.calculadora import DIAS_POR_DEFECTO
from app.utils import ahora_iso

logger = logging.getLogger(__name__)

PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
PATRON_TELEFONO = re.compile(r"^\+?[0-9 ]{9,17}$")
NOMBRE_MIN, NOMBRE_MAX = 2, 80  # caracteres
DIRECCION_MIN, DIRECCION_MAX = 10, 200  # caracteres
BYTES_CODIGO_PEDIDO = 4  # código RK- de 8 caracteres


def validar_datos_envio(datos: DatosEnvio) -> None:
    """Revisa todos los campos y acumula los errores, campo a campo.

    Acumular (en vez de parar en el primero) permite mostrar todos los
    errores a la vez, que es lo que pide la accesibilidad.

    Args:
        datos: Datos personales del formulario de checkout.

    Raises:
        DatosContactoInvalidosError: con un diccionario ``{campo: mensaje}``.
    """
    errores = {}
    if not NOMBRE_MIN <= len(datos.nombre.strip()) <= NOMBRE_MAX:
        errores["nombre"] = "Escribe tu nombre y apellidos (entre 2 y 80 caracteres)."
    if not PATRON_EMAIL.match(datos.email.strip()):
        errores["email"] = "Escribe un correo válido, por ejemplo: nombre@correo.es"
    if not PATRON_TELEFONO.match(datos.telefono.strip()):
        errores["telefono"] = (
            "Escribe un teléfono de 9 a 15 cifras, por ejemplo: 600 123 456"
        )
    if not DIRECCION_MIN <= len(datos.direccion.strip()) <= DIRECCION_MAX:
        errores["direccion"] = (
            "Escribe la dirección completa: calle, número, código postal y ciudad."
        )
    if not datos.acepta_privacidad:
        errores["acepta_privacidad"] = (
            "Debes aceptar la política de privacidad para enviar el pedido."
        )
    if errores:
        raise DatosContactoInvalidosError(errores)


def comprobar_reglas_alerta(kits: dict, carrito: dict[int, int], limite: int) -> None:
    """Reglas de la Alerta Roja (RF-04):

    1. Los kits prioritarios (médicos) no se venden a particulares.
    2. Del resto, nadie puede llevarse más de ``limite`` unidades de cada
       kit (mejora anti-acaparamiento).

    Args:
        kits: Kits del carrito indexados por id.
        carrito: Carrito como diccionario {id_kit: cantidad}.
        limite: Máximo de unidades por kit.

    Raises:
        AlertaCatastrofeActivaError: si hay un kit prioritario en el carrito.
        LimiteAlertaExcedidoError: si alguna línea supera el límite.
    """
    for kit_id, cantidad in carrito.items():
        kit = kits[kit_id]
        if kit.es_prioritario:
            raise AlertaCatastrofeActivaError(kit.nombre)
        if cantidad > limite:
            raise LimiteAlertaExcedidoError(kit.nombre, limite)


def confirmar_pedido(
    conexion: sqlite3.Connection,
    carrito: dict[int, int],
    datos: DatosEnvio,
    hogar: Hogar,
    cifrador: Cifrador,
    dias: int = DIAS_POR_DEFECTO,
    alerta_activa: bool = False,
    limite_alerta: int = LIMITE_ALERTA_POR_DEFECTO,
    token_envio: str | None = None,
) -> str:
    """Verifica stock, cobra (simulado) y registra el pedido en UNA transacción.

    Orden (igual que el diagrama de secuencia del checkout):
        1. Validar los datos de envío.
        2. BEGIN: verificar y reservar el stock de cada línea.
        3. Cobrar en la pasarela simulada.
        4. Cifrar los datos personales y guardar pedido y líneas.
        5. COMMIT.

    Si cualquier paso falla, ROLLBACK: el stock vuelve a como estaba y no se
    guarda nada. Eso es la "A" (atomicidad) de ACID.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        carrito: Carrito como diccionario {id_kit: cantidad}.
        datos: Datos personales del formulario de checkout.
        hogar: Composición del hogar.
        cifrador: Objeto que cifra los datos personales.
        dias: Días de autonomía (por defecto 3, es decir, 72 horas).
        alerta_activa: True si hay una Alerta Roja declarada.
        limite_alerta: Máximo de unidades por kit durante la Alerta Roja.
        token_envio: Código único del formulario (evita pedidos duplicados).

    Returns:
        str: El código público del pedido (por ejemplo ``RK-8F3A2C1D``).

    Raises:
        CarritoVacioError: si el carrito no tiene productos.
        DatosContactoInvalidosError: si algún dato de envío no es válido.
        AlertaCatastrofeActivaError: si hay Alerta Roja y un kit es médico.
        LimiteAlertaExcedidoError: si se superan las unidades por hogar.
        StockInsuficienteError: si alguna línea no tiene stock.
        PagoRechazadoError: si la pasarela simulada rechaza el cobro.
        PedidoDuplicadoError: si ese formulario ya generó un pedido.
    """
    if token_envio:
        existente = pedido_repository.buscar_codigo_por_token(conexion, token_envio)
        if existente:
            raise PedidoDuplicadoError(existente)
    if not carrito:
        raise CarritoVacioError("Checkout con carrito vacío")
    validar_datos_envio(datos)

    logger.debug("Inicio de checkout: %d líneas", len(carrito))
    try:
        with transaccion(conexion):
            kits = {k: kit_repository.obtener_kit(conexion, k) for k in carrito}
            if alerta_activa:
                comprobar_reglas_alerta(kits, carrito, limite_alerta)
            _reservar_stock(conexion, kits, carrito)

            subtotal = sum(kits[k].precio_total_centimos(c) for k, c in carrito.items())
            totales = precios.calcular_totales(subtotal, datos.familia_numerosa)
            referencia_pago = pago_service.procesar_cobro(totales.total)
            codigo = "RK-" + secrets.token_hex(BYTES_CODIGO_PEDIDO).upper()
            pedido_id = pedido_repository.insertar_pedido(
                conexion,
                codigo,
                ahora_iso(),
                _cifrar_datos(cifrador, datos),
                totales,
                hogar,
                referencia_pago,
                dias,
                token_envio,
            )
            for kit_id, cantidad in carrito.items():
                pedido_repository.insertar_linea(
                    conexion, pedido_id, kit_id, cantidad, kits[kit_id].precio_centimos
                )
    except sqlite3.IntegrityError as error:
        # Dos envíos simultáneos del mismo formulario: la restricción UNIQUE
        # de token_envio rechaza el segundo y el ROLLBACK devuelve el stock.
        existente = token_envio and pedido_repository.buscar_codigo_por_token(
            conexion, token_envio
        )
        if existente:
            logger.warning("Envío duplicado bloqueado para el pedido %s", existente)
            raise PedidoDuplicadoError(existente) from error
        logger.error("Fallo de integridad en el checkout: %s", error, exc_info=True)
        raise
    except (StockError, PagoRechazadoError) as error:
        # Errores de negocio esperados: se registran y se devuelven a la web.
        logger.warning("Checkout rechazado: %s", error)
        raise
    except Exception as error:
        logger.error("Fallo inesperado en el checkout: %s", error, exc_info=True)
        raise
    else:
        # Nunca escribimos datos personales en el log (RGPD).
        logger.info(
            "Pedido %s confirmado: unidades=%d, total=%d céntimos, pago=%s",
            codigo,
            sum(carrito.values()),
            totales.total,
            referencia_pago,
        )
        return codigo
    finally:
        logger.debug("Fin del checkout: transacción cerrada")


def _reservar_stock(
    conexion: sqlite3.Connection, kits: dict[int, Kit], carrito: dict[int, int]
) -> None:
    """Descuenta el stock de cada línea; si una falla, lanza la excepción.

    Raises:
        StockInsuficienteError: si alguna línea no tiene unidades libres.
    """
    for kit_id, cantidad in carrito.items():
        if not kit_repository.descontar_stock(conexion, kit_id, cantidad):
            kit = kits[kit_id]
            raise StockInsuficienteError(kit.nombre, cantidad, kit.disponible)


def _cifrar_datos(cifrador: Cifrador, datos: DatosEnvio) -> dict[str, str]:
    """Cifra los cuatro datos personales del formulario (RNF-04)."""
    return {
        "nombre": cifrador.cifrar(datos.nombre.strip()),
        "email": cifrador.cifrar(datos.email.strip()),
        "telefono": cifrador.cifrar(datos.telefono.strip()),
        "direccion": cifrador.cifrar(datos.direccion.strip()),
    }
