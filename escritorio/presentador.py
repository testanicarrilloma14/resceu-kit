"""Presentador de la calculadora de escritorio (patrón MVP, UD4 capítulo 5).

Traduce lo que escribe el usuario en la ventana a una llamada al Modelo
(``app/services/calculadora.py``) y prepara los textos que la Vista pinta.

No importa Tkinter: así se puede probar con pytest sin abrir ninguna ventana.
"""
from dataclasses import dataclass

from app.datos_iniciales import KITS
from app.exceptions import DatosHogarInvalidosError
from app.services import calculadora

NOMBRES_KIT = {kit[1]: kit[2] for kit in KITS}   # SKU -> nombre del catálogo


@dataclass(frozen=True)
class ResultadoVista:
    """Todo lo que la ventana necesita pintar tras pulsar "Calcular"."""

    correcto: bool
    error: str = ""
    agua: str = ""
    comida: str = ""
    aviso: str = ""
    kits: tuple[str, ...] = ()
    consejos: tuple[str, ...] = ()


def _miles(numero: int) -> str:
    """Formatea un entero con punto de miles al estilo español: 24000 -> 24.000."""
    return f"{numero:,}".replace(",", ".")


def calcular_desde_formulario(textos: dict[str, str]) -> ResultadoVista:
    """Valida los textos de la ventana, calcula y prepara el resultado.

    Args:
        textos: Valor de cada campo tal como está escrito en la ventana.

    Returns:
        ResultadoVista: Textos listos para pintar, o el mensaje de error.
    """
    try:
        hogar, dias = calculadora.leer_formulario(textos)
    except DatosHogarInvalidosError as error:
        return ResultadoVista(correcto=False, error=error.mensaje_usuario)

    necesidades = calculadora.calcular_necesidades(hogar, dias)
    recomendaciones = calculadora.recomendar_kits(hogar, necesidades)
    aviso = ""
    if dias < calculadora.DIAS_RECOMENDADOS_UE:
        aviso = (
            "La Unión Europea recomienda prepararse para al menos 3 días (72 horas)."
        )
    return ResultadoVista(
        correcto=True,
        agua=f"Agua potable: {necesidades.litros_agua} litros ({dias} días)",
        comida=(
            f"Comida: {_miles(necesidades.kcal_totales)} kcal "
            f"({necesidades.raciones} raciones de 500 kcal)"
        ),
        aviso=aviso,
        kits=tuple(
            f"{r.cantidad} × {NOMBRES_KIT.get(r.sku, r.sku)}" for r in recomendaciones
        ),
        consejos=tuple(calculadora.generar_consejos(hogar)),
    )
