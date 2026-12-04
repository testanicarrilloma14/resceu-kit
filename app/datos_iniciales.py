"""Datos de ejemplo del catálogo: 4 categorías certificadas (RF-02) y 8 kits."""

import sqlite3

from app.database import transaccion

CATEGORIAS = (
    (
        "familiar",
        "Kit 72h Familiar",
        "Agua y comida para que tu hogar sea autosuficiente durante 72 horas.",
        1,
    ),
    (
        "medico",
        "Kit Médico / Trauma",
        "Botiquines certificados para heridas, quemaduras y primeros auxilios.",
        2,
    ),
    (
        "blackout",
        "Kit Blackout Energético",
        "Luz, radio y energía para resistir un apagón prolongado.",
        3,
    ),
    (
        "go-bag",
        "Mochila de Evacuación «Go Bag»",
        "Todo lo esencial en una mochila lista para salir en minutos.",
        4,
    ),
)

# Cada kit: (categoría, sku, nombre, descripción, céntimos, stock, litros,
#            raciones, peso kg, vida útil en meses, elementos)
# Cada elemento: (cantidad, nombre del artículo, es crítico)
KITS = (
    (
        "familiar",
        "FAM-72-B",
        "Kit 72h Familiar Básico (2 personas)",
        "Agua y raciones de larga duración para 2 personas durante 3 días.",
        8990,
        40,
        18,
        24,
        22.5,
        60,
        (
            (12, "Botella de agua de 1,5 L", True),
            (24, "Ración de 500 kcal", True),
            (1, "Bote de pastillas potabilizadoras", True),
            (1, "Abrelatas y cubiertos", False),
        ),
    ),
    (
        "familiar",
        "FAM-72-P",
        "Kit 72h Familiar Plus (4 personas)",
        "La opción más completa para familias: agua y comida para 4 personas.",
        16990,
        25,
        36,
        48,
        43.0,
        60,
        (
            (6, "Garrafa de agua de 6 L", True),
            (48, "Ración de 500 kcal", True),
            (2, "Bote de pastillas potabilizadoras", True),
            (1, "Hornillo de alcohol sólido", False),
            (4, "Bolsa estanca", False),
        ),
    ),
    (
        "medico",
        "MED-BOT",
        "Botiquín Familiar Certificado",
        "Botiquín EN 13485 para curas y primeros auxilios de todo el hogar.",
        4990,
        60,
        0,
        0,
        1.2,
        48,
        (
            (10, "Venda y gasa estéril", True),
            (1, "Antiséptico", True),
            (30, "Tirita variada", False),
            (2, "Manta térmica", True),
            (1, "Guía de primeros auxilios", False),
        ),
    ),
    (
        "medico",
        "MED-TRA",
        "Kit Trauma Avanzado",
        "Material para hemorragias y lesiones graves mientras llega la ayuda.",
        11900,
        12,
        0,
        0,
        1.8,
        48,
        (
            (1, "Torniquete", True),
            (2, "Vendaje israelí", True),
            (2, "Apósito hemostático", True),
            (1, "Tijeras de trauma", False),
            (4, "Par de guantes de nitrilo", False),
        ),
    ),
    (
        "blackout",
        "BLK-BAS",
        "Kit Blackout Básico",
        "Luz y comunicación sin red eléctrica.",
        5990,
        35,
        0,
        0,
        1.5,
        36,
        (
            (1, "Linterna de dinamo", True),
            (1, "Radio AM/FM a pilas y manivela", True),
            (8, "Pila AA o AAA", False),
            (6, "Vela con cerillas", False),
        ),
    ),
    (
        "blackout",
        "BLK-SOL",
        "Kit Blackout Solar",
        "Energía para móviles y luz durante días gracias al sol.",
        13900,
        4,
        0,
        0,
        2.1,
        60,
        (
            (1, "Batería solar de 20.000 mAh", True),
            (1, "Farol LED recargable", True),
            (2, "Cable USB-C y Lightning", False),
            (1, "Radio con carga solar", True),
        ),
    ),
    (
        "go-bag",
        "GOB-IND",
        "Mochila Go Bag Individual",
        "Mochila de 30 L lista para evacuar con lo imprescindible.",
        9900,
        30,
        3,
        6,
        6.5,
        48,
        (
            (2, "Botella de agua de 1,5 L", True),
            (6, "Ración de 500 kcal", True),
            (1, "Manta térmica", True),
            (1, "Linterna frontal", True),
            (1, "Silbato", False),
            (1, "Bolsa estanca para documentos", False),
        ),
    ),
    # --- Mejora HU-09: kits para necesidades especiales (1 persona, 3 días) ---
    (
        "familiar",
        "FAM-BEBE",
        "Kit Bebé 72h",
        "Lo imprescindible para un bebé durante 3 días sin tiendas.",
        3490,
        20,
        6,
        0,
        4.5,
        24,
        (
            (24, "Pañal", True),
            (1, "Lata de leche de fórmula de inicio", True),
            (4, "Botella de agua mineral de 1,5 L para biberones", True),
            (2, "Biberón con tetina", True),
            (1, "Paquete de toallitas húmedas", False),
            (1, "Crema para la zona del pañal", False),
        ),
    ),
    (
        "familiar",
        "FAM-MASC",
        "Kit Mascota 72h",
        "Comida y accesorios para un perro o gato durante 3 días.",
        2990,
        18,
        0,
        0,
        3.2,
        18,
        (
            (1, "Bolsa de pienso de 1,5 kg (perro o gato)", True),
            (1, "Cuenco plegable", True),
            (1, "Correa de emergencia", True),
            (20, "Bolsa para excrementos", False),
            (1, "Funda estanca para la cartilla veterinaria", False),
        ),
    ),
    (
        "familiar",
        "FAM-HIG",
        "Kit Higiene Íntima 72h",
        "Productos de higiene menstrual e íntima para un ciclo completo.",
        1990,
        30,
        0,
        0,
        0.8,
        36,
        (
            (20, "Compresa", True),
            (16, "Tampón", False),
            (1, "Paquete de toallitas íntimas", True),
            (1, "Gel higienizante sin agua", True),
            (10, "Bolsa opaca de desecho", False),
        ),
    ),
    (
        "go-bag",
        "GOB-INF",
        "Mochila Go Bag Infantil",
        "Mochila ligera para niños, con lo justo para que puedan llevarla.",
        6900,
        0,
        1,
        3,
        3.0,
        48,
        (
            (1, "Botella de agua de 1,5 L", True),
            (3, "Ración de 500 kcal", True),
            (1, "Manta térmica", True),
            (1, "Linterna", False),
            (1, "Tarjeta de identificación", True),
        ),
    ),
)


def cargar_datos_iniciales(conexion: sqlite3.Connection) -> None:
    """Inserta categorías, kits y sus elementos si la base de datos está vacía.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
    """
    if conexion.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]:
        return
    with transaccion(conexion):
        conexion.executemany(
            "INSERT INTO categorias (slug, nombre, descripcion, orden) "
            "VALUES (?, ?, ?, ?)",
            CATEGORIAS,
        )
        ids = {
            fila["slug"]: fila["id"]
            for fila in conexion.execute("SELECT id, slug FROM categorias")
        }
        for categoria, *datos, elementos in KITS:
            cursor = conexion.execute(
                """INSERT INTO kits (categoria_id, sku, nombre, descripcion,
                       precio_centimos, stock, litros_agua, raciones, peso_kg,
                       vida_util_meses)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (ids[categoria], *datos),
            )
            conexion.executemany(
                "INSERT INTO elementos_kit "
                "(kit_id, cantidad, nombre_articulo, es_critico) VALUES (?, ?, ?, ?)",
                [(cursor.lastrowid, *elemento) for elemento in elementos],
            )
