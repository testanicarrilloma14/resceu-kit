"""Tests del generador de la guía en PDF (RF-05)."""
from datetime import date

from app.models import Hogar
from app.services import guia_service
from app.services.pdf_service import generar_pdf

PEDIDO = {"codigo": "RK-TEST0001", "creado_en": "2026-11-30T19:00:00+00:00",
          "total_centimos": 16990}
LINEAS = [{"cantidad": 1, "nombre": "Kit 72h Familiar Plus (4 personas)"}]


def test_pdf_tiene_estructura_valida():
    bloques = [("titulo", "Hola (prueba)"), ("texto", "Línea con ñ y €")]
    pdf = generar_pdf(bloques, "Prueba")
    assert pdf.startswith(b"%PDF-1.4")
    assert b"/WinAnsiEncoding" in pdf
    assert b"Hola \\(prueba\\)" in pdf                     # paréntesis escapados
    assert "ñ".encode("cp1252") in pdf
    inicio_xref = int(pdf.rsplit(b"startxref\n", 1)[1].split(b"\n")[0])
    assert pdf[inicio_xref:].startswith(b"xref")             # la tabla apunta bien


def test_texto_largo_genera_varias_paginas():
    bloques = [("texto", f"Línea número {n}") for n in range(120)]
    pdf = generar_pdf(bloques, "Largo")
    assert pdf.count(b"/Type /Page ") == 3


def test_guia_personalizada_con_bebes_y_mascotas():
    hogar = Hogar(adultos=2, bebes=1, mascotas=1)
    pdf = guia_service.construir_guia(PEDIDO, LINEAS, hogar, hoy=date(2026, 11, 30))
    assert b"RK-TEST0001" in pdf
    assert "Pañales".encode("cp1252") in pdf
    assert b"transport" in pdf                               # casilla de mascotas
    assert b"29/05/2027" in pdf                              # revisión a los 6 meses


def test_descripcion_del_hogar_en_singular_y_plural():
    texto = guia_service.describir_hogar(Hogar(adultos=2, ninos=1, mascotas=1))
    assert texto == "2 adultos, 1 niño y 1 mascota"



def test_salto_fuerza_una_pagina_nueva():
    bloques = [("texto", "Hoja 1"), ("salto", ""), ("texto", "Hoja 2")]
    pdf = generar_pdf(bloques, "Saltos")
    assert pdf.count(b"/Type /Page ") == 2
