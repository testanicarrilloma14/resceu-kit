"""Contraseñas de administrador y protección CSRF, con la librería estándar."""

import hashlib
import hmac
import logging
import secrets
import sqlite3

from app.exceptions import AutenticacionError, PermisoDenegadoError
from app.repositories import admin_repository

logger = logging.getLogger(__name__)

ITERACIONES_PBKDF2 = 200_000
ROL_COORDINADOR = "coordinador_pc"  # Coordinador de Protección Civil
ROL_ALMACEN = "almacen"  # Administrador de Almacén
NOMBRES_ROL = {
    ROL_COORDINADOR: "Coordinador de Protección Civil",
    ROL_ALMACEN: "Administrador de Almacén",
}
LONGITUD_MINIMA_PASSWORD = 10
BYTES_SAL = 16  # sal aleatoria de cada contraseña
BYTES_TOKEN_CSRF = 32  # token contra falsificación de formularios


def generar_hash_password(password: str, iteraciones: int = ITERACIONES_PBKDF2) -> str:
    """Convierte una contraseña en un hash seguro para guardarlo.

    PBKDF2 repite el cálculo miles de veces a propósito: así probar millones
    de contraseñas por fuerza bruta resulta muy lento. La "sal" aleatoria
    hace que dos contraseñas iguales den hashes distintos.

    Formato guardado: ``pbkdf2_sha256$iteraciones$sal$hash``.

    Args:
        password: Contraseña en texto plano (nunca se guarda así).
        iteraciones: Repeticiones de PBKDF2 (más = más lento para un atacante).

    Returns:
        str: Hash con el formato pbkdf2_sha256$iteraciones$sal$hash.
    """
    sal = secrets.token_hex(BYTES_SAL)
    derivada = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), sal.encode(), iteraciones
    )
    return f"pbkdf2_sha256${iteraciones}${sal}${derivada.hex()}"


def verificar_password(password: str, hash_guardado: str) -> bool:
    """Comprueba una contraseña contra su hash en tiempo constante.

    Args:
        password: Contraseña en texto plano (nunca se guarda así).
        hash_guardado: Hash guardado en la base de datos.

    Returns:
        bool: True si la contraseña es correcta.
    """
    try:
        algoritmo, iteraciones, sal, esperado = hash_guardado.split("$")
    except ValueError:
        return False
    if algoritmo != "pbkdf2_sha256":
        return False
    derivada = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), sal.encode(), int(iteraciones)
    )
    return hmac.compare_digest(derivada.hex(), esperado)


def crear_administrador(
    conexion: sqlite3.Connection, usuario: str, password: str, rol: str
) -> None:
    """Crea (o actualiza) una cuenta del panel con su rol.

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        usuario: Nombre de usuario del personal autorizado.
        password: Contraseña en texto plano (nunca se guarda así).
        rol: Rol del usuario: 'coordinador_pc' o 'almacen'.

    Raises:
        ValueError: si la contraseña es demasiado corta o el rol no existe.
    """
    if len(password) < LONGITUD_MINIMA_PASSWORD:
        raise ValueError(
            f"La contraseña debe tener al menos {LONGITUD_MINIMA_PASSWORD} caracteres"
        )
    if rol not in NOMBRES_ROL:
        raise ValueError(f"Rol desconocido: {rol}")
    admin_repository.guardar_administrador(
        conexion, usuario, generar_hash_password(password), rol
    )


def autenticar(
    conexion: sqlite3.Connection, usuario: str, password: str
) -> tuple[str, str]:
    """Valida las credenciales y devuelve (usuario, rol).

    Args:
        conexion: Conexión abierta a la base de datos SQLite.
        usuario: Nombre de usuario del personal autorizado.
        password: Contraseña en texto plano (nunca se guarda así).

    Returns:
        tuple[str, str]: Nombre de usuario y rol.

    Raises:
        AutenticacionError: si el usuario no existe o la contraseña no coincide.
            El mensaje es el mismo en ambos casos para no dar pistas.
    """
    credenciales = admin_repository.obtener_credenciales(conexion, usuario)
    if credenciales is None or not verificar_password(password, credenciales[0]):
        logger.warning("Login fallido para el usuario '%s'", usuario)
        raise AutenticacionError(f"Login fallido para usuario '{usuario}'")
    logger.info("Inicio de sesión de '%s' con rol %s", usuario, credenciales[1])
    return usuario, credenciales[1]


def comprobar_rol(rol_actual: str | None, *roles_permitidos: str) -> None:
    """Comprueba que el rol de la sesión puede hacer la operación.

    Args:
        rol_actual: Rol guardado en la sesión del usuario.
        roles_permitidos: Roles que pueden hacer la operación.

    Raises:
        PermisoDenegadoError: si el rol no está entre los permitidos.
    """
    if rol_actual not in roles_permitidos:
        raise PermisoDenegadoError(
            f"Rol '{rol_actual}' sin permiso; se requiere {roles_permitidos}"
        )


def generar_token_csrf() -> str:
    """Token aleatorio que se guarda en la sesión y en cada formulario.

    Una web maliciosa no puede leerlo, así que no puede enviar formularios
    haciéndose pasar por el usuario (ataque CSRF).

    Returns:
        str: Token aleatorio de 43 caracteres.
    """
    return secrets.token_urlsafe(BYTES_TOKEN_CSRF)


def token_csrf_valido(esperado: str | None, recibido: str | None) -> bool:
    """Compara el token de la sesión con el del formulario.

    Args:
        esperado: Token guardado en la sesión.
        recibido: Token recibido en el formulario.

    Returns:
        bool: True si los dos tokens coinciden.
    """
    if not esperado or not recibido:
        return False
    return hmac.compare_digest(esperado, recibido)
