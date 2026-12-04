"""Tests de integración: la web completa vista desde un navegador simulado."""

import re
import sqlite3
from pathlib import Path

from tests.conftest import token_csrf


def test_portada_es_accesible(cliente):
    html = cliente.get("/").get_data(as_text=True)
    assert '<html lang="es"' in html
    assert 'href="#contenido"' in html  # saltar al contenido
    assert "Content-Security-Policy" in cliente.get("/").headers


def test_catalogo_muestra_las_4_categorias_y_filtra(cliente):
    html = cliente.get("/catalogo").get_data(as_text=True)
    assert html.count('class="producto"') == 11
    filtrado = cliente.get("/catalogo?categoria=medico").get_data(as_text=True)
    assert filtrado.count('class="producto"') == 2


def test_calculadora_muestra_resultado(cliente):
    html = cliente.get("/calculadora?adultos=2&ninos=2&dias=3").get_data(as_text=True)
    assert "36&nbsp;litros" in html
    assert "48&nbsp;raciones" in html
    assert "24.000 kcal" in html


def test_calculadora_con_error_no_rompe(cliente):
    respuesta = cliente.get("/calculadora?adultos=abc")
    assert respuesta.status_code == 200
    assert "Revisa los datos" in respuesta.get_data(as_text=True)


def test_post_sin_csrf_se_rechaza(cliente):
    assert cliente.post("/carrito/anadir", data={"kit_id": 1}).status_code == 400


def test_compra_completa_de_principio_a_fin(cliente, app):
    csrf = token_csrf(cliente)
    cliente.post("/carrito/recomendado", data={"csrf": csrf, "adultos": 2, "ninos": 2})
    assert "Tu carrito" in cliente.get("/carrito").get_data(as_text=True)

    respuesta = cliente.post(
        "/checkout",
        data={
            "csrf": csrf,
            "nombre": "Ana Ruiz",
            "email": "ana@correo.es",
            "telefono": "611222333",
            "direccion": "Calle Sol 5, 28001 Madrid",
            "acepta_privacidad": "si",
        },
    )
    assert respuesta.status_code == 302
    destino = respuesta.headers["Location"]
    codigo = re.search(r"/pedido/(RK-[0-9A-F]+)", destino).group(1)

    confirmacion = cliente.get(f"/pedido/{codigo}").get_data(as_text=True)
    assert "Pedido confirmado" in confirmacion
    assert 'http-equiv="refresh"' in confirmacion

    pdf = cliente.get(f"/pedido/{codigo}/guia.pdf")
    assert pdf.mimetype == "application/pdf"
    assert pdf.data.startswith(b"%PDF-1.4") and pdf.data.rstrip().endswith(b"%%EOF")

    ruta_log = Path(app.config["LOG_DIR"]) / "resceu_sistema.log"
    log = ruta_log.read_text(encoding="utf-8")
    assert f"Pedido {codigo} confirmado" in log
    assert "611222333" not in log  # RGPD: nada personal en el log


def test_checkout_con_errores_los_muestra_todos(cliente):
    csrf = token_csrf(cliente)
    cliente.post("/carrito/anadir", data={"csrf": csrf, "kit_id": 3, "cantidad": 1})
    respuesta = cliente.post("/checkout", data={"csrf": csrf, "email": "mal"})
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 422
    assert 'role="alert"' in html and 'aria-invalid="true"' in html


def test_pedido_ajeno_no_se_puede_ver(cliente):
    assert cliente.get("/pedido/RK-00000000").status_code == 404


def test_panel_exige_login(cliente):
    respuesta = cliente.get("/admin")
    assert respuesta.status_code == 302
    assert "/admin/login" in respuesta.headers["Location"]


def test_login_incorrecto(cliente):
    respuesta = cliente.post(
        "/admin/login",
        data={
            "csrf": token_csrf(cliente),
            "usuario": "admin",
            "password": "mala",
        },
    )
    assert respuesta.status_code == 401


def _csrf_de_sesion(cliente) -> str:
    with cliente.session_transaction() as sesion:
        return sesion["csrf"]


def test_alerta_roja_aparece_en_toda_la_web(cliente_admin):
    cliente_admin.post(
        "/admin/alerta",
        data={
            "csrf": _csrf_de_sesion(cliente_admin),
            "activar": "1",
            "zona": "Valencia",
        },
    )
    html = cliente_admin.get("/catalogo?categoria=medico").get_data(as_text=True)
    assert "Alerta Roja declarada: Valencia" in html
    assert "Reservado por Alerta Roja" in html
    assert "Venta a particulares suspendida" in html


def test_almacen_no_puede_activar_la_alerta(cliente_almacen):
    respuesta = cliente_almacen.post(
        "/admin/alerta",
        data={
            "csrf": _csrf_de_sesion(cliente_almacen),
            "activar": "1",
        },
    )
    assert respuesta.status_code == 302
    html = cliente_almacen.get("/catalogo").get_data(as_text=True)
    assert "Alerta Roja declarada" not in html


def test_almacen_ve_solo_el_boton_reponer(cliente_almacen):
    html = cliente_almacen.get("/admin").get_data(as_text=True)
    assert "Administrador de Almacén" in html
    assert "Reponer" in html and "Bloquear" not in html


def test_contraste_wcag_accesible(cliente):
    datos = {"csrf": token_csrf(cliente), "volver": "/"}
    cliente.post("/preferencias/contraste", data=datos)
    html = cliente.get("/").get_data(as_text=True)
    assert 'data-tema="alto-contraste"' in html
    assert 'aria-pressed="true"' in html


# --- Mejora HU-09 ----------------------------------------------------------
def test_calculadora_muestra_consejos_y_aviso_de_privacidad(cliente):
    url = "/calculadora?adultos=1&ancianos=1&equipo_medico_electrico=si"
    html = cliente.get(url).get_data(as_text=True)
    assert "No se guardan" in html
    assert "Consejos para tu hogar" in html
    assert "Kit Blackout Solar" in html


def test_datos_de_salud_no_se_guardan_en_la_base_de_datos(cliente, app):
    """RGPD art. 9: las necesidades especiales solo viven en la sesión."""
    csrf = token_csrf(cliente)
    cliente.post(
        "/carrito/recomendado",
        data={
            "csrf": csrf,
            "adultos": 2,
            "dias": 3,
            "medicacion_cronica": "si",
            "equipo_medico_electrico": "si",
        },
    )
    cliente.post(
        "/checkout",
        data={
            "csrf": csrf,
            "nombre": "Ana Ruiz",
            "email": "ana@correo.es",
            "telefono": "611222333",
            "direccion": "Calle Sol 5, 28001 Madrid",
            "acepta_privacidad": "si",
        },
    )
    with cliente.session_transaction() as sesion:
        assert sesion["especiales"]["medicacion_cronica"] is True
    conexion = sqlite3.connect(app.config["DATABASE"])
    volcado = "\n".join(conexion.iterdump()).lower()
    conexion.close()
    assert "medicacion" not in volcado and "equipo_medico" not in volcado


def test_guia_pdf_incluye_consejos_y_pagina_para_ninos(cliente):
    csrf = token_csrf(cliente)
    cliente.post(
        "/carrito/recomendado",
        data={
            "csrf": csrf,
            "adultos": 1,
            "ninos": 1,
            "dias": 3,
            "dieta_especial": "si",
        },
    )
    respuesta = cliente.post(
        "/checkout",
        data={
            "csrf": csrf,
            "nombre": "Ana Ruiz",
            "email": "ana@correo.es",
            "telefono": "611222333",
            "direccion": "Calle Sol 5, 28001 Madrid",
            "acepta_privacidad": "si",
        },
    )
    destino = respuesta.headers["Location"]
    codigo = re.search(r"/pedido/(RK-[0-9A-F]+)", destino).group(1)
    pdf = cliente.get(f"/pedido/{codigo}/guia.pdf").data
    assert b"Consejos para vuestro hogar" in pdf
    assert b"Dieta especial" in pdf
    assert b"Nuestro plan de emergencia" in pdf


def test_texto_grande_se_recuerda(cliente):
    datos = {"csrf": token_csrf(cliente), "volver": "/"}
    cliente.post("/preferencias/texto", data=datos)
    html = cliente.get("/").get_data(as_text=True)
    assert 'data-texto="grande"' in html


# --- UD4: heurísticas de Nielsen ------------------------------------------
def _comprar(cliente, csrf, token):
    return cliente.post(
        "/checkout",
        data={
            "csrf": csrf,
            "token_envio": token,
            "nombre": "Ana Ruiz",
            "email": "ana@correo.es",
            "telefono": "611222333",
            "direccion": "Calle Sol 5, 28001 Madrid",
            "acepta_privacidad": "si",
        },
    )


def test_doble_clic_en_confirmar_no_duplica_el_pedido(cliente, app):
    """UD4 9.1: el mismo formulario enviado dos veces crea un solo pedido."""
    csrf = token_csrf(cliente)
    cliente.post("/carrito/anadir", data={"csrf": csrf, "kit_id": 3, "cantidad": 2})
    html = cliente.get("/checkout").get_data(as_text=True)
    token = re.search(r'name="token_envio" value="([^"]+)"', html).group(1)
    primera = _comprar(cliente, csrf, token)
    # El navegador impaciente reenvía el mismo formulario con el carrito antiguo.
    with cliente.session_transaction() as sesion:
        sesion["carrito"] = {"3": 2}
    segunda = _comprar(cliente, csrf, token)
    assert primera.headers["Location"] == segunda.headers["Location"]
    conexion = sqlite3.connect(app.config["DATABASE"])
    pedidos = conexion.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
    stock = conexion.execute("SELECT stock FROM kits WHERE id = 3").fetchone()[0]
    conexion.close()
    assert pedidos == 1
    assert stock == 60 - 2  # el stock solo se descuenta una vez


def test_checkout_ofrece_salida_y_valida_al_salir_del_campo(cliente):
    csrf = token_csrf(cliente)
    cliente.post("/carrito/anadir", data={"csrf": csrf, "kit_id": 3, "cantidad": 1})
    html = cliente.get("/checkout").get_data(as_text=True)
    assert "Cancelar y volver al catálogo" in html
    assert "data-validar" in html and "data-procesando" in html


def test_hogar_sin_adulto_responsable_muestra_error(cliente):
    html = cliente.get("/calculadora?adultos=0&ninos=2").get_data(as_text=True)
    assert "adulto o una persona mayor responsable" in html


def test_menos_de_3_dias_muestra_aviso_de_la_ue(cliente):
    html = cliente.get("/calculadora?adultos=1&dias=2").get_data(as_text=True)
    assert "recomienda prepararse para al menos 3 días" in html


def test_pagina_de_ayuda(cliente):
    html = cliente.get("/ayuda").get_data(as_text=True)
    assert "primeras 72 horas" in html
    assert 'href="/ayuda"' in cliente.get("/").get_data(as_text=True)


def test_kit_sin_stock_dice_agotado_y_no_quedan_0(cliente):
    """La mochila infantil empieza sin stock: no debe decir "quedan 0"."""
    html = cliente.get("/calculadora?adultos=2&ninos=1").get_data(as_text=True)
    assert "Agotado ahora mismo" in html
    assert "Solo quedan 0" not in html
