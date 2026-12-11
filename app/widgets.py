from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from app.theme import Tema


OPCIONES_ORDEN = (
    "ID (más reciente)",
    "ID (más antiguo)",
    "Marca A → Z",
    "Marca Z → A",
    "Año ↑ (más antiguo)",
    "Año ↓ (más nuevo)",
    "Precio venta: mayor primero",
    "Precio venta: menor primero",
    "Costo compra: mayor primero",
    "Costo compra: menor primero",
)


class EncabezadoSeccion(tk.Frame):
    def __init__(
        instancia, contenedor: tk.Widget, titulo: str, subtitulo: str = "", fondo: str = Tema.FONDO
    ) -> None:
        super().__init__(contenedor, bg=fondo)
        tk.Label(instancia, text=titulo, font=Tema.FUENTE_TITULO, bg=fondo, fg=Tema.AZUL_MARINO).pack(
            anchor="w"
        )
        if subtitulo:
            tk.Label(
                instancia, text=subtitulo, font=Tema.FUENTE_CUERPO, bg=fondo, fg=Tema.TEXTO_SECUNDARIO
            ).pack(anchor="w", pady=(3, 0))


class Separador(tk.Frame):
    def __init__(instancia, contenedor: tk.Widget) -> None:
        super().__init__(contenedor, bg=Tema.BORDE, height=1)


class BarraFiltros(tk.Frame):
    def __init__(instancia, contenedor: tk.Widget, al_cambiar) -> None:
        super().__init__(
            contenedor,
            bg=Tema.TARJETA,
            highlightbackground=Tema.BORDE,
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        instancia._al_cambiar = al_cambiar
        instancia._construir()


    def _construir(instancia) -> None:
        instancia._construir_fila0()
        instancia._construir_fila1()
        instancia._construir_fila2()
        instancia.columnconfigure(2, weight=1)

    def _construir_fila0(instancia) -> None:
        """Búsqueda de texto · Marca · Color · Estado"""
        _etiqueta(instancia, "Buscar", 0, 0)
        instancia.variable_busqueda = tk.StringVar()
        busqueda = Tema.entrada(instancia, textvariable=instancia.variable_busqueda, width=28)
        busqueda.grid(row=0, column=1, columnspan=2, sticky="ew", padx=(0, 14))
        instancia.variable_busqueda.trace_add("write", lambda *_: instancia._al_cambiar())

        _etiqueta(instancia, "Marca", 0, 3)
        instancia.variable_marca = tk.StringVar(value="Todas")
        instancia.selector_marcas = ttk.Combobox(
            instancia, textvariable=instancia.variable_marca, width=13, state="readonly"
        )
        instancia.selector_marcas.grid(row=0, column=4, sticky="ew", padx=(0, 14))
        instancia.selector_marcas.bind("<<ComboboxSelected>>", lambda _: instancia._al_cambiar())

        _etiqueta(instancia, "Color", 0, 5)
        instancia.variable_color = tk.StringVar(value="Todos")
        instancia.selector_color = ttk.Combobox(
            instancia, textvariable=instancia.variable_color, width=11, state="readonly"
        )
        instancia.selector_color.grid(row=0, column=6, sticky="ew", padx=(0, 14))
        instancia.selector_color.bind("<<ComboboxSelected>>", lambda _: instancia._al_cambiar())

        _etiqueta(instancia, "Estado", 0, 7)
        instancia.variable_estado = tk.StringVar(value="Todos")
        instancia.selector_estado = ttk.Combobox(
            instancia,
            textvariable=instancia.variable_estado,
            values=("Todos", "En inventario", "Vendido"),
            width=14,
            state="readonly",
        )
        instancia.selector_estado.grid(row=0, column=8, sticky="ew")
        instancia.selector_estado.bind("<<ComboboxSelected>>", lambda _: instancia._al_cambiar())

    def _construir_fila1(instancia) -> None:
        """Año desde/hasta · Precio venta desde/hasta"""
        validar_num = (instancia.register(instancia._validar_numero), "%P")
        validar_anio = (instancia.register(instancia._validar_anio), "%P")

        _etiqueta(instancia, "Año desde / hasta", 1, 0, pady=(10, 0))
        marco_anio = tk.Frame(instancia, bg=Tema.TARJETA)
        marco_anio.grid(row=1, column=1, sticky="w", padx=(0, 14), pady=(10, 0))
        instancia.anio_desde = _entrada_compacta(marco_anio, 6, validar_anio)
        tk.Label(marco_anio, text="–", bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO).pack(side="left", padx=5)
        instancia.anio_hasta = _entrada_compacta(marco_anio, 6, validar_anio)
        instancia.anio_desde.bind("<KeyRelease>", lambda _: instancia._al_cambiar())
        instancia.anio_hasta.bind("<KeyRelease>", lambda _: instancia._al_cambiar())

        _etiqueta(instancia, "Precio venta desde / hasta", 1, 3, pady=(10, 0))
        marco_precio = tk.Frame(instancia, bg=Tema.TARJETA)
        marco_precio.grid(row=1, column=4, columnspan=3, sticky="w", padx=(0, 14), pady=(10, 0))
        instancia.precio_desde = _entrada_compacta(marco_precio, 10, validar_num)
        tk.Label(marco_precio, text="–", bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO).pack(side="left", padx=5)
        instancia.precio_hasta = _entrada_compacta(marco_precio, 10, validar_num)
        instancia.precio_desde.bind("<KeyRelease>", lambda _: instancia._al_cambiar())
        instancia.precio_hasta.bind("<KeyRelease>", lambda _: instancia._al_cambiar())

        Tema.boton(instancia, "Limpiar", accion=instancia.limpiar, variante="discreto").grid(
            row=1, column=8, sticky="e", pady=(10, 0)
        )

    def _construir_fila2(instancia) -> None:
        """Ordenar por · Costo compra desde/hasta"""
        validar_num = (instancia.register(instancia._validar_numero), "%P")

        _etiqueta(instancia, "Ordenar por", 2, 0, pady=(10, 0))
        instancia.variable_orden = tk.StringVar(value=OPCIONES_ORDEN[0])
        selector_orden = ttk.Combobox(
            instancia,
            textvariable=instancia.variable_orden,
            values=OPCIONES_ORDEN,
            width=26,
            state="readonly",
        )
        selector_orden.grid(row=2, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=(10, 0))
        selector_orden.bind("<<ComboboxSelected>>", lambda _: instancia._al_cambiar())

        _etiqueta(instancia, "Costo compra desde / hasta", 2, 3, pady=(10, 0))
        marco_costo = tk.Frame(instancia, bg=Tema.TARJETA)
        marco_costo.grid(row=2, column=4, columnspan=3, sticky="w", padx=(0, 14), pady=(10, 0))
        instancia.costo_desde = _entrada_compacta(marco_costo, 10, validar_num)
        tk.Label(marco_costo, text="–", bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO).pack(side="left", padx=5)
        instancia.costo_hasta = _entrada_compacta(marco_costo, 10, validar_num)
        instancia.costo_desde.bind("<KeyRelease>", lambda _: instancia._al_cambiar())
        instancia.costo_hasta.bind("<KeyRelease>", lambda _: instancia._al_cambiar())


    @staticmethod
    def _validar_anio(valor: str) -> bool:
        return not valor or (valor.isascii() and valor.isdigit() and len(valor) <= 4)

    @staticmethod
    def _validar_numero(valor: str) -> bool:
        if not valor:
            return True
        valor = valor.replace(",", "").replace(".", "")
        return valor.isdigit() and len(valor) <= 12


    def llenar_opciones(instancia, marcas_disponibles: list[str], colores: list[str]) -> None:
        marca_actual = instancia.variable_marca.get()
        color_actual = instancia.variable_color.get()
        opciones_marcas = ["Todas", *sorted(set(marcas_disponibles), key=str.casefold)]
        opciones_color = ["Todos", *sorted(set(colores), key=str.casefold)]
        instancia.selector_marcas["values"] = opciones_marcas
        instancia.selector_color["values"] = opciones_color
        instancia.variable_marca.set(marca_actual if marca_actual in opciones_marcas else "Todas")
        instancia.variable_color.set(color_actual if color_actual in opciones_color else "Todos")

    def obtener_filtros(instancia) -> dict[str, str]:
        return {
            "busqueda":     instancia.variable_busqueda.get().strip().casefold(),
            "marca":        instancia.variable_marca.get(),
            "color":        instancia.variable_color.get(),
            "estado":       instancia.variable_estado.get(),
            "anio_desde":   instancia.anio_desde.get().strip(),
            "anio_hasta":   instancia.anio_hasta.get().strip(),
            "precio_desde": instancia.precio_desde.get().strip(),
            "precio_hasta": instancia.precio_hasta.get().strip(),
            "costo_desde":  instancia.costo_desde.get().strip(),
            "costo_hasta":  instancia.costo_hasta.get().strip(),
            "orden":        instancia.variable_orden.get(),
        }

    def limpiar(instancia) -> None:
        instancia.variable_busqueda.set("")
        instancia.variable_marca.set("Todas")
        instancia.variable_color.set("Todos")
        instancia.variable_estado.set("Todos")
        instancia.variable_orden.set(OPCIONES_ORDEN[0])
        for campo in (
            instancia.anio_desde, instancia.anio_hasta,
            instancia.precio_desde, instancia.precio_hasta,
            instancia.costo_desde, instancia.costo_hasta,
        ):
            campo.delete(0, "end")
        instancia._al_cambiar()



def _etiqueta(contenedor, texto, fila, columna, pady=0):
    tk.Label(
        contenedor,
        text=texto,
        font=Tema.FUENTE_ETIQUETA,
        bg=Tema.TARJETA,
        fg=Tema.AZUL_MARINO,
    ).grid(row=fila, column=columna, sticky="w", padx=(0, 7), pady=pady)


def _entrada_compacta(contenedor, ancho, validar):
    entrada = Tema.entrada(contenedor, width=ancho, validate="key", validatecommand=validar)
    entrada.pack(side="left")
    return entrada


class BarraLateral(tk.Frame):
    ELEMENTOS_MENU = (
        ("Inicio", "inicio"),
        ("Vehículos", "vehiculos"),
        ("Registrar vehículo", "registro"),
        ("Informes", "informes"),
    )

    def __init__(instancia, contenedor: tk.Widget, al_navegar) -> None:
        super().__init__(contenedor, bg=Tema.BARRA_LATERAL, width=220)
        instancia.pack_propagate(False)
        instancia._al_navegar = al_navegar
        instancia._botones: dict[str, tk.Frame] = {}
        instancia._activo = ""
        instancia._construir()

    def _construir(instancia) -> None:
        encabezado = tk.Frame(instancia, bg=Tema.BARRA_LATERAL, padx=22, pady=25)
        encabezado.pack(fill="x")
        tk.Label(
            encabezado,
            text="Gestor de Vehículos",
            font=("Segoe UI", 13, "bold"),
            bg=Tema.BARRA_LATERAL,
            fg="white",
        ).pack(anchor="w")
        tk.Frame(instancia, bg="#2D3F5A", height=1).pack(fill="x", padx=16, pady=(0, 14))

        for etiqueta, clave in instancia.ELEMENTOS_MENU:
            marco = tk.Frame(instancia, bg=Tema.BARRA_LATERAL, cursor="hand2")
            marco.pack(fill="x", padx=10, pady=3)
            interior = tk.Frame(marco, bg=Tema.BARRA_LATERAL, padx=14, pady=12)
            interior.pack(fill="x")
            texto = tk.Label(
                interior,
                text=etiqueta,
                font=("Segoe UI", 10, "bold"),
                bg=Tema.BARRA_LATERAL,
                fg="#CBD5E1",
            )
            texto.pack(side="left")
            instancia._botones[clave] = marco
            for control in (marco, interior, texto):
                control.bind("<Button-1>", lambda _, k=clave: instancia._navegar(k))
                control.bind(
                    "<Enter>",
                    lambda _, f=marco, i=interior, t=texto: instancia._resaltar(f, i, t, True),
                )
                control.bind(
                    "<Leave>",
                    lambda _, f=marco, i=interior, t=texto: instancia._resaltar(f, i, t, False),
                )

    def _navegar(instancia, clave: str) -> None:
        instancia.marcar_activo(clave)
        instancia._al_navegar(clave)

    def _resaltar(
        instancia, marco: tk.Frame, interior: tk.Frame, etiqueta: tk.Label, al_entrar: bool
    ) -> None:
        if marco is instancia._botones.get(instancia._activo):
            return
        color = Tema.BARRA_LATERAL_RESALTADA if al_entrar else Tema.BARRA_LATERAL
        marco.configure(bg=color)
        interior.configure(bg=color)
        etiqueta.configure(bg=color)

    def marcar_activo(instancia, clave: str) -> None:
        instancia._activo = clave
        for clave_elemento, marco in instancia._botones.items():
            color = (
                Tema.BARRA_LATERAL_SELECCIONADA
                if clave_elemento == clave
                else Tema.BARRA_LATERAL
            )
            marco.configure(bg=color)
            for elemento_hijo in marco.winfo_children():
                elemento_hijo.configure(bg=color)
                for etiqueta in elemento_hijo.winfo_children():
                    etiqueta.configure(
                        bg=color,
                        fg="white" if clave_elemento == clave else "#CBD5E1",
                    )
