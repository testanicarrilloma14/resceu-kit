"""Tests de la calculadora de necesidades (RF-01, HU-01)."""
import pytest

from app.exceptions import DatosHogarInvalidosError
from app.models import Hogar
from app.services import calculadora


def test_calculo_raciones_familia_4():
    """Gherkin oficial HU-01: 4 personas y 3 días -> 36 L y 24.000 kcal."""
    necesidades = calculadora.calcular_necesidades(Hogar(adultos=2, ninos=2), dias=3)
    assert necesidades.litros_agua == 36
    assert necesidades.kcal_totales == 24000
    assert necesidades.raciones == 48


def test_todas_las_edades_cuentan_2000_kcal():
    """Ejemplo de la presentación: 2 adultos, 1 niño y 1 mayor = 24.000 kcal."""
    hogar = Hogar(adultos=2, ninos=1, ancianos=1)
    necesidades = calculadora.calcular_necesidades(hogar)
    assert necesidades.kcal_totales == 24000


def test_dias_de_autonomia_personalizados():
    necesidades = calculadora.calcular_necesidades(Hogar(adultos=1), dias=7)
    assert necesidades.litros_agua == 21
    assert necesidades.kcal_totales == 14000


def test_las_mascotas_suman_agua_pero_no_comida():
    necesidades = calculadora.calcular_necesidades(Hogar(adultos=1, mascotas=2))
    assert necesidades.litros_agua == 9 + 2 * 1 * 3
    assert necesidades.kcal_totales == 6000


@pytest.mark.parametrize("hogar_invalido", [
    Hogar(),                       # nadie en casa
    Hogar(adultos=-1),             # negativo
    Hogar(adultos=21),             # por encima del máximo
    Hogar(adultos=0, mascotas=3),  # solo mascotas
])
def test_hogar_invalido_lanza_excepcion(hogar_invalido):
    with pytest.raises(DatosHogarInvalidosError):
        calculadora.calcular_necesidades(hogar_invalido)


@pytest.mark.parametrize("dias", [0, -3, 15])
def test_dias_fuera_de_rango_lanza_excepcion(dias):
    with pytest.raises(DatosHogarInvalidosError):
        calculadora.calcular_necesidades(Hogar(adultos=1), dias=dias)


def test_formulario_con_texto_lanza_excepcion():
    with pytest.raises(DatosHogarInvalidosError):
        calculadora.leer_formulario({"adultos": "dos"})


def test_formulario_vacio_usa_valores_por_defecto():
    hogar, dias = calculadora.leer_formulario({"adultos": "3", "ninos": ""})
    assert hogar == Hogar(adultos=3)
    assert dias == 3


def test_recomendacion_familia_4_usa_un_kit_plus():
    hogar = Hogar(adultos=2, ninos=2)
    recomendaciones = calculadora.recomendar_kits(
        hogar, calculadora.calcular_necesidades(hogar)
    )
    por_sku = {r.sku: r.cantidad for r in recomendaciones}
    assert por_sku == {
        calculadora.SKU_FAMILIAR_PLUS: 1,
        calculadora.SKU_BOTIQUIN: 1,
        calculadora.SKU_BLACKOUT: 1,
    }


def test_un_botiquin_por_cada_4_personas():
    hogar = Hogar(adultos=3, ninos=2)
    recomendaciones = calculadora.recomendar_kits(
        hogar, calculadora.calcular_necesidades(hogar)
    )
    assert {r.sku: r.cantidad for r in recomendaciones}[calculadora.SKU_BOTIQUIN] == 2


def test_recomendacion_cubre_siempre_las_necesidades():
    """Para cualquier hogar y días, el agua y las raciones recomendadas bastan."""
    for personas in range(1, 9):
        for dias in (1, 3, 7, 14):
            hogar = Hogar(adultos=personas)
            necesidades = calculadora.calcular_necesidades(hogar, dias)
            por_sku = {
                r.sku: r.cantidad
                for r in calculadora.recomendar_kits(hogar, necesidades)
            }
            basicos = por_sku.get(calculadora.SKU_FAMILIAR_BASICO, 0)
            plus = por_sku.get(calculadora.SKU_FAMILIAR_PLUS, 0)
            assert basicos * 18 + plus * 36 >= necesidades.litros_agua
            assert basicos * 24 + plus * 48 >= necesidades.raciones
