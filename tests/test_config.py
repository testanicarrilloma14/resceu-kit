"""Pruebas de la configuración: claves obligatorias y lectura del .env (UD6)."""

import pytest

from app import config
from app.exceptions import ConfiguracionError
from app.services.cifrado_service import Cifrador


@pytest.fixture
def entorno_limpio(monkeypatch, tmp_path):
    """Entorno sin claves y con una carpeta de proyecto vacía (sin .env)."""
    for nombre in ("SECRET_KEY", "CLAVE_CIFRADO", "LIMITE_ALERTA"):
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setattr(config, "RAIZ_PROYECTO", tmp_path)
    return tmp_path


def test_sin_claves_secretas_lanza_error_de_configuracion(entorno_limpio):
    with pytest.raises(ConfiguracionError, match="SECRET_KEY, CLAVE_CIFRADO"):
        config.obtener_config()


def test_el_error_explica_como_solucionarlo(entorno_limpio):
    with pytest.raises(ConfiguracionError, match="generar_env.py"):
        config.obtener_config()


def test_lee_el_env_ignorando_comentarios_y_comillas(entorno_limpio, monkeypatch):
    (entorno_limpio / ".env").write_text(
        "# comentario\n\nSECRET_KEY='clave-web'\nCLAVE_CIFRADO=\"" + "a" * 64 + '"\n',
        encoding="utf-8",
    )
    ajustes = config.obtener_config()
    assert ajustes["SECRET_KEY"] == "clave-web"
    assert ajustes["LIMITE_ALERTA"] == config.LIMITE_ALERTA_POR_DEFECTO


def test_el_sistema_tiene_prioridad_sobre_el_env(entorno_limpio, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "del-sistema")
    monkeypatch.setenv("CLAVE_CIFRADO", "b" * 64)
    (entorno_limpio / ".env").write_text("SECRET_KEY=del-archivo\n", encoding="utf-8")
    assert config.obtener_config()["SECRET_KEY"] == "del-sistema"


def test_clave_de_cifrado_demasiado_corta_se_rechaza():
    """Caso límite: 31 bytes (62 caracteres hex) es uno menos del mínimo."""
    with pytest.raises(ConfiguracionError):
        Cifrador("a" * 62)


def test_clave_de_cifrado_que_no_es_hexadecimal_se_rechaza():
    with pytest.raises(ConfiguracionError, match="hexadecimal"):
        Cifrador("esto-no-es-hexadecimal" * 4)


def test_clave_de_32_bytes_justos_se_acepta():
    """Caso límite superior: exactamente el mínimo permitido."""
    assert Cifrador("a" * 64).descifrar(Cifrador("a" * 64).cifrar("ok")) == "ok"
