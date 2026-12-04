"""Jerarquía de excepciones de dominio de rescEU-Kit (UD7).

Todas las excepciones heredan de ``RescEUError``. Cada una tiene dos textos:

* ``str(error)``: mensaje técnico, pensado para el archivo de log.
* ``error.mensaje_usuario``: mensaje amable y en lenguaje claro para la web.

Así nunca mostramos detalles internos al ciudadano y el log conserva la
información que necesita el equipo técnico.
"""


class RescEUError(Exception):
    """Base de todos los errores de negocio de la plataforma."""

    mensaje_usuario = "Ha ocurrido un problema. Inténtalo de nuevo."

    def __init__(self, mensaje_tecnico: str = "", mensaje_usuario: str = "") -> None:
        super().__init__(mensaje_tecnico or self.__class__.__name__)
        if mensaje_usuario:
            self.mensaje_usuario = mensaje_usuario


class ConfiguracionError(RescEUError):
    """Falta una variable de configuración obligatoria (por ejemplo, claves)."""


# --- Calculadora ---------------------------------------------------------
class DatosHogarInvalidosError(RescEUError):
    """Los datos del hogar introducidos en la calculadora no son válidos."""

    mensaje_usuario = "Revisa los datos del hogar: deben ser números entre 0 y 20."


# --- Carrito -------------------------------------------------------------
class CarritoError(RescEUError):
    """Base de los errores del carrito."""


class CantidadInvalidaError(CarritoError):
    """La cantidad pedida no es un número entero positivo."""

    mensaje_usuario = "La cantidad debe ser un número entero mayor que 0."


class CarritoVacioError(CarritoError):
    """Se intenta confirmar un pedido sin productos."""

    mensaje_usuario = "Tu carrito está vacío. Añade al menos un kit."


# --- Stock ---------------------------------------------------------------
class StockError(RescEUError):
    """Base de los errores de inventario."""


class KitNoEncontradoError(StockError):
    """El kit solicitado no existe en el catálogo."""

    mensaje_usuario = "Ese kit no existe en el catálogo."


class StockInsuficienteError(StockError):
    """No hay unidades disponibles suficientes para atender la petición."""

    def __init__(self, nombre_kit: str, solicitado: int, disponible: int) -> None:
        super().__init__(
            f"Stock insuficiente para '{nombre_kit}': "
            f"solicitado={solicitado}, disponible={disponible}",
            f"Solo quedan {disponible} unidades de «{nombre_kit}». "
            "Ajusta la cantidad e inténtalo de nuevo.",
        )
        self.nombre_kit = nombre_kit
        self.solicitado = solicitado
        self.disponible = disponible


class BloqueoInvalidoError(StockError):
    """Operación de bloqueo/desbloqueo de Protección Civil imposible."""

    mensaje_usuario = "No se puede bloquear o liberar esa cantidad de stock."


class LimiteAlertaExcedidoError(StockError):
    """Durante una Alerta Roja se supera el límite de unidades por hogar."""

    def __init__(self, nombre_kit: str, limite: int) -> None:
        super().__init__(
            f"Límite de alerta superado en '{nombre_kit}' (límite={limite})",
            f"Durante la Alerta Roja cada hogar puede comprar como máximo "
            f"{limite} unidades de «{nombre_kit}», para que haya para todos.",
        )
        self.limite = limite


class AlertaCatastrofeActivaError(StockError):
    """Durante una Alerta Roja, los kits médicos no se venden a particulares."""

    def __init__(self, nombre_kit: str) -> None:
        super().__init__(
            f"Venta individual bloqueada por Alerta Roja: '{nombre_kit}'",
            f"«{nombre_kit}» está reservado para Protección Civil mientras dure "
            "la Alerta Roja. Si es una urgencia médica, llama al 112.",
        )
        self.nombre_kit = nombre_kit


# --- Checkout ------------------------------------------------------------
class PedidoDuplicadoError(RescEUError):
    """El mismo formulario de checkout se ha enviado dos veces."""

    mensaje_usuario = "Tu pedido ya se había registrado. No se ha cobrado dos veces."

    def __init__(self, codigo: str) -> None:
        super().__init__(f"Envío duplicado del pedido {codigo}")
        self.codigo = codigo


class PagoRechazadoError(RescEUError):
    """La pasarela de pago (simulada) no acepta el cobro."""

    mensaje_usuario = "No se ha podido procesar el pago. No se ha cobrado nada."


class DatosContactoInvalidosError(RescEUError):
    """Uno o varios campos del formulario de envío no son válidos.

    ``errores`` es un diccionario ``{campo: mensaje}`` para mostrar cada error
    junto a su campo (requisito de accesibilidad WCAG 3.3.1).
    """

    mensaje_usuario = "Revisa los datos de envío marcados."

    def __init__(self, errores: dict[str, str]) -> None:
        super().__init__(f"Datos de envío inválidos: {sorted(errores)}")
        self.errores = errores


# --- Seguridad -----------------------------------------------------------
class AutenticacionError(RescEUError):
    """Usuario o contraseña de administrador incorrectos."""

    mensaje_usuario = "Usuario o contraseña incorrectos."


class PermisoDenegadoError(RescEUError):
    """El usuario ha iniciado sesión, pero su rol no permite esa acción."""

    mensaje_usuario = "Tu perfil no tiene permiso para hacer esta operación."


class CifradoError(RescEUError):
    """Un dato cifrado está dañado o se descifró con una clave incorrecta."""

    mensaje_usuario = "No se han podido leer los datos protegidos."
