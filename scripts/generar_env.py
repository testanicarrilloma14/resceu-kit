"""Crea el archivo .env con claves aleatorias seguras.

Uso:  python scripts/generar_env.py
No sobrescribe un .env existente (perderías el acceso a los datos cifrados).
"""

import getpass
import secrets
import sys
from pathlib import Path

RUTA_ENV = Path(__file__).resolve().parent.parent / ".env"


def main() -> int:
    """Genera el .env pidiendo la contraseña del administrador."""
    if RUTA_ENV.exists():
        print(f"Ya existe {RUTA_ENV}. Bórralo a mano si de verdad quieres regenerarlo.")
        return 1
    print("Al escribir las contraseñas no se ve nada en pantalla: es normal.")
    password = getpass.getpass("Contraseña del Coordinador (mín. 10): ")
    almacen = getpass.getpass("Contraseña del Administrador de Almacén (mín. 10): ")
    if len(password) < 10 or len(almacen) < 10:
        print("Alguna contraseña es demasiado corta. No se ha creado el .env.")
        return 1
    RUTA_ENV.write_text(
        "# Generado por scripts/generar_env.py. NO subir a Git.\n"
        f"SECRET_KEY={secrets.token_hex(32)}\n"
        f"CLAVE_CIFRADO={secrets.token_hex(32)}\n"
        "ADMIN_USUARIO=proteccion_civil\n"
        f"ADMIN_PASSWORD={password}\n"
        "ALMACEN_USUARIO=almacen\n"
        f"ALMACEN_PASSWORD={almacen}\n"
        "LIMITE_ALERTA=2\n",
        encoding="utf-8",
    )
    print(f"Creado {RUTA_ENV}.")
    print("Usuarios del panel: proteccion_civil y almacen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
