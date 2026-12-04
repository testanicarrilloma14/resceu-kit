"""Vista de escritorio de la calculadora 72 h (Tkinter, taller UD4, actividad 10).

Solo pinta y recoge datos: toda la lógica está en el presentador y en el
Modelo compartido con la web. Buenas prácticas de la UD4 aplicadas:

- ``grid()`` para alinear etiquetas y campos (capítulo 7).
- Arquitectura orientada a eventos: cada cambio en un campo dispara el
  recálculo, así que la interfaz se actualiza sola y valida en tiempo real.
- Spinbox con flechas y límites: se previenen errores (Nielsen 5).
- Orden de tabulación natural y Enter para calcular (accesibilidad de teclado).
- Fuentes y botones grandes (ley de Fitts).
- Modo emergencia de alto contraste: negro, amarillo y blanco.
- Errores en lenguaje claro: en línea mientras escribes y en ``messagebox``
  si pulsas "Calcular" con datos incorrectos (Nielsen 9).
- El cálculo es instantáneo, así que no bloquea el bucle de eventos.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from app.services.calculadora import DIAS_MAXIMO, DIAS_MINIMO, MAXIMO_POR_GRUPO
from escritorio.presentador import ResultadoVista, calcular_desde_formulario

# Medidas de la interfaz (sin números mágicos: se cambian aquí una sola vez)
FUENTE = "Segoe UI"
TAMANO_TEXTO = 13  # letra grande y legible (UD4: ergonomía)
TAMANO_TITULO = 18
TAMANO_APARTADO = 14
TAMANO_PANEL = 12
TAMANO_PEQUENO = 11
ANCHO_MINIMO, ALTO_MINIMO = 720, 600  # píxeles
ANCHO_CASILLA = 5  # caracteres de cada Spinbox
ALTO_RESULTADO = 16  # líneas visibles del panel de resultados
TAMANO_FLECHAS = 16  # flechas del Spinbox fáciles de pulsar (ley de Fitts)
ESPACIO_XS, ESPACIO_S, ESPACIO_M, ESPACIO_L = 4, 8, 16, 20  # márgenes

# (nombre del campo, etiqueta, valor inicial, mínimo, máximo)
CAMPOS = (
    ("adultos", "Adultos (13-64 años)", "2", 0, MAXIMO_POR_GRUPO),
    ("ancianos", "Personas mayores (65+)", "0", 0, MAXIMO_POR_GRUPO),
    ("ninos", "Niños (3-12 años)", "1", 0, MAXIMO_POR_GRUPO),
    ("bebes", "Bebés (menores de 3)", "0", 0, MAXIMO_POR_GRUPO),
    ("mascotas", "Mascotas", "0", 0, MAXIMO_POR_GRUPO),
    ("dias", "Días de autonomía", "3", DIAS_MINIMO, DIAS_MAXIMO),
)

TEMAS = {
    "normal": {
        "fondo": "#F4F2EE",
        "panel": "#FFFFFF",
        "texto": "#1B1F24",
        "suave": "#4A5560",
        "acento": "#0B4F6C",
        "boton_texto": "#FFFFFF",
        "aviso": "#8A4B00",
        "error": "#A4161A",
        "campo": "#FFFFFF",
    },
    "emergencia": {
        "fondo": "#000000",
        "panel": "#000000",
        "texto": "#FFFFFF",
        "suave": "#FFFFFF",
        "acento": "#FFEB3B",
        "boton_texto": "#000000",
        "aviso": "#FFEB3B",
        "error": "#FFEB3B",
        "campo": "#FFFFFF",
    },
}


class VentanaCalculadora(tk.Tk):
    """Ventana principal de la calculadora 72 h de escritorio."""

    def __init__(self) -> None:
        """Crea la ventana, los campos y el panel de resultados."""
        super().__init__()
        self.title("rescEU-Kit · Calculadora de emergencia 72 h")
        self.minsize(ANCHO_MINIMO, ALTO_MINIMO)
        self.tema = "normal"
        self.fuente = (FUENTE, TAMANO_TEXTO)
        self.fuente_titulo = (FUENTE, TAMANO_TITULO, "bold")
        self.variables: dict[str, tk.StringVar] = {}
        self.entradas: dict[str, ttk.Spinbox] = {}
        self.estilo = ttk.Style(self)
        self.estilo.theme_use("clam")
        self._construir()
        self._aplicar_tema()
        self.bind("<Return>", lambda _evento: self.calcular())
        self.bind("<KP_Enter>", lambda _evento: self.calcular())
        self.entradas["adultos"].focus_set()
        self.actualizar_en_vivo()  # resultado inicial sin pulsar nada

    # --- construcción -----------------------------------------------------
    def _construir(self) -> None:
        """Coloca todos los widgets con grid()."""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        cabecera = ttk.Frame(
            self,
            padding=(ESPACIO_L, ESPACIO_M, ESPACIO_L, ESPACIO_XS),
            style="Fondo.TFrame",
        )
        cabecera.grid(row=0, column=0, sticky="ew")
        cabecera.columnconfigure(0, weight=1)
        ttk.Label(
            cabecera, text="¿Cuánto necesita tu hogar?", style="Titulo.TLabel"
        ).grid(row=0, column=0, sticky="w")
        ttk.Label(
            cabecera,
            text="Agua, comida y kits para resistir al menos "
            "72 horas, como recomienda la Unión Europea.",
            style="Suave.TLabel",
        ).grid(row=1, column=0, sticky="w")
        self.boton_modo = ttk.Button(
            cabecera,
            text="Modo emergencia",
            style="Secundario.TButton",
            command=self.alternar_tema,
        )
        self.boton_modo.grid(row=0, column=1, rowspan=2, sticky="e")

        cuerpo = ttk.Frame(self, padding=ESPACIO_L, style="Fondo.TFrame")
        cuerpo.grid(row=1, column=0, sticky="nsew")
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)

        # Panel 1: composición del hogar (formulario)
        formulario = ttk.LabelFrame(
            cuerpo,
            text=" Composición del hogar ",
            padding=ESPACIO_M,
            style="Panel.TLabelframe",
        )
        formulario.grid(row=0, column=0, sticky="nsw", padx=(0, ESPACIO_M))
        for fila, (nombre, etiqueta, inicial, minimo, maximo) in enumerate(CAMPOS):
            ttk.Label(formulario, text=etiqueta, style="Panel.TLabel").grid(
                row=fila, column=0, sticky="w", pady=ESPACIO_XS
            )
            variable = tk.StringVar(value=inicial)
            variable.trace_add("write", lambda *_: self.actualizar_en_vivo())
            caja = ttk.Spinbox(
                formulario,
                from_=minimo,
                to=maximo,
                increment=1,
                width=ANCHO_CASILLA,
                font=self.fuente,
                justify="center",
                textvariable=variable,
            )
            caja.grid(
                row=fila, column=1, sticky="e", padx=(ESPACIO_M, 0), pady=ESPACIO_XS
            )
            self.variables[nombre] = variable
            self.entradas[nombre] = caja

        ttk.Button(
            formulario,
            text="Calcular suministros y recomendar kit",
            style="Primario.TButton",
            command=self.calcular,
        ).grid(
            row=len(CAMPOS), column=0, columnspan=2, sticky="ew", pady=(ESPACIO_M, 0)
        )
        ttk.Label(
            formulario,
            text="El resultado se actualiza solo al cambiar "
            "un número.\nIntro también calcula.",
            style="Panel.TLabel",
            justify="left",
        ).grid(
            row=len(CAMPOS) + 1, column=0, columnspan=2, sticky="w", pady=(ESPACIO_S, 0)
        )

        # Panel 2: resultados
        panel = ttk.LabelFrame(
            cuerpo,
            text=" Estimación de suministros ",
            padding=ESPACIO_XS,
            style="Panel.TLabelframe",
        )
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(0, weight=1)
        self.resultado = tk.Text(
            panel,
            wrap="word",
            height=ALTO_RESULTADO,
            relief="flat",
            font=self.fuente,
            padx=ESPACIO_S,
            pady=ESPACIO_S,
            takefocus=0,
            state="disabled",
        )
        self.resultado.grid(row=0, column=0, sticky="nsew")
        barra = ttk.Scrollbar(panel, orient="vertical", command=self.resultado.yview)
        barra.grid(row=0, column=1, sticky="ns")
        self.resultado.configure(yscrollcommand=barra.set)

        ttk.Label(
            self,
            text="Emergencias: 112 · Sigue siempre las indicaciones "
            "de las autoridades.",
            style="Pie.TLabel",
            padding=(ESPACIO_L, ESPACIO_S),
        ).grid(row=2, column=0, sticky="ew")

    # --- comportamiento ---------------------------------------------------
    def _leer(self) -> ResultadoVista:
        """Pide al presentador el resultado de lo que hay escrito ahora."""
        textos = {nombre: var.get() for nombre, var in self.variables.items()}
        return calcular_desde_formulario(textos)

    def actualizar_en_vivo(self) -> None:
        """Evento de cada cambio: recalcula y avisa en línea si algo está mal."""
        resultado = self._leer()
        if resultado.correcto:
            self._pintar(resultado)
        else:
            self._pintar_error(resultado.error)

    def calcular(self) -> None:
        """Botón o Intro: igual que en vivo, pero el error sale en un diálogo."""
        resultado = self._leer()
        if not resultado.correcto:
            messagebox.showerror("Revisa los datos", resultado.error, parent=self)
            return
        self._pintar(resultado)

    def _escribir(self, trozos: list[tuple[str, str]]) -> None:
        """Sustituye el contenido del panel de resultados."""
        caja = self.resultado
        caja.configure(state="normal")
        caja.delete("1.0", "end")
        for texto, etiqueta in trozos:
            caja.insert("end", texto, etiqueta)
        caja.configure(state="disabled")

    def _pintar_error(self, mensaje: str) -> None:
        """Muestra el error de validación dentro del panel (tiempo real)."""
        self._escribir([("Revisa los datos\n", "error"), (mensaje + "\n", "")])

    def _pintar(self, resultado: ResultadoVista) -> None:
        """Escribe el resultado en el panel de la derecha."""
        trozos = [
            ("Necesitáis\n", "titulo"),
            (f"{resultado.agua}\n{resultado.comida}\n", ""),
        ]
        if resultado.aviso:
            trozos.append((f"\n{resultado.aviso}\n", "aviso"))
        trozos.append(("\nKits recomendados\n", "titulo"))
        trozos += [(f"• {linea}\n", "") for linea in resultado.kits]
        if resultado.consejos:
            trozos.append(("\nConsejos\n", "titulo"))
            trozos += [(f"• {consejo}\n", "") for consejo in resultado.consejos]
        self._escribir(trozos)

    def alternar_tema(self) -> None:
        """Cambia entre el tema normal y el modo emergencia."""
        self.tema = "emergencia" if self.tema == "normal" else "normal"
        self.boton_modo.configure(
            text="Modo normal" if self.tema == "emergencia" else "Modo emergencia"
        )
        self._aplicar_tema()

    def _aplicar_tema(self) -> None:
        """Aplica los colores del tema actual a todos los estilos."""
        c = TEMAS[self.tema]
        self.configure(background=c["fondo"])
        e = self.estilo
        e.configure("Fondo.TFrame", background=c["fondo"])
        e.configure(
            "Titulo.TLabel",
            background=c["fondo"],
            foreground=c["texto"],
            font=self.fuente_titulo,
        )
        e.configure(
            "Suave.TLabel",
            background=c["fondo"],
            foreground=c["suave"],
            font=(FUENTE, TAMANO_PEQUENO),
        )
        e.configure(
            "Pie.TLabel",
            background=c["fondo"],
            foreground=c["texto"],
            font=(FUENTE, TAMANO_PEQUENO),
        )
        e.configure("Panel.TLabelframe", background=c["panel"], bordercolor=c["texto"])
        e.configure(
            "Panel.TLabelframe.Label",
            background=c["panel"],
            foreground=c["texto"],
            font=(FUENTE, TAMANO_PANEL, "bold"),
        )
        e.configure(
            "Panel.TLabel",
            background=c["panel"],
            foreground=c["texto"],
            font=self.fuente,
        )
        e.configure(
            "TSpinbox",
            fieldbackground=c["campo"],
            foreground="#000000",
            arrowsize=TAMANO_FLECHAS,
        )
        e.configure(
            "Primario.TButton",
            background=c["acento"],
            foreground=c["boton_texto"],
            font=(*self.fuente, "bold"),
            padding=(ESPACIO_M, ESPACIO_S + ESPACIO_XS),
        )
        e.map(
            "Primario.TButton",
            background=[("active", c["texto"])],
            foreground=[("active", c["fondo"])],
        )
        e.configure(
            "Secundario.TButton",
            background=c["fondo"],
            foreground=c["texto"],
            font=self.fuente,
            padding=(ESPACIO_S + ESPACIO_XS, ESPACIO_S),
        )
        self.resultado.configure(
            background=c["panel"], foreground=c["texto"], insertbackground=c["texto"]
        )
        self.resultado.tag_configure(
            "titulo",
            font=(FUENTE, TAMANO_APARTADO, "bold"),
            foreground=c["acento"] if self.tema == "emergencia" else c["texto"],
        )
        self.resultado.tag_configure(
            "aviso", foreground=c["aviso"], font=(*self.fuente, "bold")
        )
        self.resultado.tag_configure(
            "error", foreground=c["error"], font=(FUENTE, TAMANO_APARTADO, "bold")
        )


def main() -> None:
    """Arranca la aplicación de escritorio."""
    VentanaCalculadora().mainloop()


if __name__ == "__main__":
    main()
