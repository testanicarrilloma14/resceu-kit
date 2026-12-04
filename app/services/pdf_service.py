"""Generador mínimo de PDF con la librería estándar (para RF-05).

Un PDF es un archivo de texto con una estructura fija:

* una lista de "objetos" numerados (catálogo, páginas, fuentes, contenido);
* una tabla final (``xref``) que indica en qué byte empieza cada objeto.

Usamos las fuentes Helvetica que todo lector de PDF trae de serie, con la
codificación WinAnsi (cp1252), que incluye tildes, la ñ y el símbolo €.
"""

import textwrap

ANCHO_PAGINA, ALTO_PAGINA = 595, 842  # A4 en puntos
MARGEN = 56
PRIMER_OBJETO_PAGINA = 5  # 1 catálogo, 2 páginas, 3-4 fuentes
Y_INICIAL = ALTO_PAGINA - MARGEN

# estilo: (fuente, tamaño, interlineado, espacio antes, caracteres por línea)
ESTILOS = {
    "titulo": ("F2", 20, 26, 0, 48),
    "subtitulo": ("F2", 13, 18, 12, 70),
    "texto": ("F1", 10.5, 15, 0, 92),
    "casilla": ("F1", 10.5, 15, 0, 86),
    "nota": ("F1", 9, 13, 4, 105),
}


def _escapar(texto: str) -> bytes:
    """Escapa los caracteres especiales de PDF y codifica en cp1252."""
    texto = texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return texto.encode("cp1252", errors="replace")


def _paginar(bloques: list[tuple[str, str]]) -> list[list[tuple[str, int, str]]]:
    """Reparte los bloques en páginas y líneas, partiendo los textos largos.

    Returns:
        Lista de páginas; cada página es una lista de (estilo, y, texto).
    """
    paginas, actual, y = [], [], Y_INICIAL
    for estilo, texto in bloques:
        if estilo == "salto":  # empezar una página nueva
            if actual:
                paginas.append(actual)
            actual, y = [], Y_INICIAL
            continue
        _fuente, _tam, interlineado, antes, ancho = ESTILOS[estilo]
        prefijo = "[  ]  " if estilo == "casilla" else ""
        lineas = textwrap.wrap(texto, ancho) or [""]
        y -= antes
        for numero, linea in enumerate(lineas):
            if y < MARGEN:
                paginas.append(actual)
                actual, y = [], Y_INICIAL
            sangria = prefijo if numero == 0 else " " * len(prefijo)
            actual.append((estilo, y, sangria + linea))
            y -= interlineado
    paginas.append(actual)
    return paginas


def _contenido_pagina(
    lineas: list[tuple[str, int, str]], numero: int, total: int
) -> bytes:
    """Construye las instrucciones de dibujo de una página."""
    partes = []
    for estilo, y, texto in lineas:
        fuente, tamano = ESTILOS[estilo][0], ESTILOS[estilo][1]
        partes.append(
            b"BT /%s %s Tf %d %d Td ("
            % (fuente.encode(), str(tamano).encode(), MARGEN, y)
            + _escapar(texto)
            + b") Tj ET"
        )
    pie = f"rescEU-Kit · Guía de resiliencia familiar · Página {numero} de {total}"
    partes.append(b"BT /F1 8 Tf %d 30 Td (" % MARGEN + _escapar(pie) + b") Tj ET")
    return b"\n".join(partes)


def generar_pdf(bloques: list[tuple[str, str]], titulo: str) -> bytes:
    """Genera un PDF A4 a partir de una lista de bloques ``(estilo, texto)``.

    Estilos disponibles: titulo, subtitulo, texto, casilla, nota y salto
    (este último fuerza una página nueva).

    Args:
        bloques: Lista de pares (estilo, texto).
        titulo: Título del documento (metadatos del PDF).

    Returns:
        bytes: El archivo PDF completo.
    """
    paginas = _paginar(bloques)
    total = len(paginas)
    primer_objeto_pagina = PRIMER_OBJETO_PAGINA
    objetos: list[bytes] = [
        b"<< /Type /Catalog /Pages 2 0 R /Lang (es-ES) >>",
        b"",  # el objeto 2 (Pages) se rellena cuando sabemos los ids de página
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold "
        b"/Encoding /WinAnsiEncoding >>",
    ]
    ids_paginas = []
    for indice, lineas in enumerate(paginas, start=1):
        id_pagina = primer_objeto_pagina + 2 * (indice - 1)
        ids_paginas.append(id_pagina)
        contenido = _contenido_pagina(lineas, indice, total)
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] "
            b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents %d 0 R >>"
            % (ANCHO_PAGINA, ALTO_PAGINA, id_pagina + 1)
        )
        objetos.append(
            b"<< /Length %d >>\nstream\n" % len(contenido) + contenido + b"\nendstream"
        )
    hijos = b" ".join(b"%d 0 R" % i for i in ids_paginas)
    objetos[1] = b"<< /Type /Pages /Kids [%s] /Count %d >>" % (hijos, total)
    objetos.append(b"<< /Title (" + _escapar(titulo) + b") /Producer (rescEU-Kit) >>")
    id_info = len(objetos)

    salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    posiciones = []
    for numero, cuerpo in enumerate(objetos, start=1):
        posiciones.append(len(salida))
        salida += b"%d 0 obj\n" % numero + cuerpo + b"\nendobj\n"
    inicio_xref = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for posicion in posiciones:
        salida += b"%010d 00000 n \n" % posicion
    salida += (
        b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objetos) + 1, id_info, inicio_xref)
    )
    return bytes(salida)
