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


@dataclass(frozen=True)
class NecesidadesEspeciales:
    """Necesidades especiales del hogar (mejora HU-09).

    No se pregunta el sexo de nadie: se pregunta directamente por la
    necesidad (por ejemplo, productos de higiene menstrual). Así se pide solo
    el dato imprescindible (minimización del RGPD).

    Varios campos son **datos de salud**, una categoría especial del RGPD
    (artículo 9). Por eso solo se usan para calcular la recomendación y la
    guía PDF: viven en la sesión del navegador y nunca se guardan en la base
    de datos.
    """

    personas_higiene_menstrual: int = 0
    embarazo_lactancia: bool = False
    medicacion_cronica: bool = False
    equipo_medico_electrico: bool = False
    movilidad_reducida: bool = False
    dieta_especial: bool = False
    discapacidad_sensorial: bool = False

    @property
    def alguna(self) -> bool:
        """True si se ha marcado al menos una necesidad especial."""
        return any(asdict(self).values())

    def como_dict(self) -> dict[str, int | bool]:
        """Convierte las necesidades en diccionario (para la sesión).

        Returns:
            dict[str, int | bool]: Valor de cada necesidad.
        """
        return asdict(self)
