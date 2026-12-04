"""Piezas comunes de los tests (fixtures de pytest).

Cada test recibe una base de datos nueva y aislada: los tests no dependen
unos de otros ni del orden en que se ejecutan.
"""

import secrets

import pytest

from app import create_app
from app.database import conectar, crear_esquema
from app.datos_iniciales import cargar_datos_iniciales
from app.models import DatosEnvio, ElementoKit, Hogar, Kit
from app.services.cifrado_service import Cifrador

PASSWORD_ADMIN = "contrasena-de-prueba"
PASSWORD_ALMACEN = "contrasena-almacen"


def crear_kit(**cambios) -> Kit:
    """Ayuda: crea un Kit en memoria con valores por defecto razonables."""
    datos = dict(
        id=1,
        categoria_slug="familiar",
        categoria_nombre="Kit 72h Familiar",
        sku="KIT-72H-FAM",
        nombre="Kit rescEU Familiar 72h",
        descripcion="",
        elementos=(ElementoKit("Botella de agua de 1,5 L", 12, True),),
        precio_centimos=12000,
        stock=10,
        stock_bloqueado=0,
        litros_agua=18,
        raciones=24,
        peso_kg=20.0,
        vida_util_meses=60,
    )
    datos.update(cambios)
    return Kit(**datos)


@pytest.fixture
def kit_familiar_valido() -> Kit:
    """Kit familiar con 10 unidades a 120 € (como en la guía del Día 6)."""
    return crear_kit()


@pytest.fixture
def kit_sin_stock() -> Kit:
    """Kit médico agotado."""
    return crear_kit(
        id=2,
        categoria_slug="medico",
        categoria_nombre="Kit Médico / Trauma",
        sku="KIT-MED-01",
        nombre="Kit Cirugía y Trauma",
        precio_centimos=6500,
        stock=0,
    )


@pytest.fixture
def conexion():
    """Base de datos SQLite en memoria con el catálogo de ejemplo."""
    con = conectar(":memory:")
    crear_esquema(con)
    cargar_datos_iniciales(con)
    yield con
    con.close()


@pytest.fixture
def cifrador():
    """Cifrador con una clave aleatoria nueva."""
    return Cifrador(secrets.token_hex(32))


@pytest.fixture
def datos_envio():
    """Datos de envío válidos."""
    return DatosEnvio(
        nombre="Lucía Martín",
        email="lucia@correo.es",
        telefono="600 123 456",
        direccion="Calle Mayor 1, 46001 Valencia",
        acepta_privacidad=True,
    )


@pytest.fixture
def hogar():
    """Familia tipo: 2 adultos y 2 niños."""
    return Hogar(adultos=2, ninos=2)


def id_por_sku(conexion, sku: str) -> int:
    """Ayuda: busca el id de un kit por su SKU."""
    return conexion.execute("SELECT id FROM kits WHERE sku = ?", (sku,)).fetchone()[0]


def stock(conexion, kit_id: int) -> tuple[int, int]:
    """Ayuda: devuelve (stock, stock_bloqueado) de un kit."""
    fila = conexion.execute(
        "SELECT stock, stock_bloqueado FROM kits WHERE id = ?", (kit_id,)
    ).fetchone()
    return fila["stock"], fila["stock_bloqueado"]


@pytest.fixture
def app(tmp_path):
    """Aplicación Flask con base de datos y log temporales."""
    aplicacion = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "clave-de-test",
            "CLAVE_CIFRADO": secrets.token_hex(32),
            "DATABASE": str(tmp_path / "test.db"),
            "LOG_DIR": str(tmp_path / "logs"),
            "ADMIN_USUARIO": "admin",
            "ADMIN_PASSWORD": PASSWORD_ADMIN,
            "ALMACEN_USUARIO": "almacen",
            "ALMACEN_PASSWORD": PASSWORD_ALMACEN,
            "LIMITE_ALERTA": 2,
        }
    )
    yield aplicacion


@pytest.fixture
def cliente(app):
    """Navegador simulado para hacer peticiones a la web."""
    return app.test_client()


def token_csrf(cliente) -> str:
    """Ayuda: visita la portada y devuelve el token CSRF de la sesión."""
    cliente.get("/")
    with cliente.session_transaction() as sesion:
        return sesion["csrf"]


def iniciar_sesion(cliente, usuario: str, password: str):
    """Ayuda: inicia sesión en el panel y devuelve el cliente."""
    cliente.post(
        "/admin/login",
        data={
            "csrf": token_csrf(cliente),
            "usuario": usuario,
            "password": password,
        },
    )
    return cliente


@pytest.fixture
def cliente_admin(cliente):
    """Cliente con la sesión del Coordinador de Protección Civil iniciada."""
    return iniciar_sesion(cliente, "admin", PASSWORD_ADMIN)


@pytest.fixture
def cliente_almacen(cliente):
    """Cliente con la sesión del Administrador de Almacén iniciada."""
    return iniciar_sesion(cliente, "almacen", PASSWORD_ALMACEN)
