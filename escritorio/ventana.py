"""Vista de escritorio de la calculadora 72 h (Tkinter, taller UD4).

Solo pinta y recoge datos: toda la lógica está en el presentador y en el
Modelo compartido con la web. Buenas prácticas de la UD4 aplicadas:

- ``grid()`` para alinear etiquetas y campos (capítulo 7).
- Orden de tabulación natural y Enter para calcular (accesibilidad de teclado).
- Fuentes grandes y botones grandes (ley de Fitts).
- Modo emergencia de alto contraste: negro, amarillo y blanco.
- Errores en ``messagebox`` con mensajes en lenguaje claro (Nielsen 9).
- El cálculo es instantáneo, así que no bloquea el bucle de eventos.
"""
import tkinter as tk
from tkinter import messagebox, ttk

from escritorio.presentador import calcular_desde_formulario

CAMPOS = (
    ("adultos", "Adultos (18-64 años)", "2"),
    ("ancianos", "Personas mayores (65+)", "0"),
    ("ninos", "Niños (3-17 años)", "0"),
    ("bebes", "Bebés (0-2 años)", "0"),
    ("mascotas", "Mascotas", "0"),
    ("dias", "Días de autonomía", "3"),
)

TEMAS = {
    "normal": {"fondo": "#F4F2EE", "texto": "#1B1F24", "acento": "#0B4F6C",
               "boton_texto": "#FFFFFF", "aviso": "#8A4B00", "error": "#A4161A"},
    "emergencia": {"fondo": "#000000", "texto": "#FFFFFF", "acento": "#FFEB3B",
                   "boton_texto": "#000000", "aviso": "#FFEB3B", "error": "#FFEB3B"},
}


class VentanaCalculadora(tk.Tk):
    """Ventana principal de la calculadora 72 h de escritorio."""

    def __init__(self) -> None:
        """Crea la ventana, los campos y el panel de resultados."""
        super().__init__()
        self.title("rescEU-Kit · Calculadora 72 h")
        self.minsize(640, 560)
        self.tema = "normal"
        self.fuente = ("Segoe UI", 13)
        self.fuente_titulo = ("Segoe UI", 18, "bold")
        self.entradas: dict[str, ttk.Entry] = {}
        self.estilo = ttk.Style(self)
        self.estilo.theme_use("clam")
        self._construir()
        self._aplicar_tema()
        self.bind("<Return>", lambda _evento: self.calcular())
        self.bind("<KP_Enter>", lambda _evento: self.calcular())
        self.entradas["adultos"].focus_set()

    # --- construcción -----------------------------------------------------
    def _construir(self) -> None:
        """Coloca todos los widgets con grid()."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        cabecera = ttk.Frame(self, padding=(20, 16, 20, 4), style="Fondo.TFrame")
        cabecera.grid(row=0, column=0, sticky="ew")
        cabecera.columnconfigure(0, weight=1)
        ttk.Label(cabecera, text="¿Cuánto necesita tu hogar?",
                  style="Titulo.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(cabecera, text="Modo emergencia", style="Secundario.TButton",
                   command=self.alternar_tema).grid(row=0, column=1, sticky="e")

        cuerpo = ttk.Frame(self, padding=20, style="Fondo.TFrame")
        cuerpo.grid(row=1, column=0, sticky="nsew")
        cuerpo.columnconfigure(2, weight=1)
        cuerpo.rowconfigure(len(CAMPOS) + 1, weight=1)

        for fila, (nombre, etiqueta, inicial) in enumerate(CAMPOS):
            ttk.Label(cuerpo, text=etiqueta, style="Texto.TLabel").grid(
                row=fila, column=0, sticky="w", pady=4)
            entrada = ttk.Entry(cuerpo, width=6, font=self.fuente, justify="center")
            entrada.insert(0, inicial)
            entrada.grid(row=fila, column=1, sticky="w", padx=(12, 24), pady=4)
            self.entradas[nombre] = entrada

        ttk.Button(cuerpo, text="Calcular (Enter)", style="Primario.TButton",
                   command=self.calcular).grid(
            row=len(CAMPOS), column=0, columnspan=2, sticky="ew", pady=(12, 0))

        self.resultado = tk.Text(cuerpo, wrap="word", height=14, relief="flat",
                                 font=self.fuente, padx=12, pady=12,
                                 takefocus=0, state="disabled")
        self.resultado.grid(row=0, column=2, rowspan=len(CAMPOS) + 2, sticky="nsew")
        barra = ttk.Scrollbar(cuerpo, orient="vertical", command=self.resultado.yview)
        barra.grid(row=0, column=3, rowspan=len(CAMPOS) + 2, sticky="ns")
        self.resultado.configure(yscrollcommand=barra.set)

        ttk.Label(self, text="Emergencias: 112 · Sigue siempre las indicaciones "
                  "de las autoridades.", style="Pie.TLabel", padding=(20, 8)).grid(
            row=2, column=0, sticky="ew")

    # --- comportamiento ---------------------------------------------------
    def calcular(self) -> None:
        """Pide el cálculo al presentador y pinta el resultado o el error."""
        textos = {nombre: entrada.get() for nombre, entrada in self.entradas.items()}
        resultado = calcular_desde_formulario(textos)
        if not resultado.correcto:
            messagebox.showerror("Revisa los datos", resultado.error, parent=self)
            return
        self._pintar(resultado)

    def _pintar(self, resultado) -> None:
        """Escribe el resultado en el panel de la derecha."""
        caja = self.resultado
        caja.configure(state="normal")
        caja.delete("1.0", "end")
        caja.insert("end", "Necesitáis\n", "titulo")
        caja.insert("end", f"{resultado.agua}\n{resultado.comida}\n")
        if resultado.aviso:
            caja.insert("end", f"\n{resultado.aviso}\n", "aviso")
        caja.insert("end", "\nKits recomendados\n", "titulo")
        for linea in resultado.kits:
            caja.insert("end", f"• {linea}\n")
        if resultado.consejos:
            caja.insert("end", "\nConsejos\n", "titulo")
            for consejo in resultado.consejos:
                caja.insert("end", f"• {consejo}\n")
        caja.configure(state="disabled")

    def alternar_tema(self) -> None:
        """Cambia entre el tema normal y el modo emergencia."""
        self.tema = "emergencia" if self.tema == "normal" else "normal"
        self._aplicar_tema()

    def _aplicar_tema(self) -> None:
        """Aplica los colores del tema actual a todos los estilos."""
        c = TEMAS[self.tema]
        self.configure(background=c["fondo"])
        e = self.estilo
        e.configure("Fondo.TFrame", background=c["fondo"])
        e.configure("Titulo.TLabel", background=c["fondo"], foreground=c["texto"],
                    font=self.fuente_titulo)
        e.configure("Texto.TLabel", background=c["fondo"], foreground=c["texto"],
                    font=self.fuente)
        e.configure("Pie.TLabel", background=c["fondo"], foreground=c["texto"],
                    font=("Segoe UI", 11))
        e.configure("Primario.TButton", background=c["acento"],
                    foreground=c["boton_texto"], font=(*self.fuente, "bold"),
                    padding=(16, 12))
        e.map("Primario.TButton", background=[("active", c["texto"])],
              foreground=[("active", c["fondo"])])
        e.configure("Secundario.TButton", background=c["fondo"],
                    foreground=c["texto"], font=self.fuente, padding=(12, 8))
        self.resultado.configure(background=c["fondo"], foreground=c["texto"],
                                 insertbackground=c["texto"])
        self.resultado.tag_configure("titulo", font=(*self.fuente[:1], 14, "bold"),
                                     foreground=c["acento"] if self.tema == "emergencia"
                                     else c["texto"])
        self.resultado.tag_configure("aviso", foreground=c["aviso"],
                                     font=(*self.fuente, "bold"))


def main() -> None:
    """Arranca la aplicación de escritorio."""
    VentanaCalculadora().mainloop()


if __name__ == "__main__":
    main()
