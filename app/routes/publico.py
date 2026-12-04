"""Páginas públicas: inicio, calculadora (RF-01), catálogo (RF-02) y preferencias."""

from flask import (
    Blueprint,
    make_response,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.database import obtener_conexion
from app.exceptions import DatosHogarInvalidosError
from app.repositories import kit_repository
from app.services import calculadora
from flask.typing import ResponseReturnValue

bp = Blueprint("publico", __name__)

UN_ANO = 60 * 60 * 24 * 365


@bp.get("/")
def inicio() -> ResponseReturnValue:
    """Portada con los dos caminos principales: calcular o ver el catálogo.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    categorias = kit_repository.listar_categorias(obtener_conexion())
    return render_template("inicio.html", categorias=categorias)


@bp.get("/calculadora")
def calculadora_72h() -> ResponseReturnValue:
    """Muestra la calculadora y, si llegan datos, el resultado y la recomendación.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    contexto = {
        "hogar": None,
        "necesidades": None,
        "recomendaciones": [],
        "error": None,
    }
    if "adultos" in request.args:
        try:
            hogar, dias = calculadora.leer_formulario(request.args)
            especiales = calculadora.leer_necesidades_especiales(request.args, hogar)
        except DatosHogarInvalidosError as error:
            contexto["error"] = error.mensaje_usuario
        else:
            necesidades = calculadora.calcular_necesidades(hogar, dias)
            recomendaciones = calculadora.recomendar_kits(
                hogar, necesidades, especiales
            )
            kits = kit_repository.obtener_kits_por_sku(
                obtener_conexion(), [r.sku for r in recomendaciones]
            )
            session["hogar"] = hogar.como_dict()
            session["dias"] = dias
            # Datos de salud: solo en la sesión, nunca en la base de datos.
            session["especiales"] = especiales.como_dict()
            contexto.update(
                hogar=hogar,
                necesidades=necesidades,
                kits=kits,
                especiales=especiales,
                consejos=calculadora.generar_consejos(hogar, especiales),
                recomendaciones=[r for r in recomendaciones if r.sku in kits],
            )
    return render_template(
        "calculadora.html",
        **contexto,
        valores=request.args,
        dias_minimo=calculadora.DIAS_MINIMO,
        dias_maximo=calculadora.DIAS_MAXIMO,
        dias_defecto=calculadora.DIAS_POR_DEFECTO,
        dias_recomendados=calculadora.DIAS_RECOMENDADOS_UE,
    )


@bp.get("/catalogo")
def catalogo() -> ResponseReturnValue:
    """Lista de kits, filtrable por categoría.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    conexion = obtener_conexion()
    categorias = kit_repository.listar_categorias(conexion)
    slug = request.args.get("categoria") or None
    if slug and slug not in {c.slug for c in categorias}:
        slug = None
    kits = kit_repository.listar_kits(conexion, slug)
    return render_template(
        "catalogo.html", categorias=categorias, kits=kits, activa=slug
    )


def _alternar_preferencia(cookie: str) -> ResponseReturnValue:
    """Activa o desactiva una preferencia visual y la recuerda en una cookie.

    Funciona sin JavaScript: es un formulario normal que vuelve a la página.

    Args:
        cookie: Nombre de la cookie que guarda la preferencia.

    Returns:
        ResponseReturnValue: Redirección a la página desde la que se pulsó.
    """
    activar = request.cookies.get(cookie) != "1"
    destino = request.form.get("volver", "/")
    if not destino.startswith("/") or destino.startswith("//"):
        destino = url_for("publico.inicio")
    respuesta = make_response(redirect(destino))
    respuesta.set_cookie(
        cookie,
        "1" if activar else "0",
        max_age=UN_ANO,
        samesite="Lax",
        httponly=True,
    )
    return respuesta


@bp.post("/preferencias/contraste")
def cambiar_contraste() -> ResponseReturnValue:
    """Modo de alto contraste (RNF-02, HU-03).

    Returns:
        ResponseReturnValue: Redirección a la página anterior.
    """
    return _alternar_preferencia("alto_contraste")


@bp.post("/preferencias/texto")
def cambiar_texto() -> ResponseReturnValue:
    """Texto grande, pensado para personas mayores (mejora HU-09).

    Returns:
        ResponseReturnValue: Redirección a la página anterior.
    """
    return _alternar_preferencia("texto_grande")


@bp.get("/accesibilidad")
def accesibilidad() -> ResponseReturnValue:
    """Declaración de accesibilidad: qué cumple la web y cómo usarla.

    Returns:
        ResponseReturnValue: La página HTML (o una redirección).
    """
    return render_template("accesibilidad.html")


@bp.get("/ayuda")
def ayuda() -> ResponseReturnValue:
    """Ayuda y preguntas frecuentes (heurística 10 de Nielsen).

    Returns:
        ResponseReturnValue: La página HTML.
    """
    return render_template("ayuda.html")
