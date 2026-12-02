"""Tests del carrito (RF-03)."""
import pytest

from app.exceptions import (
    AlertaCatastrofeActivaError,
    CantidadInvalidaError,
    StockInsuficienteError,
)
from app.models import Recomendacion
from app.repositories import kit_repository
from app.services import carrito_service
from tests.conftest import id_por_sku


@pytest.fixture
def kit(conexion):
    return kit_repository.obtener_kit(conexion, id_por_sku(conexion, "MED-BOT"))


def test_anadir_dos_veces_suma_cantidades(kit):
    carrito = carrito_service.anadir({}, kit, 2)
    carrito = carrito_service.anadir(carrito, kit, 3)
    assert carrito == {kit.id: 5}


@pytest.mark.parametrize("cantidad", [0, -1, "abc", "", 51])
def test_cantidad_invalida_lanza_excepcion(kit, cantidad):
    with pytest.raises(CantidadInvalidaError):
        carrito_service.anadir({}, kit, cantidad)


def test_no_se_puede_anadir_mas_que_el_stock(kit):
    with pytest.raises(StockInsuficienteError) as error:
        carrito_service.anadir({kit.id: kit.disponible}, kit, 1)
    assert error.value.disponible == kit.disponible
    assert "Solo quedan" in error.value.mensaje_usuario


def test_actualizar_a_cero_elimina_la_linea(kit):
    assert carrito_service.actualizar({kit.id: 3}, kit, "0") == {}


def test_resumen_calcula_total_y_peso(conexion, kit):
    resumen = carrito_service.resumir({kit.id: 2}, {kit.id: kit})
    assert resumen.total_centimos == 2 * 4990
    assert resumen.unidades == 2
    assert resumen.peso_kg == 2.4


def test_recomendacion_con_stock_agotado_avisa(conexion):
    kits = kit_repository.obtener_kits_por_sku(conexion, ["GOB-INF", "MED-BOT"])
    recomendaciones = [Recomendacion("GOB-INF", 1, ""), Recomendacion("MED-BOT", 1, "")]
    carrito, avisos = carrito_service.anadir_recomendacion({}, recomendaciones, kits)
    assert carrito == {kits["MED-BOT"].id: 1}       # el agotado no entra
    assert len(avisos) == 1 and "Infantil" in avisos[0]


def test_sesion_ida_y_vuelta():
    assert carrito_service.desde_sesion(carrito_service.a_sesion({7: 2})) == {7: 2}


def test_alerta_roja_impide_anadir_kits_medicos(kit):
    with pytest.raises(AlertaCatastrofeActivaError):
        carrito_service.anadir({}, kit, 1, alerta_activa=True)


def test_recomendacion_en_alerta_salta_los_kits_medicos(conexion):
    kits = kit_repository.obtener_kits_por_sku(conexion, ["MED-BOT", "BLK-BAS"])
    recomendaciones = [Recomendacion("MED-BOT", 1, ""), Recomendacion("BLK-BAS", 1, "")]
    carrito, avisos = carrito_service.anadir_recomendacion(
        {}, recomendaciones, kits, alerta_activa=True
    )
    assert carrito == {kits["BLK-BAS"].id: 1}
    assert "Alerta Roja" in avisos[0]
