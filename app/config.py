"""Configuración de rescEU-Kit.

Lee las variables del entorno y, si existe, del archivo ``.env`` de la raíz
del proyecto. El lector de ``.env`` está hecho a mano para no depender de
librerías externas.
"""

import os
from pathlib import Path

from app.exceptions import ConfiguracionError

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
UN_DIA_EN_SEGUNDOS = 24 * 60 * 60
LIMITE_ALERTA_POR_DEFECTO = 2  # unidades por kit y hogar en Alerta Roja


def cargar_env(ruta: Path) -> None:
    """Carga pares ``CLAVE=valor`` de un archivo .env en ``os.environ``.

    Ignora líneas vacías y comentarios (#). No sobrescribe variables que ya
    existan en el entorno, para que el sistema operativo tenga prioridad.

    Args:
        ruta: Ruta del archivo .env.
    """
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def obtener_config() -> dict:
    """Devuelve el diccionario de configuración que usará Flask.

    Returns:
        dict: Configuración que se pasa a Flask.

    Raises:
        ConfiguracionError: si faltan las claves secretas obligatorias.
    """
    cargar_env(RAIZ_PROYECTO / ".env")
    obligatorias = ("SECRET_KEY", "CLAVE_CIFRADO")
    faltan = [nombre for nombre in obligatorias if not os.environ.get(nombre)]
    if faltan:
        raise ConfiguracionError(
            f"Faltan variables de entorno: {', '.join(faltan)}. "
            "Ejecuta: python scripts/generar_env.py"
        )
    return {
        "SECRET_KEY": os.environ["SECRET_KEY"],
        "CLAVE_CIFRADO": os.environ["CLAVE_CIFRADO"],
        "DATABASE": os.environ.get("DATABASE", str(RAIZ_PROYECTO / "resceu_kit.db")),
        "LOG_DIR": os.environ.get("LOG_DIR", str(RAIZ_PROYECTO / "logs")),
        # Coordinador de Protección Civil: alerta y bloqueo de stock.
        "ADMIN_USUARIO": os.environ.get("ADMIN_USUARIO", "proteccion_civil"),
        "ADMIN_PASSWORD": os.environ.get("ADMIN_PASSWORD", ""),
        # Administrador de Almacén: reposición de inventario.
        # Si no se define su contraseña, usa la misma que el coordinador.
        "ALMACEN_USUARIO": os.environ.get("ALMACEN_USUARIO", "almacen"),
        "ALMACEN_PASSWORD": os.environ.get(
            "ALMACEN_PASSWORD", os.environ.get("ADMIN_PASSWORD", "")
        ),
        "LIMITE_ALERTA": int(
            os.environ.get("LIMITE_ALERTA", str(LIMITE_ALERTA_POR_DEFECTO))
        ),
        # Cookies de sesión más seguras.
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        # Los estáticos se cachean un día: menos datos en conexiones lentas.
        "SEND_FILE_MAX_AGE_DEFAULT": UN_DIA_EN_SEGUNDOS,
    }
