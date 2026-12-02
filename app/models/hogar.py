"""Modelos de la calculadora de necesidades de 72 horas (RF-01)."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Hogar:
    """Composición de la familia que va a prepararse.

    ``bebes`` y ``mascotas`` son una mejora sobre el enunciado.
    """

    adultos: int = 0
    ninos: int = 0
    ancianos: int = 0
    bebes: int = 0
    mascotas: int = 0

    @property
    def personas(self) -> int:
        """Número total de personas (las mascotas no cuentan)."""
        return self.adultos + self.ninos + self.ancianos + self.bebes

    def como_dict(self) -> dict[str, int]:
        """Convierte el hogar en diccionario (para guardarlo en la sesión).

        Returns:
            dict[str, int]: Número de personas de cada grupo.
        """
        return asdict(self)


@dataclass(frozen=True)
class Necesidades:
    """Resultado del cálculo para todo el periodo de autonomía."""

    dias: int
    litros_agua: int
    kcal_totales: int
    raciones: int


@dataclass(frozen=True)
class Recomendacion:
    """Un kit recomendado, cuántas unidades y por qué."""

    sku: str
    cantidad: int
    motivo: str
