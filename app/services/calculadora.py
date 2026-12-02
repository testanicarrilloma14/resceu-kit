"""Calculadora de necesidades de autosuficiencia (RF-01).

Todos los números de negocio están en constantes con nombre al principio del
archivo. Así se pueden revisar, justificar en la documentación y cambiar en
un único sitio.

Criterio oficial (Gherkin de la guía del Día 2): cada persona necesita
3 L de agua y 2.000 kcal al día. Un hogar de 4 personas durante 3 días
necesita 36 L y 24.000 kcal.
"""
import math

from app.exceptions import DatosHogarInvalidosError
from app.models import Hogar, Necesidades, Recomendacion

DIAS_POR_DEFECTO = 3               # 72 horas (Informe Niinistö)
DIAS_MINIMO = 1
DIAS_MAXIMO = 14
LITROS_PERSONA_DIA = 3             # dato del enunciado
LITROS_MASCOTA_DIA = 1             # supuesto propio (mejora)
KCAL_PERSONA_DIA = 2000            # dato del enunciado, igual para todas las edades
KCAL_POR_RACION = 500              # supuesto: una ración = 500 kcal
PERSONAS_POR_BOTIQUIN = 4          # guía del Día 4: un botiquín cada 4 personas
MAXIMO_POR_GRUPO = 20              # evita errores de tecleo (p. ej. 200 adultos)

# SKU de los kits que usa la recomendación automática.
SKU_FAMILIAR_BASICO = "FAM-72-B"   # 18 L y 24 raciones (2 personas, 3 días)
SKU_FAMILIAR_PLUS = "FAM-72-P"     # 36 L y 48 raciones (4 personas, 3 días)
SKU_BOTIQUIN = "MED-BOT"
SKU_BLACKOUT = "BLK-BAS"
LITROS_KIT_BASICO = 18
RACIONES_KIT_BASICO = 24


def validar_hogar(hogar: Hogar) -> None:
    """Comprueba que los datos del hogar tienen sentido.

    Args:
        hogar: Composición del hogar.

    Raises:
        DatosHogarInvalidosError: si algún valor es negativo, demasiado
            grande o si no hay ninguna persona.
    """
    for grupo, valor in hogar.como_dict().items():
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise DatosHogarInvalidosError(f"'{grupo}' no es entero: {valor!r}")
        if not 0 <= valor <= MAXIMO_POR_GRUPO:
            raise DatosHogarInvalidosError(f"'{grupo}' fuera de rango: {valor}")
    if hogar.personas == 0:
        raise DatosHogarInvalidosError(
            "Hogar sin personas",
            "Indica al menos una persona en el hogar.",
        )


def validar_dias(dias: int) -> None:
    """Comprueba que los días de autonomía están entre 1 y 14.

    Args:
        dias: Días de autonomía (por defecto 3, es decir, 72 horas).

    Raises:
        DatosHogarInvalidosError: si están fuera de rango.
    """
    if isinstance(dias, bool) or not isinstance(dias, int) or not (
        DIAS_MINIMO <= dias <= DIAS_MAXIMO
    ):
        raise DatosHogarInvalidosError(
            f"Días fuera de rango: {dias!r}",
            f"Los días de autonomía deben estar entre {DIAS_MINIMO} y {DIAS_MAXIMO}.",
        )


def _entero(datos: dict, campo: str, defecto: int) -> int:
    """Lee un número entero de un formulario web (vacío = valor por defecto)."""
    texto = str(datos.get(campo, "") or "").strip() or str(defecto)
    try:
        return int(texto)
    except ValueError as error:
        raise DatosHogarInvalidosError(f"'{campo}' no numérico: {texto!r}") from error


def leer_formulario(datos: dict) -> tuple[Hogar, int]:
    """Convierte los textos del formulario en un ``Hogar`` y unos días válidos.

    Args:
        datos: Datos del formulario web (request.args o request.form).

    Returns:
        tuple[Hogar, int]: El hogar y los días de autonomía.

    Raises:
        DatosHogarInvalidosError: si algún campo no es válido.
    """
    hogar = Hogar(**{
        grupo: _entero(datos, grupo, 0)
        for grupo in ("adultos", "ninos", "ancianos", "bebes", "mascotas")
    })
    dias = _entero(datos, "dias", DIAS_POR_DEFECTO)
    validar_hogar(hogar)
    validar_dias(dias)
    return hogar, dias


def calcular_necesidades(hogar: Hogar, dias: int = DIAS_POR_DEFECTO) -> Necesidades:
    """Calcula el agua y la comida necesarias para los días indicados.

    Fórmulas:
        litros   = (personas x 3 L + mascotas x 1 L) x días
        kcal     = personas x 2.000 kcal x días
        raciones = kcal / 500, redondeado hacia arriba (nunca quedarse corto)

    Args:
        hogar: Composición del hogar.
        dias: Días de autonomía (por defecto 3, es decir, 72 horas).

    Returns:
        Necesidades: Litros, kcal y raciones para todo el periodo.

    Raises:
        DatosHogarInvalidosError: si el hogar o los días no son válidos.
    """
    validar_hogar(hogar)
    validar_dias(dias)
    litros_dia = (
        hogar.personas * LITROS_PERSONA_DIA + hogar.mascotas * LITROS_MASCOTA_DIA
    )
    kcal_totales = hogar.personas * KCAL_PERSONA_DIA * dias
    return Necesidades(
        dias=dias,
        litros_agua=litros_dia * dias,
        kcal_totales=kcal_totales,
        raciones=math.ceil(kcal_totales / KCAL_POR_RACION),
    )


def recomendar_kits(hogar: Hogar, necesidades: Necesidades) -> list[Recomendacion]:
    """Elige la combinación de kits que cubre las necesidades calculadas.

    1. Calcula cuántos "kits básicos" harían falta para cubrir el agua y
       las raciones, quedándose con el mayor de los dos números.
    2. Cada dos básicos se sustituyen por un Plus (más barato y ligero).
    3. Añade un botiquín por cada 4 personas y un kit de apagón por hogar.

    Args:
        hogar: Composición del hogar.
        necesidades: Resultado de ``calcular_necesidades``.

    Returns:
        list[Recomendacion]: Kits recomendados con su cantidad y motivo.
    """
    unidades_basicas = max(
        math.ceil(necesidades.litros_agua / LITROS_KIT_BASICO),
        math.ceil(necesidades.raciones / RACIONES_KIT_BASICO),
    )
    plus, basicos = divmod(unidades_basicas, 2)
    recomendaciones = []
    if plus:
        recomendaciones.append(Recomendacion(
            SKU_FAMILIAR_PLUS, plus,
            "36 L de agua y 48 raciones por kit.",
        ))
    if basicos:
        recomendaciones.append(Recomendacion(
            SKU_FAMILIAR_BASICO, basicos,
            "Completa el agua y las raciones que faltan.",
        ))
    motivo_botiquin = "Primeros auxilios para todo el hogar."
    if hogar.ancianos or hogar.bebes:
        motivo_botiquin += " Añade aparte la medicación habitual de cada persona."
    botiquines = math.ceil(hogar.personas / PERSONAS_POR_BOTIQUIN)
    recomendaciones.append(Recomendacion(SKU_BOTIQUIN, botiquines, motivo_botiquin))
    recomendaciones.append(Recomendacion(
        SKU_BLACKOUT, 1, "Luz, radio y energía si se corta la electricidad.",
    ))
    return recomendaciones
