"""Tests de cifrado, contraseñas y del bloqueo de Protección Civil (RF-04)."""
import secrets

import pytest

from app.exceptions import (
    AutenticacionError,
    BloqueoInvalidoError,
    CifradoError,
    PermisoDenegadoError,
)
from app.services import almacen_service
from app.services import proteccion_civil_service as pc
from app.services import seguridad
from app.services.cifrado_service import Cifrador
from tests.conftest import id_por_sku, stock


def test_cifrar_y_descifrar_con_tildes(cifrador):
    texto = "Avenida de la Constitución 12, 3º B · Móstoles"
    token = cifrador.cifrar(texto)
    assert texto not in token
    assert cifrador.descifrar(token) == texto


def test_mismo_texto_da_cifrados_distintos(cifrador):
    assert cifrador.cifrar("600123456") != cifrador.cifrar("600123456")


def test_dato_alterado_se_detecta(cifrador):
    token = cifrador.cifrar("600123456")
    alterado = token[:-6] + ("AAAAAA" if not token.endswith("AAAAAA") else "BBBBBB")
    with pytest.raises(CifradoError):
        cifrador.descifrar(alterado)


def test_otra_clave_no_puede_descifrar(cifrador):
    token = cifrador.cifrar("secreto")
    with pytest.raises(CifradoError):
        Cifrador(secrets.token_hex(32)).descifrar(token)


def test_password_correcta_e_incorrecta():
    guardado = seguridad.generar_hash_password("clave-larga-123", iteraciones=1000)
    assert seguridad.verificar_password("clave-larga-123", guardado)
    assert not seguridad.verificar_password("otra-clave", guardado)


def test_autenticar_usuario_inexistente(conexion):
    with pytest.raises(AutenticacionError):
        seguridad.autenticar(conexion, "nadie", "loquesea")


def test_bloquear_liberar_y_despachar(conexion):
    kit_id = id_por_sku(conexion, "FAM-72-B")             # stock 40
    pc.bloquear(conexion, kit_id, 10, "admin")
    assert stock(conexion, kit_id) == (40, 10)
    pc.liberar(conexion, kit_id, 4, "admin")
    assert stock(conexion, kit_id) == (40, 6)
    pc.despachar(conexion, kit_id, 6, "admin")
    assert stock(conexion, kit_id) == (34, 0)
    filas = conexion.execute("SELECT accion FROM auditoria ORDER BY id")
    acciones = [fila["accion"] for fila in filas]
    assert acciones == ["BLOQUEO", "LIBERACION", "ENVIO_EMERGENCIA"]


def test_no_se_puede_bloquear_mas_que_el_stock_libre(conexion):
    kit_id = id_por_sku(conexion, "BLK-SOL")             # stock 4
    with pytest.raises(BloqueoInvalidoError):
        pc.bloquear(conexion, kit_id, 5, "admin")
    assert stock(conexion, kit_id) == (4, 0)
    assert conexion.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 0


def test_no_se_puede_liberar_lo_que_no_esta_bloqueado(conexion):
    with pytest.raises(BloqueoInvalidoError):
        pc.liberar(conexion, id_por_sku(conexion, "MED-BOT"), 1, "admin")


def test_activar_y_desactivar_alerta(conexion):
    pc.cambiar_alerta(conexion, True, "Valencia", "admin")
    assert pc.alerta_activa(conexion) and pc.zona_alerta(conexion) == "Valencia"
    pc.cambiar_alerta(conexion, False, "", "admin")
    assert not pc.alerta_activa(conexion)


def test_crear_usuario_y_autenticar_devuelve_rol(conexion):
    clave = "clave-muy-larga"
    seguridad.crear_administrador(conexion, "ana", clave, seguridad.ROL_ALMACEN)
    assert seguridad.autenticar(conexion, "ana", clave) == ("ana", "almacen")


def test_rol_sin_permiso_lanza_excepcion():
    with pytest.raises(PermisoDenegadoError):
        seguridad.comprobar_rol(seguridad.ROL_ALMACEN, seguridad.ROL_COORDINADOR)


def test_almacen_repone_stock_y_queda_auditado(conexion):
    kit_id = id_por_sku(conexion, "GOB-INF")              # agotado
    almacen_service.reponer(conexion, kit_id, 15, "almacen")
    assert stock(conexion, kit_id) == (15, 0)
    fila = conexion.execute("SELECT accion, usuario FROM auditoria").fetchone()
    assert tuple(fila) == ("REPOSICION", "almacen")
