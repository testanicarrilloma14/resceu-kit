"""Pequeñas utilidades compartidas por varias capas."""

from datetime import datetime, timezone


def ahora_iso() -> str:
    """Fecha y hora actual en UTC, en formato ISO 8601 (ordenable como texto).

    Returns:
        str: Fecha y hora UTC, por ejemplo 2026-12-02T18:41:00+00:00.
    """
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def formatear_euros(centimos: int) -> str:
    """Formatea céntimos al estilo español: 1234567 -> '12.345,67 €'.

    Args:
        centimos: Importe en céntimos.

    Returns:
        str: Importe con formato español.
    """
    euros, cent = divmod(abs(centimos), 100)
    miles = f"{euros:,}".replace(",", ".")
    signo = "-" if centimos < 0 else ""
    return f"{signo}{miles},{cent:02d} €"


def formatear_fecha(iso: str) -> str:
    """Convierte '2026-11-30T19:41:00+00:00' en '30/11/2026 19:41 UTC'.

    Args:
        iso: Fecha en formato ISO 8601.

    Returns:
        str: Fecha legible o el texto original si no es válida.
    """
    try:
        fecha = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return iso
    return fecha.strftime("%d/%m/%Y %H:%M UTC")
