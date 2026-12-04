"""Paquete de excepciones de dominio de rescEU-Kit (UD7).

Todas las clases están en ``errores_resceu.py``. Aquí se reexportan para
poder escribir ``from app.exceptions import StockInsuficienteError``.
"""

from app.exceptions.errores_resceu import (
    RescEUError,
    ConfiguracionError,
    DatosHogarInvalidosError,
    CarritoError,
    CantidadInvalidaError,
    CarritoVacioError,
    StockError,
    KitNoEncontradoError,
    StockInsuficienteError,
    BloqueoInvalidoError,
    LimiteAlertaExcedidoError,
    AlertaCatastrofeActivaError,
    PagoRechazadoError,
    PedidoDuplicadoError,
    DatosContactoInvalidosError,
    AutenticacionError,
    PermisoDenegadoError,
    CifradoError,
)

__all__ = [
    "RescEUError",
    "ConfiguracionError",
    "DatosHogarInvalidosError",
    "CarritoError",
    "CantidadInvalidaError",
    "CarritoVacioError",
    "StockError",
    "KitNoEncontradoError",
    "StockInsuficienteError",
    "BloqueoInvalidoError",
    "LimiteAlertaExcedidoError",
    "AlertaCatastrofeActivaError",
    "PagoRechazadoError",
    "PedidoDuplicadoError",
    "DatosContactoInvalidosError",
    "AutenticacionError",
    "PermisoDenegadoError",
    "CifradoError",
]
