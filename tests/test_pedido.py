"""Tests del checkout ACID (RF-03, RNF-03) y del cifrado (RNF-04)."""

from dataclasses import replace

import pytest

from app.exceptions import (
    AlertaCatastrofeActivaError,
    CarritoVacioError,
    DatosContactoInvalidosError,
    LimiteAlertaExcedidoError,
    StockInsuficienteError,
)
from app.models import DatosEnvio
from app.services import pedido_service
from tests.conftest import id_por_sku, stock


def leer_pedido(conexion, codigo: str):
    """Ayuda: lee la fila del pedido por su código."""
    return conexion.execute(
        "SELECT * FROM pedidos WHERE codigo = ?", (codigo,)
    ).fetchone()


def test_pedido_descuenta_stock_y_guarda_lineas(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "FAM-72-P")
    antes, _ = stock(conexion, kit_id)
    codigo = pedido_service.confirmar_pedido(
        conexion, {kit_id: 2}, datos_envio, hogar, cifrador
    )
    assert codigo.startswith("RK-")
    assert stock(conexion, kit_id)[0] == antes - 2
    pedido = leer_pedido(conexion, codigo)
    assert pedido["total_centimos"] == 2 * 16990
    assert pedido["referencia_pago"].startswith("SIM-")
    assert pedido["adultos"] == 2 and pedido["ninos"] == 2


def test_rechazo_pedido_sin_stock(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "BLK-SOL")  # solo hay 4
    with pytest.raises(StockInsuficienteError):
        pedido_service.confirmar_pedido(
            conexion, {kit_id: 5}, datos_envio, hogar, cifrador
        )
    assert stock(conexion, kit_id) == (4, 0)
    assert conexion.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0] == 0


def test_atomicidad_si_falla_la_segunda_linea_no_se_descuenta_la_primera(
    conexion, cifrador, datos_envio, hogar
):
    primero = id_por_sku(conexion, "MED-BOT")
    segundo = id_por_sku(conexion, "BLK-SOL")
    stock_primero = stock(conexion, primero)
    with pytest.raises(StockInsuficienteError):
        pedido_service.confirmar_pedido(
            conexion, {primero: 3, segundo: 99}, datos_envio, hogar, cifrador
        )
    assert stock(conexion, primero) == stock_primero  # ROLLBACK


def test_no_se_vende_el_stock_bloqueado(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "BLK-SOL")
    conexion.execute("UPDATE kits SET stock_bloqueado = 4 WHERE id = ?", (kit_id,))
    with pytest.raises(StockInsuficienteError):
        pedido_service.confirmar_pedido(
            conexion, {kit_id: 1}, datos_envio, hogar, cifrador
        )


def test_carrito_vacio(conexion, cifrador, datos_envio, hogar):
    with pytest.raises(CarritoVacioError):
        pedido_service.confirmar_pedido(conexion, {}, datos_envio, hogar, cifrador)


def test_datos_envio_invalidos_devuelve_todos_los_errores():
    datos = DatosEnvio(
        nombre="",
        email="no-es-email",
        telefono="12",
        direccion="corta",
        acepta_privacidad=False,
    )
    with pytest.raises(DatosContactoInvalidosError) as error:
        pedido_service.validar_datos_envio(datos)
    assert set(error.value.errores) == {
        "nombre",
        "email",
        "telefono",
        "direccion",
        "acepta_privacidad",
    }


def test_alerta_roja_bloquea_venta_de_kits_medicos(
    conexion, cifrador, datos_envio, hogar
):
    kit_id = id_por_sku(conexion, "MED-BOT")
    with pytest.raises(AlertaCatastrofeActivaError):
        pedido_service.confirmar_pedido(
            conexion, {kit_id: 1}, datos_envio, hogar, cifrador, alerta_activa=True
        )
    assert stock(conexion, kit_id) == (60, 0)


def test_alerta_roja_limita_unidades_por_hogar(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "BLK-BAS")
    with pytest.raises(LimiteAlertaExcedidoError):
        pedido_service.confirmar_pedido(
            conexion,
            {kit_id: 3},
            datos_envio,
            hogar,
            cifrador,
            alerta_activa=True,
            limite_alerta=2,
        )


def test_pedido_con_descuento_familia_numerosa(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "FAM-72-B")  # 89,90 €
    datos = replace(datos_envio, familia_numerosa=True)
    codigo = pedido_service.confirmar_pedido(
        conexion, {kit_id: 1}, datos, hogar, cifrador
    )
    pedido = leer_pedido(conexion, codigo)
    assert pedido["subtotal_centimos"] == 8990
    assert pedido["descuento_centimos"] == 1349  # 15 % redondeado
    assert pedido["total_centimos"] == 8990 - 1349


def test_datos_personales_se_guardan_cifrados(conexion, cifrador, datos_envio, hogar):
    kit_id = id_por_sku(conexion, "MED-BOT")
    codigo = pedido_service.confirmar_pedido(
        conexion, {kit_id: 1}, datos_envio, hogar, cifrador
    )
    fila = leer_pedido(conexion, codigo)
    assert "600 123 456" not in fila["telefono_cifrado"]
    assert "Mayor" not in fila["direccion_cifrada"]
    assert cifrador.descifrar(fila["telefono_cifrado"]) == "600 123 456"


def test_checkout_rechazado_queda_en_el_log(
    conexion, cifrador, datos_envio, hogar, caplog
):
    """UD7: un error de negocio se registra como WARNING y sin datos personales."""
    kit_id = id_por_sku(conexion, "BLK-SOL")
    with caplog.at_level("WARNING", logger="app"):
        with pytest.raises(StockInsuficienteError):
            pedido_service.confirmar_pedido(
                conexion, {kit_id: 50}, datos_envio, hogar, cifrador
            )
    avisos = [r for r in caplog.records if r.levelname == "WARNING"]
    assert avisos and "Stock insuficiente" in avisos[0].getMessage()
    assert "600 123 456" not in caplog.text


def test_envio_simultaneo_lo_frena_la_base_de_datos(
    conexion, cifrador, datos_envio, hogar, monkeypatch
):
    """Dos clics a la vez: la comprobación previa no ve el primer pedido,
    pero la restricción UNIQUE de token_envio rechaza el segundo y el
    ROLLBACK devuelve el stock."""
    from app.exceptions import PedidoDuplicadoError
    from app.repositories import pedido_repository

    kit_id = id_por_sku(conexion, "MED-BOT")
    pedido_service.confirmar_pedido(
        conexion, {kit_id: 1}, datos_envio, hogar, cifrador, token_envio="abc"
    )
    stock_tras_primero = stock(conexion, kit_id)
    real = pedido_repository.buscar_codigo_por_token
    llamadas = []

    def precheck_ciego(con, token):
        llamadas.append(token)
        return None if len(llamadas) == 1 else real(con, token)

    monkeypatch.setattr(pedido_repository, "buscar_codigo_por_token", precheck_ciego)
    with pytest.raises(PedidoDuplicadoError):
        pedido_service.confirmar_pedido(
            conexion, {kit_id: 1}, datos_envio, hogar, cifrador, token_envio="abc"
        )
    assert stock(conexion, kit_id) == stock_tras_primero
    assert conexion.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0] == 1
