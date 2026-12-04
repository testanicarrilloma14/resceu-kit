"""Cifrado de datos personales en reposo (RNF-04, RGPD).

Solo usamos la librería estándar (``hmac``, ``hashlib``, ``secrets``).

Cómo funciona, en tres pasos:

1. **Claves**: de la clave maestra (CLAVE_CIFRADO del .env) se derivan dos
   subclaves distintas, una para cifrar y otra para firmar.
2. **Cifrar**: se genera un número aleatorio de un solo uso (``nonce``). Con
   él y la clave se fabrica una secuencia pseudoaleatoria (HMAC-SHA256 en
   modo contador) que se combina con el texto mediante XOR.
3. **Firmar**: se calcula un HMAC del resultado. Al descifrar se comprueba
   primero la firma: si alguien ha modificado el dato o la clave es otra, se
   detecta y se lanza ``CifradoError`` en lugar de devolver basura.

Nota para la defensa: en producción se usaría AES-GCM de la librería
``cryptography``. Aquí aplicamos el mismo esquema (cifrar y después firmar)
porque el proyecto solo permite la librería estándar.
"""

import base64
import hashlib
import hmac
import secrets

from app.exceptions import CifradoError, ConfiguracionError

TAMANO_NONCE = 16
TAMANO_FIRMA = 32
TAMANO_BLOQUE = 32  # salida de SHA-256
LONGITUD_MINIMA_CLAVE = 32  # 256 bits
BYTES_CONTADOR = 4  # contador del modo CTR


def _derivar(clave: bytes, mensaje: bytes) -> bytes:
    """HMAC-SHA256: mezcla una clave y un mensaje en 32 bytes impredecibles."""
    return hmac.new(clave, mensaje, hashlib.sha256).digest()


class Cifrador:
    """Cifra y descifra textos con una clave maestra."""

    def __init__(self, clave_maestra: str) -> None:
        try:
            clave = bytes.fromhex(clave_maestra)
        except ValueError as error:
            raise ConfiguracionError(
                "CLAVE_CIFRADO debe estar en hexadecimal"
            ) from error
        if len(clave) < LONGITUD_MINIMA_CLAVE:
            raise ConfiguracionError("CLAVE_CIFRADO debe tener al menos 32 bytes")
        self._clave_cifrado = _derivar(clave, b"resceu-cifrado")
        self._clave_firma = _derivar(clave, b"resceu-firma")

    def _flujo(self, nonce: bytes, longitud: int) -> bytes:
        """Genera la secuencia pseudoaleatoria que se combina con el texto."""
        bloques = []
        for contador in range(-(-longitud // TAMANO_BLOQUE)):  # división hacia arriba
            entrada = nonce + contador.to_bytes(BYTES_CONTADOR, "big")
            bloques.append(_derivar(self._clave_cifrado, entrada))
        return b"".join(bloques)[:longitud]

    def cifrar(self, texto: str) -> str:
        """Devuelve el texto cifrado y firmado, codificado en base64.

        Args:
            texto: Texto que se va a cifrar.

        Returns:
            str: Texto cifrado y firmado, en base64.
        """
        datos = texto.encode("utf-8")
        nonce = secrets.token_bytes(TAMANO_NONCE)
        cifrado = bytes(a ^ b for a, b in zip(datos, self._flujo(nonce, len(datos))))
        firma = hmac.new(self._clave_firma, nonce + cifrado, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(nonce + cifrado + firma).decode("ascii")

    def descifrar(self, token: str) -> str:
        """Comprueba la firma y devuelve el texto original.

        Args:
            token: Texto cifrado y firmado en base64.

        Returns:
            str: El texto original.

        Raises:
            CifradoError: si el dato está dañado o la clave no es la correcta.
        """
        try:
            crudo = base64.urlsafe_b64decode(token.encode("ascii"))
        except (ValueError, UnicodeEncodeError) as error:
            raise CifradoError("Token no es base64 válido") from error
        if len(crudo) < TAMANO_NONCE + TAMANO_FIRMA:
            raise CifradoError("Token demasiado corto")
        nonce = crudo[:TAMANO_NONCE]
        cifrado = crudo[TAMANO_NONCE:-TAMANO_FIRMA]
        firma = crudo[-TAMANO_FIRMA:]
        esperada = hmac.new(self._clave_firma, nonce + cifrado, hashlib.sha256).digest()
        if not hmac.compare_digest(firma, esperada):
            raise CifradoError("Firma incorrecta: dato alterado o clave distinta")
        datos = bytes(a ^ b for a, b in zip(cifrado, self._flujo(nonce, len(cifrado))))
        return datos.decode("utf-8")
