"""Tests del modelo de dominio y del cálculo de importes (UD5)."""

import pytest

from app.models import CategoriaKit
from app.services import precios
from tests.conftest import crear_kit


def test_kit_valido_tiene_stock(kit_familiar_valido):
    assert kit_familiar_valido.tiene_stock(10)
    assert not kit_familiar_valido.tiene_stock(11)
    assert not kit_familiar_valido.tiene_stock(0)


def test_kit_sin_stock_no_tiene_stock(kit_sin_stock):
    assert not kit_sin_stock.tiene_stock(1)
    assert kit_sin_stock.estado_stock() == "agotado"


@pytest.mark.parametrize(
    "cambios, mensaje",
    [
        ({"precio_centimos": 0}, "precio"),
        ({"stock": -1}, "negativo"),
        ({"stock": 5, "stock_bloqueado": 6}, "bloqueado"),
    ],
)
def test_kit_imposible_lanza_value_error(cambios, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        crear_kit(**cambios)


def test_kits_medicos_son_prioritarios_en_alerta(kit_sin_stock, kit_familiar_valido):
    assert kit_sin_stock.categoria is CategoriaKit.MEDICO
    assert kit_sin_stock.es_prioritario
    assert not kit_familiar_valido.es_prioritario
    assert kit_sin_stock.estado_stock(alerta_activa=True) == "alerta"


def test_totales_sin_descuento_desglosa_iva():
    totales = precios.calcular_totales(12100)
    assert totales.descuento == 0
    assert totales.total == 12100
    assert totales.base_imponible == 10000
    assert totales.iva == 2100


def test_compra_aplica_descuento_familia_numerosa():
    normal = precios.calcular_totales(10000)
    bonificado = precios.calcular_totales(10000, familia_numerosa=True)
    assert bonificado.descuento == 1500
    assert bonificado.total == 8500 < normal.total


def test_subtotal_negativo_lanza_value_error():
    with pytest.raises(ValueError):
        precios.calcular_totales(-1)


def test_redondeo_comercial_del_medio_centimo():
    assert precios.dividir_redondeando(13485, 10) == 1349  # 1348,5 -> 1349
    assert precios.dividir_redondeando(13484, 10) == 1348
