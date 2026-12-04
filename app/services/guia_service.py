"""Contenido de la Ficha de Resiliencia familiar en PDF (RF-05)."""

from collections.abc import Mapping, Sequence
from datetime import date, timedelta

from app.models import Hogar, NecesidadesEspeciales
from app.services.calculadora import (
    DIAS_POR_DEFECTO,
    calcular_necesidades,
    generar_consejos,
)
from app.services.pdf_service import generar_pdf
from app.utils import formatear_euros, formatear_fecha

MESES_REVISION = 6
DIAS_POR_MES = 30  # aproximación suficiente para fijar la próxima revisión
PRIMERA_SECCION_VARIABLE = 4  # las secciones 1 a 3 son fijas
GRUPOS = (
    ("adultos", "adulto", "adultos"),
    ("ninos", "niño", "niños"),
    ("ancianos", "persona mayor", "personas mayores"),
    ("bebes", "bebé", "bebés"),
    ("mascotas", "mascota", "mascotas"),
)


def describir_hogar(hogar: Hogar) -> str:
    """Texto natural del hogar: '2 adultos, 1 niño y 1 mascota'.

    Args:
        hogar: Composición del hogar.

    Returns:
        str: Descripción en lenguaje natural.
    """
    partes = [
        f"{getattr(hogar, campo)} {singular if getattr(hogar, campo) == 1 else plural}"
        for campo, singular, plural in GRUPOS
        if getattr(hogar, campo)
    ]
    if len(partes) == 1:
        return partes[0]
    return ", ".join(partes[:-1]) + " y " + partes[-1]


LISTA_COMPROBACION = (
    "Agua potable embotellada guardada en un lugar fresco y oscuro.",
    "Raciones de comida que no necesiten frigorífico ni cocinar.",
    "Botiquín revisado y medicación habitual de cada persona para 7 días.",
    "Linterna, radio a pilas o dinamo y pilas de repuesto.",
    "Batería externa cargada y cargador para el móvil.",
    "Copia de documentos (DNI, tarjeta sanitaria, seguros) en bolsa estanca.",
    "Algo de dinero en efectivo y en billetes pequeños.",
    "Ropa de abrigo, manta térmica y calzado cómodo por persona.",
    "Silbato, copia de llaves y mapa en papel de la zona.",
)

CONSEJOS_EMERGENCIA = (
    "Ante un peligro inmediato llama al 112, el teléfono europeo de emergencias.",
    "Sigue solo la información oficial: radio, autoridades y Protección Civil.",
    "Usa el teléfono lo mínimo para no saturar las líneas ni gastar batería.",
    "En un apagón desconecta los electrodomésticos y deja una luz encendida "
    "para saber cuándo vuelve.",
    "Nunca uses generadores, barbacoas ni estufas de combustión dentro de casa.",
    "Si te piden evacuar, coge la mochila de evacuación y no vuelvas a por objetos.",
)


PAGINA_NINOS = (
    ("titulo", "Nuestro plan de emergencia"),
    ("nota", "Página para leer y rellenar con los niños de la casa."),
    ("subtitulo", "Si pasa algo, yo sé qué hacer"),
    ("casilla", "Sé dónde está mi mochila y qué lleva dentro."),
    ("casilla", "Me sé el nombre y el teléfono de un adulto de la familia."),
    ("casilla", "Si oigo la alarma, busco a un adulto y hago lo que me dice."),
    ("casilla", "Sé cuál es nuestro punto de encuentro."),
    ("casilla", "El 112 es el número para pedir ayuda."),
    ("subtitulo", "Mis datos"),
    ("texto", "Me llamo: ________________________________"),
    ("texto", "Mi adulto de confianza es: ________________________________"),
    ("texto", "Su teléfono es: ________________________________"),
    ("texto", "Nuestro punto de encuentro es: ________________________________"),
    ("subtitulo", "Para los adultos"),
    (
        "texto",
        "Practicad el plan como un juego un par de veces al año. Que cada niño "
        "prepare su mochila con algo que le dé tranquilidad: un muñeco, un "
        "cuento o un juego sin pilas.",
    ),
)


def construir_guia(
    pedido: Mapping,
    lineas: Sequence[Mapping],
    hogar: Hogar,
    dias: int = DIAS_POR_DEFECTO,
    hoy: date | None = None,
    especiales: NecesidadesEspeciales | None = None,
) -> bytes:
    """Construye el PDF personalizado para el pedido (RF-05).

    Args:
        pedido: Fila del pedido (código, fecha y total).
        lineas: Filas con nombre y cantidad de cada kit comprado.
        hogar: Composición del hogar, si se usó la calculadora.
        dias: Días de autonomía elegidos en la calculadora.
        hoy: Fecha de referencia (se puede fijar en los tests).
        especiales: Necesidades especiales del hogar (mejora HU-09). Llegan
            de la sesión: no se guardan en la base de datos.

    Returns:
        bytes: El archivo PDF listo para descargar.
    """
    hoy = hoy or date.today()
    revision = hoy + timedelta(days=DIAS_POR_MES * MESES_REVISION)
    bloques = [
        ("titulo", "Guía de resiliencia familiar"),
        (
            "nota",
            f"Pedido {pedido['codigo']} · "
            f"{formatear_fecha(pedido['creado_en'])} · "
            f"Total {formatear_euros(pedido['total_centimos'])}",
        ),
        ("subtitulo", f"1. Vuestro plan de {dias} días"),
    ]
    if hogar.personas:
        necesidades = calcular_necesidades(hogar, dias)
        bloques += [
            ("texto", f"Hogar: {describir_hogar(hogar)}."),
            (
                "texto",
                f"Agua necesaria: {necesidades.litros_agua} litros "
                f"({necesidades.dias} días).",
            ),
            (
                "texto",
                f"Comida necesaria: {necesidades.raciones} raciones "
                f"({necesidades.kcal_totales:,} kcal).".replace(",", "."),
            ),
        ]
    else:
        bloques.append(
            (
                "texto",
                "Calcula tus necesidades exactas en la calculadora de "
                "rescEU-Kit: 3 litros de agua y 2.000 kcal "
                "por persona y día.",
            )
        )

    bloques.append(("subtitulo", "2. Lo que habéis pedido"))
    for linea in lineas:
        bloques.append(("texto", f"{linea['cantidad']} x {linea['nombre']}"))

    bloques.append(("subtitulo", "3. Lista de comprobación del hogar"))
    bloques += [("casilla", item) for item in LISTA_COMPROBACION]
    if hogar.bebes:
        bloques.append(("casilla", "Pañales, leche de fórmula y biberones."))
    if hogar.mascotas:
        bloques.append(
            ("casilla", "Comida, agua, correa y transportín para cada mascota.")
        )
    especiales = especiales or NecesidadesEspeciales()
    if especiales.personas_higiene_menstrual:
        bloques.append(("casilla", "Productos de higiene menstrual e íntima."))

    numero = PRIMERA_SECCION_VARIABLE
    consejos = generar_consejos(hogar, especiales)
    if consejos:
        bloques.append(("subtitulo", f"{numero}. Consejos para vuestro hogar"))
        bloques += [("texto", f"- {consejo}") for consejo in consejos]
        numero += 1

    bloques.append(("subtitulo", f"{numero}. Durante la emergencia"))
    bloques += [("texto", f"- {consejo}") for consejo in CONSEJOS_EMERGENCIA]

    bloques += [
        ("subtitulo", f"{numero + 1}. Mantenimiento del kit"),
        (
            "texto",
            f"Revisa caducidades y pilas cada {MESES_REVISION} meses. "
            f"Próxima revisión recomendada: {revision.strftime('%d/%m/%Y')}.",
        ),
        ("subtitulo", f"{numero + 2}. Teléfonos y punto de encuentro"),
        ("texto", "Emergencias: 112"),
        ("texto", "Contacto familiar 1: ______________________________"),
        ("texto", "Contacto familiar 2: ______________________________"),
        ("texto", "Punto de encuentro si no podemos volver a casa: _______________"),
        (
            "nota",
            "Documento orientativo. "
            "Sigue siempre las instrucciones de las autoridades.",
        ),
    ]
    if hogar.ninos:
        bloques += [("salto", ""), *PAGINA_NINOS]
    return generar_pdf(bloques, titulo=f"Guía de resiliencia · {pedido['codigo']}")
