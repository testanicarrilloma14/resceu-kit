"""Pruebas del presentador de escritorio (sin abrir ventanas)."""

from escritorio.presentador import calcular_desde_formulario


def test_mismo_resultado_que_la_web():
    """Gherkin del docente: 4 personas, 3 días -> 36 litros y 24.000 kcal."""
    r = calcular_desde_formulario({"adultos": "4", "dias": "3"})
    assert r.correcto
    assert "36 litros" in r.agua
    assert "24.000 kcal" in r.comida
    assert r.aviso == ""


def test_texto_no_numerico_da_error_claro():
    r = calcular_desde_formulario({"adultos": "dos"})
    assert not r.correcto
    assert r.error


def test_sin_adulto_responsable_da_error():
    r = calcular_desde_formulario({"adultos": "0", "ninos": "2"})
    assert "adulto o una persona mayor" in r.error


def test_menos_de_3_dias_avisa():
    r = calcular_desde_formulario({"adultos": "1", "dias": "2"})
    assert "72 horas" in r.aviso
    assert r.kits
