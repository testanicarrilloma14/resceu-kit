"""Carrito, checkout y confirmación con guía PDF (RF-03, RF-05)."""

import secrets
import sqlite3
from http import HTTPStatus

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.database import obtener_conexion
from app.exceptions import DatosContactoInvalidosError, PedidoDuplicadoError
from app.models import DatosEnvio, Hogar, Kit, NecesidadesEspeciales
from app.repositories import kit_repository, pedido_repository
from app.services import calculadora, carrito_service, guia_service, pedido_service
from app.services import precios
from app.services import proteccion_civil_service
from flask.typing import ResponseReturnValue

bp = Blueprint("compra", __name__)
MAX_PEDIDOS_EN_SESION = 10  # códigos de pedido que se recuerdan en la sesión
BYTES_TOKEN_ENVIO = 16  # aleatoriedad del token contra el doble envío


def _carrito() -> dict[int, int]:
    return carrito_service.desde_sesion(session.get("carrito"))


def _guardar(carrito: dict[int, int]) -> None:
    session["carrito"] = carrito_service.a_sesion(carrito)


def _kit_del_formulario() -> Kit:
    try:
        kit_id = int(request.form.get("kit_id", ""))
    except ValueError:
        abort(HTTPStatus.BAD_REQUEST)
    return kit_repository.obtener_kit(obtener_conexion(), kit_id)


def _hogar_de_sesion() -> Hogar:
    return Hogar(**session.get("hogar", {}))


def _alerta() -> bool:
    return proteccion_civil_service.alerta_activa(obtener_conexion())


def _destino_seguro(destino: str | None) -> str:
    """Evita redirecciones a webs externas (solo rutas internas como /catalogo)."""
    if destino and destino.startswith("/") and not destino.startswith("//"):
        return destino
    return url_for("compra.ver_carrito")


@bp.get("/carrito")
def ver_carrito() -> ResponseReturnValue:
    """Muestra el carrito con avisos si algo ya no tiene stock.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    carrito = _carrito()
    kits = kit_repository.obtener_kits_por_id(obtener_conexion(), list(carrito))
    resumen = carrito_service.resumir(carrito, kits)
    return render_template("carrito.html", resumen=resumen)


@bp.post("/carrito/anadir")
def anadir() -> ResponseReturnValue:
    """Añade un kit desde el catálogo.

    Returns:
        ResponseReturnValue: Redirección a la página anterior.
    """
    kit = _kit_del_formulario()
    _guardar(
        carrito_service.anadir(
            _carrito(), kit, request.form.get("cantidad", "1"), _alerta()
        )
    )
    flash(f"Añadido al carrito: {kit.nombre}.", "exito")
    return redirect(_destino_seguro(request.form.get("volver")))


@bp.post("/carrito/recomendado")
def anadir_recomendado() -> ResponseReturnValue:
    """ "Un solo clic": mete en el carrito todo lo que recomendó la calculadora.

    Returns:
        ResponseReturnValue: Redirección al carrito.
    """
    hogar, dias = calculadora.leer_formulario(request.form)
    especiales = calculadora.leer_necesidades_especiales(request.form, hogar)
    recomendaciones = calculadora.recomendar_kits(
        hogar, calculadora.calcular_necesidades(hogar, dias), especiales
    )
    kits = kit_repository.obtener_kits_por_sku(
        obtener_conexion(), [r.sku for r in recomendaciones]
    )
    carrito, avisos = carrito_service.anadir_recomendacion(
        _carrito(), recomendaciones, kits, _alerta()
    )
    _guardar(carrito)
    session["hogar"] = hogar.como_dict()
    session["dias"] = dias
    session["especiales"] = especiales.como_dict()
    flash("Hemos añadido tu kit recomendado al carrito.", "exito")
    for aviso in avisos:
        flash(aviso, "aviso")
    return redirect(url_for("compra.ver_carrito"))


@bp.post("/carrito/actualizar")
def actualizar() -> ResponseReturnValue:
    """Cambia la cantidad de una línea (0 la elimina).

    Returns:
        ResponseReturnValue: Redirección al carrito.
    """
    kit = _kit_del_formulario()
    _guardar(
        carrito_service.actualizar(
            _carrito(), kit, request.form.get("cantidad", ""), _alerta()
        )
    )
    flash(f"Cantidad actualizada: {kit.nombre}.", "exito")
    return redirect(url_for("compra.ver_carrito"))


@bp.post("/carrito/eliminar")
def eliminar() -> ResponseReturnValue:
    """Quita una línea del carrito.

    Returns:
        ResponseReturnValue: Redirección al carrito.
    """
    kit = _kit_del_formulario()
    _guardar(carrito_service.eliminar(_carrito(), kit.id))
    flash(f"Eliminado del carrito: {kit.nombre}.", "exito")
    return redirect(url_for("compra.ver_carrito"))


@bp.route("/checkout", methods=["GET", "POST"])
def checkout() -> ResponseReturnValue:
    """Formulario de envío y confirmación del pedido.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    conexion = obtener_conexion()
    carrito = _carrito()
    kits = kit_repository.obtener_kits_por_id(conexion, list(carrito))
    resumen = carrito_service.resumir(carrito, kits)
    if resumen.vacio:
        flash("Tu carrito está vacío. Añade al menos un kit.", "aviso")
        return redirect(url_for("publico.catalogo"))

    errores, datos = {}, request.form
    if request.method == "POST":
        envio = DatosEnvio(
            nombre=datos.get("nombre", ""),
            email=datos.get("email", ""),
            telefono=datos.get("telefono", ""),
            direccion=datos.get("direccion", ""),
            acepta_privacidad=datos.get("acepta_privacidad") == "si",
            familia_numerosa=datos.get("familia_numerosa") == "si",
        )
        try:
            codigo = pedido_service.confirmar_pedido(
                conexion,
                carrito,
                envio,
                _hogar_de_sesion(),
                current_app.extensions["cifrador"],
                dias=session.get("dias", calculadora.DIAS_POR_DEFECTO),
                alerta_activa=_alerta(),
                limite_alerta=current_app.config["LIMITE_ALERTA"],
                token_envio=datos.get("token_envio") or None,
            )
        except DatosContactoInvalidosError as error:
            errores = error.errores
        except PedidoDuplicadoError as duplicado:
            # Segundo clic en "Confirmar": se muestra el pedido que ya existe.
            session.pop("carrito", None)
            session["pedidos"] = [*session.get("pedidos", []), duplicado.codigo][
                -MAX_PEDIDOS_EN_SESION:
            ]
            flash(duplicado.mensaje_usuario, "aviso")
            return redirect(url_for("compra.confirmacion", codigo=duplicado.codigo))
        else:
            session.pop("carrito", None)
            session.pop("token_envio", None)
            session["pedidos"] = [*session.get("pedidos", []), codigo][
                -MAX_PEDIDOS_EN_SESION:
            ]
            return redirect(url_for("compra.confirmacion", codigo=codigo))
    totales = precios.calcular_totales(
        resumen.total_centimos, datos.get("familia_numerosa") == "si"
    )
    # Un código nuevo por cada pedido que se empieza (no por cada recarga).
    if "token_envio" not in session:
        session["token_envio"] = secrets.token_urlsafe(BYTES_TOKEN_ENVIO)
    return render_template(
        "checkout.html",
        resumen=resumen,
        errores=errores,
        datos=datos,
        totales=totales,
        token_envio=session["token_envio"],
    ), (HTTPStatus.UNPROCESSABLE_ENTITY if errores else HTTPStatus.OK)


def _pedido_propio(codigo: str) -> sqlite3.Row:
    """Solo quien hizo el pedido (en esta sesión) puede verlo."""
    if codigo not in session.get("pedidos", []):
        abort(HTTPStatus.NOT_FOUND)
    pedido = pedido_repository.obtener_pedido(obtener_conexion(), codigo)
    if pedido is None:
        abort(HTTPStatus.NOT_FOUND)
    return pedido


@bp.get("/pedido/<codigo>")
def confirmacion(codigo: str) -> ResponseReturnValue:
    """Resumen del pedido; la guía PDF se descarga automáticamente.

    Args:
        codigo: Código público del pedido (por ejemplo RK-8F3A2C1D).

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    pedido = _pedido_propio(codigo)
    lineas = pedido_repository.obtener_lineas(obtener_conexion(), pedido["id"])
    totales = precios.calcular_totales(
        pedido["subtotal_centimos"], pedido["descuento_centimos"] > 0
    )
    return render_template(
        "confirmacion.html", pedido=pedido, lineas=lineas, totales=totales
    )


@bp.get("/pedido/<codigo>/guia.pdf")
def guia_pdf(codigo: str) -> ResponseReturnValue:
    """Genera y descarga la Ficha de Resiliencia familiar (RF-05).

    Args:
        codigo: Código público del pedido (por ejemplo RK-8F3A2C1D).

    Returns:
        ResponseReturnValue: El PDF con cabeceras de descarga.
    """
    pedido = _pedido_propio(codigo)
    lineas = pedido_repository.obtener_lineas(obtener_conexion(), pedido["id"])
    grupos = ("adultos", "ninos", "ancianos", "bebes", "mascotas")
    hogar = Hogar(**{grupo: pedido[grupo] for grupo in grupos})
    # Las necesidades especiales (datos de salud) salen de la sesión del
    # navegador: no están guardadas en la base de datos (RGPD art. 9).
    especiales = NecesidadesEspeciales(**session.get("especiales", {}))
    contenido = guia_service.construir_guia(
        pedido, lineas, hogar, pedido["dias_autonomia"], especiales=especiales
    )
    nombre_archivo = f"guia-resiliencia-{codigo}.pdf"
    return (
        contenido,
        HTTPStatus.OK,
        {
            "Content-Type": "application/pdf",
            "Content-Disposition": f'attachment; filename="{nombre_archivo}"',
        },
    )
