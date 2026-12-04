"""Panel interno: Coordinador de Protección Civil y Administrador de Almacén.

Cubre RF-04 (bloqueo por Alerta Roja) y el requisito derivado RF-06
(acceso con usuario, contraseña y rol).
"""

from collections.abc import Callable
from functools import wraps
from http import HTTPStatus

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.database import obtener_conexion
from app.exceptions import AutenticacionError
from app.repositories import admin_repository, kit_repository, pedido_repository
from app.services import almacen_service, proteccion_civil_service, seguridad
from app.services.seguridad import ROL_ALMACEN, ROL_COORDINADOR
from flask.typing import ResponseReturnValue

bp = Blueprint("admin", __name__, url_prefix="/admin")

# acción -> (función del servicio, rol que puede usarla, mensaje de éxito)
ACCIONES = {
    "bloquear": (
        proteccion_civil_service.bloquear,
        ROL_COORDINADOR,
        "Stock bloqueado para Protección Civil",
    ),
    "liberar": (
        proteccion_civil_service.liberar,
        ROL_COORDINADOR,
        "Stock liberado para la venta",
    ),
    "despachar": (
        proteccion_civil_service.despachar,
        ROL_COORDINADOR,
        "Envío de emergencia registrado",
    ),
    "reponer": (
        almacen_service.reponer,
        ROL_ALMACEN,
        "Inventario actualizado con la reposición",
    ),
}


def login_requerido(vista: Callable) -> Callable:
    """Decorador: si no hay sesión iniciada, manda al formulario de acceso.

    Args:
        vista: Función de la vista que se quiere proteger.

    Returns:
        Callable: La vista envuelta con la comprobación de sesión.
    """

    @wraps(vista)
    def envoltura(*args: object, **kwargs: object) -> ResponseReturnValue:
        """Comprueba la sesión antes de ejecutar la vista original.

        Returns:
            ResponseReturnValue: La vista original o una redirección al login.
        """
        if not session.get("admin"):
            flash("Inicia sesión para acceder al panel.", "aviso")
            return redirect(url_for("admin.login", siguiente=request.path))
        return vista(*args, **kwargs)

    return envoltura


@bp.route("/login", methods=["GET", "POST"])
def login() -> ResponseReturnValue:
    """Formulario de acceso del personal autorizado.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    error = None
    if request.method == "POST":
        try:
            usuario, rol = seguridad.autenticar(
                obtener_conexion(),
                request.form.get("usuario", ""),
                request.form.get("password", ""),
            )
        except AutenticacionError as fallo:
            error = fallo.mensaje_usuario
        else:
            # Sesión nueva tras el login: evita la fijación de sesión.
            session.clear()
            session["admin"] = usuario
            session["rol"] = rol
            session["csrf"] = seguridad.generar_token_csrf()
            destino = request.args.get("siguiente", "")
            if not destino.startswith("/admin"):
                destino = url_for("admin.panel")
            return redirect(destino)
    return render_template("admin/login.html", error=error), (
        HTTPStatus.UNAUTHORIZED if error else HTTPStatus.OK
    )


@bp.post("/salir")
def salir() -> ResponseReturnValue:
    """Cierra la sesión.

    Returns:
        ResponseReturnValue: Redirección a la portada.
    """
    session.clear()
    flash("Has cerrado la sesión.", "exito")
    return redirect(url_for("publico.inicio"))


@bp.get("")
@login_requerido
def panel() -> ResponseReturnValue:
    """Inventario, estado de alerta y auditoría reciente.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    conexion = obtener_conexion()
    kits = kit_repository.listar_kits(conexion)
    return render_template(
        "admin/panel.html",
        kits=kits,
        total_pedidos=pedido_repository.contar_pedidos(conexion),
        auditoria=admin_repository.ultimas_auditorias(conexion),
        unidades_bloqueadas=sum(k.stock_bloqueado for k in kits),
        kits_criticos=[k for k in kits if k.estado_stock() in ("agotado", "ultimas")],
        es_coordinador=session.get("rol") == ROL_COORDINADOR,
        es_almacen=session.get("rol") == ROL_ALMACEN,
    )


@bp.post("/kits/<int:kit_id>/<accion>")
@login_requerido
def operar_stock(kit_id: int, accion: str) -> ResponseReturnValue:
    """Bloquea, libera, despacha o repone unidades de un kit.

    Args:
        kit_id: Identificador del kit en la base de datos.
        accion: Nombre de la acción auditada (por ejemplo BLOQUEO).

    Returns:
        ResponseReturnValue: Redirección al panel, en la fila del kit.
    """
    if accion not in ACCIONES:
        return redirect(url_for("admin.panel"))
    funcion, rol_necesario, mensaje = ACCIONES[accion]
    seguridad.comprobar_rol(session.get("rol"), rol_necesario)
    cantidad = request.form.get("cantidad", "")
    funcion(obtener_conexion(), kit_id, cantidad, session["admin"])
    flash(f"{mensaje}.", "exito")
    return redirect(url_for("admin.panel") + f"#kit-{kit_id}")


@bp.post("/alerta")
@login_requerido
def cambiar_alerta() -> ResponseReturnValue:
    """Activa o desactiva la Alerta Roja global (solo Protección Civil).

    Returns:
        ResponseReturnValue: Redirección al panel.
    """
    seguridad.comprobar_rol(session.get("rol"), ROL_COORDINADOR)
    activar = request.form.get("activar") == "1"
    proteccion_civil_service.cambiar_alerta(
        obtener_conexion(), activar, request.form.get("zona", ""), session["admin"]
    )
    flash("Alerta Roja activada." if activar else "Alerta Roja desactivada.", "exito")
    return redirect(url_for("admin.panel"))
