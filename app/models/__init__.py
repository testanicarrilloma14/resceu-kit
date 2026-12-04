"""Modelos de dominio: datos puros, sin acceso a base de datos ni a la web."""

from app.models.hogar import Hogar, Necesidades, NecesidadesEspeciales, Recomendacion
from app.models.kit import (
    CATEGORIAS_PRIORITARIAS,
    Categoria,
    CategoriaKit,
    ElementoKit,
    Kit,
)
from app.models.pedido import DatosEnvio, LineaCarrito, ResumenCarrito

__all__ = [
    "CATEGORIAS_PRIORITARIAS",
    "Categoria",
    "CategoriaKit",
    "ElementoKit",
    "DatosEnvio",
    "Hogar",
    "Kit",
    "LineaCarrito",
    "Necesidades",
    "NecesidadesEspeciales",
    "Recomendacion",
    "ResumenCarrito",
]
