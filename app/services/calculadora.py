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
from app.models import Hogar, Necesidades, NecesidadesEspeciales, Recomendacion

DIAS_POR_DEFECTO = 3               # 72 horas (Informe Niinistö)
DIAS_RECOMENDADOS_UE = 3           # por debajo se muestra un aviso, no un error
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
SKU_BLACKOUT_SOLAR = "BLK-SOL"
SKU_GO_BAG_INFANTIL = "GOB-INF"
# Kits de la mejora HU-09 (cada uno cubre a 1 persona o mascota durante 3 días)
SKU_BEBE = "FAM-BEBE"
SKU_MASCOTA = "FAM-MASC"
SKU_HIGIENE_INTIMA = "FAM-HIG"
DIAS_POR_KIT_INDIVIDUAL = 3

CASILLAS_ESPECIALES = (
    "embarazo_lactancia",
    "medicacion_cronica",
    "equipo_medico_electrico",
    "movilidad_reducida",
    "dieta_especial",
    "discapacidad_sensorial",
)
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
    if hogar.adultos + hogar.ancianos == 0:
        raise DatosHogarInvalidosError(
            "Hogar sin persona responsable",
            "Indica al menos un adulto o una persona mayor responsable del hogar.",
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


def leer_necesidades_especiales(datos: dict, hogar: Hogar) -> NecesidadesEspeciales:
    """Lee el bloque opcional "¿Alguien en casa necesita…?" del formulario.

    Args:
        datos: Datos del formulario web (request.args o request.form).
        hogar: Hogar ya validado, para comprobar los números.

    Returns:
        NecesidadesEspeciales: Las necesidades marcadas (todo False si ninguna).

    Raises:
        DatosHogarInvalidosError: si hay más personas con necesidad de
            higiene menstrual que personas (sin contar bebés) en el hogar.
    """
    personas = _entero(datos, "personas_higiene_menstrual", 0)
    maximo = hogar.personas - hogar.bebes
    if not 0 <= personas <= maximo:
        raise DatosHogarInvalidosError(
            f"personas_higiene_menstrual fuera de rango: {personas}",
            f"El número de personas que necesitan productos de higiene menstrual "
            f"debe estar entre 0 y {maximo}.",
        )
    marcadas = {
        casilla: str(datos.get(casilla, "")).lower() in ("si", "on", "1", "true")
        for casilla in CASILLAS_ESPECIALES
    }
    return NecesidadesEspeciales(personas_higiene_menstrual=personas, **marcadas)


def _kits_por_dias(unidades: int, dias: int) -> int:
    """Kits individuales necesarios: uno por persona o mascota cada 3 días."""
    return unidades * math.ceil(dias / DIAS_POR_KIT_INDIVIDUAL)


def recomendar_kits(
    hogar: Hogar,
    necesidades: Necesidades,
    especiales: NecesidadesEspeciales | None = None,
) -> list[Recomendacion]:
    """Elige la combinación de kits que cubre las necesidades calculadas.

    1. Calcula cuántos "kits básicos" harían falta para cubrir el agua y
       las raciones, quedándose con el mayor de los dos números.
    2. Cada dos básicos se sustituyen por un Plus (más barato y ligero).
    3. Añade un botiquín por cada 4 personas y un kit de apagón por hogar
       (el solar si alguien depende de un equipo médico eléctrico).
    4. Mejora HU-09: mochila infantil por niño y kits de bebé, mascota e
       higiene íntima cuando hacen falta.

    Args:
        hogar: Composición del hogar.
        necesidades: Resultado de ``calcular_necesidades``.
        especiales: Necesidades especiales marcadas (opcional).

    Returns:
        list[Recomendacion]: Kits recomendados con su cantidad y motivo.
    """
    especiales = especiales or NecesidadesEspeciales()
    dias = necesidades.dias
    unidades_basicas = max(
        math.ceil(necesidades.litros_agua / LITROS_KIT_BASICO),
        math.ceil(necesidades.raciones / RACIONES_KIT_BASICO),
    )
    plus, basicos = divmod(unidades_basicas, 2)
    recomendaciones = []
    if plus:
        recomendaciones.append(
            Recomendacion(
                SKU_FAMILIAR_PLUS, plus, "36 L de agua y 48 raciones por kit."
            )
        )
    if basicos:
        recomendaciones.append(
            Recomendacion(
                SKU_FAMILIAR_BASICO,
                basicos,
                "Completa el agua y las raciones que faltan.",
            )
        )
    botiquines = math.ceil(hogar.personas / PERSONAS_POR_BOTIQUIN)
    recomendaciones.append(
        Recomendacion(SKU_BOTIQUIN, botiquines, "Primeros auxilios para todo el hogar.")
    )
    if especiales.equipo_medico_electrico:
        recomendaciones.append(
            Recomendacion(
                SKU_BLACKOUT_SOLAR,
                1,
                "Batería solar para el móvil y aparatos pequeños. No sustituye la "
                "batería de respaldo del equipo médico.",
            )
        )
    else:
        recomendaciones.append(
            Recomendacion(
                SKU_BLACKOUT, 1, "Luz, radio y energía si se corta la electricidad."
            )
        )
    if hogar.ninos:
        recomendaciones.append(
            Recomendacion(
                SKU_GO_BAG_INFANTIL,
                hogar.ninos,
                "Una mochila ligera por niño, para que cada uno lleve lo suyo.",
            )
        )
    if hogar.bebes:
        recomendaciones.append(
            Recomendacion(
                SKU_BEBE,
                _kits_por_dias(hogar.bebes, dias),
                "Pañales, leche de fórmula y agua embotellada para prepararla.",
            )
        )
    if hogar.mascotas:
        recomendaciones.append(
            Recomendacion(
                SKU_MASCOTA,
                _kits_por_dias(hogar.mascotas, dias),
                "Comida, cuenco plegable y correa para cada mascota.",
            )
        )
    if especiales.personas_higiene_menstrual:
        recomendaciones.append(
            Recomendacion(
                SKU_HIGIENE_INTIMA,
                especiales.personas_higiene_menstrual,
                "Productos de higiene menstrual e íntima para un ciclo completo.",
            )
        )
    return recomendaciones


def generar_consejos(
    hogar: Hogar, especiales: NecesidadesEspeciales | None = None
) -> list[str]:
    """Consejos personalizados que no se resuelven comprando un kit.

    Se muestran en el resultado de la calculadora y en la guía PDF.

    Args:
        hogar: Composición del hogar.
        especiales: Necesidades especiales marcadas (opcional).

    Returns:
        list[str]: Consejos en lenguaje sencillo, del más urgente al menos.
    """
    especiales = especiales or NecesidadesEspeciales()
    consejos = []
    if especiales.equipo_medico_electrico:
        consejos.append(
            "Equipo médico eléctrico: informa a tu compañía eléctrica y a tu centro "
            "de salud, ten cargada la batería de respaldo del aparato y acuerda "
            "con tu médico qué hacer si el apagón dura más que la batería."
        )
    if especiales.medicacion_cronica or hogar.ancianos:
        consejos.append(
            "Medicación: guarda una reserva de al menos 7 días de cada tratamiento "
            "y una copia de las recetas en una bolsa estanca."
        )
    if especiales.movilidad_reducida:
        consejos.append(
            "Movilidad reducida: decide ya quién ayudará a evacuar y por dónde. "
            "Ten a mano bastón, andador o silla y una linterna junto a la cama."
        )
    if especiales.embarazo_lactancia:
        consejos.append(
            "Embarazo o lactancia: se necesita algo más de agua y comida. "
            "Consulta a tu matrona y guarda tus suplementos y tu informe médico."
        )
    if especiales.dieta_especial:
        consejos.append(
            "Dieta especial (celiaquía, diabetes, alergias): revisa la etiqueta de "
            "las raciones y añade alimentos aptos que conozcas."
        )
    if especiales.discapacidad_sensorial:
        consejos.append(
            "Discapacidad visual o auditiva: el silbato y la linterna de las "
            "mochilas sirven para pedir ayuda; acuerda señales con tus vecinos."
        )
    if hogar.bebes:
        consejos.append(
            "Bebés: prepara los biberones solo con agua embotellada y guarda la "
            "cartilla de vacunación con los documentos."
        )
    if hogar.mascotas:
        consejos.append(
            "Mascotas: no todos los albergues de emergencia admiten animales. "
            "Ten pensado un lugar alternativo y una copia de su cartilla."
        )
    if hogar.ninos:
        consejos.append(
            "Niños: explícales el plan como un juego. La guía PDF incluye una "
            "página para hacerlo juntos."
        )
    return consejos
