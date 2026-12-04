"""Modelos del catálogo: categorías, kits y elementos de cada kit."""

from dataclasses import dataclass
from enum import Enum

UMBRAL_ULTIMAS_UNIDADES = 5


class CategoriaKit(str, Enum):
    """Las cuatro familias certificadas del catálogo (RF-02)."""

    FAMILIAR = "familiar"
    MEDICO = "medico"
    BLACKOUT = "blackout"
    GO_BAG = "go-bag"


# Categorías cuya venta individual se bloquea al declarar la Alerta Roja
# (RF-04): pasan a reservarse para los envíos de Protección Civil.
CATEGORIAS_PRIORITARIAS = frozenset({CategoriaKit.MEDICO})


@dataclass(frozen=True)
class Categoria:
    """Datos de una categoría tal como se muestran en la web."""

    id: int
    slug: str
    nombre: str
    descripcion: str


@dataclass(frozen=True)
class ElementoKit:
    """Un artículo dentro de un kit (por ejemplo, 18 L de agua)."""

    nombre_articulo: str
    cantidad: int
    es_critico: bool


@dataclass(frozen=True)
class Kit:
    """Un producto del catálogo.

    El precio se guarda en céntimos (número entero) para evitar los errores
    de redondeo de los decimales: 0.1 + 0.2 no es 0.3 en coma flotante.

    El stock NO se descuenta aquí: lo hace el repositorio con un único
    UPDATE dentro de una transacción, para que dos compras simultáneas no
    puedan vender la misma unidad (RNF-03).
    """

    id: int
    categoria_slug: str
    categoria_nombre: str
    sku: str
    nombre: str
    descripcion: str
    elementos: tuple[ElementoKit, ...]
    precio_centimos: int
    stock: int
    stock_bloqueado: int
    litros_agua: int
    raciones: int
    peso_kg: float
    vida_util_meses: int

    def __post_init__(self) -> None:
        """Valida los datos al crear el objeto (nunca existe un Kit imposible).

        Raises:
            ValueError: si el precio, el stock o el stock bloqueado no son válidos.
        """
        if self.precio_centimos <= 0:
            raise ValueError("El precio debe ser mayor que cero.")
        if self.stock < 0:
            raise ValueError("El stock no puede ser un valor negativo.")
        if not 0 <= self.stock_bloqueado <= self.stock:
            raise ValueError("El stock bloqueado debe estar entre 0 y el stock total.")

    @property
    def categoria(self) -> CategoriaKit:
        """Categoría como valor de la enumeración."""
        return CategoriaKit(self.categoria_slug)

    @property
    def disponible(self) -> int:
        """Unidades que se pueden vender (stock menos lo reservado)."""
        return max(self.stock - self.stock_bloqueado, 0)

    @property
    def es_prioritario(self) -> bool:
        """True si su venta individual se bloquea durante una Alerta Roja."""
        return self.categoria in CATEGORIAS_PRIORITARIAS

    def tiene_stock(self, cantidad: int) -> bool:
        """Indica si hay unidades libres suficientes para esa cantidad.

        Args:
            cantidad: Número de unidades.

        Returns:
            bool: True si hay unidades libres suficientes.
        """
        return 0 < cantidad <= self.disponible

    def precio_total_centimos(self, cantidad: int) -> int:
        """Precio de varias unidades (el IVA ya está incluido en el precio).

        Args:
            cantidad: Número de unidades.

        Returns:
            int: Precio en céntimos.
        """
        return self.precio_centimos * cantidad

    def estado_stock(self, alerta_activa: bool = False) -> str:
        """Estado legible del stock, usado para texto e icono (no solo color).

        Args:
            alerta_activa: True si hay una Alerta Roja declarada.

        Returns:
            str: disponible, ultimas, agotado, reservado o alerta.
        """
        if alerta_activa and self.es_prioritario:
            return "alerta"
        if self.disponible == 0:
            return "reservado" if self.stock_bloqueado else "agotado"
        if self.disponible <= UMBRAL_ULTIMAS_UNIDADES:
            return "ultimas"
        return "disponible"
