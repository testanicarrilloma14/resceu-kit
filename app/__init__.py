"""Fábrica de la aplicación web rescEU-Kit (patrón *application factory*)."""

import logging
from http import HTTPStatus

from flask import (
    Flask,
    Response,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app import database
from app.config import obtener_config
from app.datos_iniciales import cargar_datos_iniciales
from app.exceptions import RescEUError
from app.logging_config import configurar_logging
from app.repositories import admin_repository
from app.services import carrito_service, proteccion_civil_service, seguridad
from app.services.cifrado_service import Cifrador
from app.utils import formatear_euros, formatear_fecha

logger = logging.getLogger(__name__)

COOKIE_CONTRASTE = "alto_contraste"

# Cabeceras de seguridad: solo se cargan recursos del propio servidor.
CABECERAS_SEGURIDAD = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}


def create_app(config: dict | None = None) -> Flask:
    """Crea y configura la aplicación.

    Args:
        config: configuración completa (la usan los tests). Si es None, se
            lee del entorno y del archivo .env.

    Returns:
        Flask: La aplicación lista para arrancar.
    """
    app = Flask(__name__)
    app.config.from_mapping(config or obtener_config())
    configurar_logging(app.config["LOG_DIR"], consola=not app.config.get("TESTING"))
    app.extensions["cifrador"] = Cifrador(app.config["CLAVE_CIFRADO"])

    _inicializar_base_de_datos(app)
    _registrar_blueprints(app)
    _registrar_peticion(app)
    _registrar_plantillas(app)
    _registrar_errores(app)
    logger.info("Aplicación iniciada (BD: %s)", app.config["DATABASE"])
    return app


def _inicializar_base_de_datos(app: Flask) -> None:
    """Crea las tablas, el catálogo de ejemplo y los usuarios del panel si faltan."""
    conexion = database.conectar(app.config["DATABASE"])
    try:
        database.comprobar_version_esquema(conexion)
        database.crear_esquema(conexion)
        cargar_datos_iniciales(conexion)
        cuentas = (
            ("ADMIN_USUARIO", "ADMIN_PASSWORD", seguridad.ROL_COORDINADOR),
            ("ALMACEN_USUARIO", "ALMACEN_PASSWORD", seguridad.ROL_ALMACEN),
        )
        for clave_usuario, clave_password, rol in cuentas:
            usuario = app.config.get(clave_usuario)
            password = app.config.get(clave_password)
            if (
                usuario
                and password
                and not admin_repository.obtener_credenciales(conexion, usuario)
            ):
                seguridad.crear_administrador(conexion, usuario, password, rol)
                logger.info("Usuario '%s' creado con rol %s", usuario, rol)
    finally:
        conexion.close()
    app.teardown_appcontext(database.cerrar_conexion)


def _registrar_blueprints(app: Flask) -> None:
    """Conecta los grupos de rutas (capa de presentación)."""
    from app.routes.admin import bp as admin_bp
    from app.routes.compra import bp as compra_bp
    from app.routes.publico import bp as publico_bp

    app.register_blueprint(publico_bp)
    app.register_blueprint(compra_bp)
    app.register_blueprint(admin_bp)


def _registrar_peticion(app: Flask) -> None:
    """Comprobaciones antes de cada petición y cabeceras después."""

    @app.before_request
    def proteger_csrf() -> None:
        """Rechaza (400) cualquier POST sin el token CSRF de la sesión."""
        if "csrf" not in session:
            session["csrf"] = seguridad.generar_token_csrf()
        if request.method == "POST" and not seguridad.token_csrf_valido(
            session.get("csrf"), request.form.get("csrf")
        ):
            logger.warning("Petición POST rechazada por CSRF en %s", request.path)
            abort(HTTPStatus.BAD_REQUEST)

    @app.after_request
    def anadir_cabeceras(respuesta: Response) -> Response:
        """Añade las cabeceras de seguridad a cada respuesta.

        Args:
            respuesta: Respuesta HTTP que se va a enviar.

        Returns:
            Response: La misma respuesta con las cabeceras añadidas.
        """
        respuesta.headers.update(CABECERAS_SEGURIDAD)
        return respuesta


def _registrar_plantillas(app: Flask) -> None:
    """Filtros y variables disponibles en todas las plantillas HTML."""
    app.add_template_filter(formatear_euros, "euros")
    app.add_template_filter(formatear_fecha, "fecha")

    @app.context_processor
    def variables_globales() -> dict:
        """Variables disponibles en todas las plantillas.

        Returns:
            dict: Token CSRF, tema, estado de alerta, carrito y sesión.
        """
        conexion = database.obtener_conexion()
        carrito = carrito_service.desde_sesion(session.get("carrito"))
        return {
            "csrf_token": session.get("csrf", ""),
            "alto_contraste": request.cookies.get(COOKIE_CONTRASTE) == "1",
            "texto_grande": request.cookies.get("texto_grande") == "1",
            "alerta_activa": proteccion_civil_service.alerta_activa(conexion),
            "alerta_zona": proteccion_civil_service.zona_alerta(conexion),
            "limite_alerta": app.config["LIMITE_ALERTA"],
            "unidades_carrito": sum(carrito.values()),
            "admin": session.get("admin"),
            "rol": session.get("rol"),
            "nombre_rol": seguridad.NOMBRES_ROL.get(session.get("rol"), ""),
        }


def _volver_atras() -> Response:
    """Redirige a la página anterior solo si es de nuestra propia web."""
    anterior = request.referrer or ""
    if anterior.startswith(request.host_url):
        return redirect(anterior)
    return redirect(url_for("publico.inicio"))


def _registrar_errores(app: Flask) -> None:
    """Un único punto que convierte errores en mensajes amables."""

    @app.errorhandler(RescEUError)
    def error_de_negocio(error: RescEUError) -> Response:
        """Convierte un error de dominio en un aviso amable y vuelve atrás.

        Args:
            error: Excepción de negocio lanzada por un servicio.

        Returns:
            Response: Redirección a la página anterior.
        """
        logger.warning("%s: %s", type(error).__name__, error)
        flash(error.mensaje_usuario, "error")
        return _volver_atras()

    @app.errorhandler(HTTPStatus.BAD_REQUEST)
    def peticion_incorrecta(_error: Exception) -> tuple[str, int]:
        """Página de error 400 (formulario caducado o sin token CSRF).

        Args:
            _error: Excepción de Flask (no se usa).

        Returns:
            tuple: Página HTML y código 400.
        """
        return (
            render_template(
                "error.html",
                codigo=HTTPStatus.BAD_REQUEST.value,
                titulo="El formulario ha caducado",
                mensaje="Vuelve a la página anterior, recárgala e inténtalo otra vez.",
            ),
            HTTPStatus.BAD_REQUEST,
        )

    @app.errorhandler(HTTPStatus.NOT_FOUND)
    def no_encontrado(_error: Exception) -> tuple[str, int]:
        """Página de error 404.

        Args:
            _error: Excepción de Flask (no se usa).

        Returns:
            tuple: Página HTML y código 404.
        """
        return (
            render_template(
                "error.html",
                codigo=HTTPStatus.NOT_FOUND.value,
                titulo="Página no encontrada",
                mensaje="La dirección no existe o ha cambiado.",
            ),
            HTTPStatus.NOT_FOUND,
        )

    @app.errorhandler(HTTPStatus.INTERNAL_SERVER_ERROR)
    def error_interno(error: Exception) -> tuple[str, int]:
        """Página de error 500: registra el fallo completo en el log.

        Args:
            error: Excepción inesperada.

        Returns:
            tuple: Página HTML y código 500.
        """
        logger.exception("Error inesperado: %s", error)
        return (
            render_template(
                "error.html",
                codigo=HTTPStatus.INTERNAL_SERVER_ERROR.value,
                titulo="Algo ha fallado",
                mensaje="Ya lo hemos registrado. Inténtalo de nuevo en unos minutos. "
                "Si es una emergencia, llama al 112.",
            ),
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
