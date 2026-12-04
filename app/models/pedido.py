"""Modelos del carrito y del pedido (RF-03)."""

from dataclasses import dataclass

from app.models.kit import Kit


@dataclass(frozen=True)
class LineaCarrito:
    """Un kit del carrito con su cantidad."""

    kit: Kit
    cantidad: int

    @property
    def subtotal_centimos(self) -> int:
        """Precio de la línea: precio unitario por cantidad."""
        return self.kit.precio_total_centimos(self.cantidad)

    @property
    def supera_disponible(self) -> bool:
        """True si ahora mismo no hay stock para toda la cantidad."""
        return not self.kit.tiene_stock(self.cantidad)


@dataclass(frozen=True)
class ResumenCarrito:
    """Totales del carrito, listos para mostrar en pantalla."""

    lineas: tuple[LineaCarrito, ...]

    @property
    def total_centimos(self) -> int:
        """Suma de todos los subtotales."""
        return sum(linea.subtotal_centimos for linea in self.lineas)

    @property
    def unidades(self) -> int:
        """Número total de kits en el carrito."""
        return sum(linea.cantidad for linea in self.lineas)

    @property
    def peso_kg(self) -> float:
        """Peso total aproximado: útil para saber si podrás cargarlo."""
        peso = sum(linea.kit.peso_kg * linea.cantidad for linea in self.lineas)
        return round(peso, 1)

    @property
    def vacio(self) -> bool:
        """True si no hay ninguna línea."""
        return not self.lineas


@dataclass(frozen=True)
class DatosEnvio:
    """Datos personales del formulario de checkout (se guardan cifrados)."""

    nombre: str
    email: str
    telefono: str
    direccion: str
    acepta_privacidad: bool
    familia_numerosa: bool = False
