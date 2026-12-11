from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from app.theme import Tema
from app.widgets import OPCIONES_ORDEN, BarraFiltros, EncabezadoSeccion, Separador
from app.views.form import FormularioVehiculo
from Backend import Vehiculo

_MAPA_ORDEN: dict[str, tuple[str, bool]] = {
    OPCIONES_ORDEN[0]: ("id",           True),   
    OPCIONES_ORDEN[1]: ("id",           False),  
    OPCIONES_ORDEN[2]: ("marca",        False),  
    OPCIONES_ORDEN[3]: ("marca",        True),   
    OPCIONES_ORDEN[4]: ("año",          False),  
    OPCIONES_ORDEN[5]: ("año",          True),   
    OPCIONES_ORDEN[6]: ("precio_venta", True),   
    OPCIONES_ORDEN[7]: ("precio_venta", False),  
    OPCIONES_ORDEN[8]: ("costo_compra", True),   
    OPCIONES_ORDEN[9]: ("costo_compra", False),  
}

_CLAVES_ORDEN = {
    "id":           lambda v: v.id,
    "marca":        lambda v: v.marca.casefold(),
    "modelo":       lambda v: v.modelo.casefold(),
    "año":          lambda v: v.año,
    "color":        lambda v: v.color.casefold(),
    "matricula":    lambda v: v.matricula.casefold(),
    "estado":       lambda v: v.estado,
    "costo_compra": lambda v: v.costo_compra or 0,
    "precio_venta": lambda v: v.precio_venta or 0,
}


class VistaVehiculos(tk.Frame):
    def __init__(instancia, contenedor: tk.Widget, panel) -> None:
        super().__init__(contenedor, bg=Tema.FONDO)
        instancia.panel = panel
        instancia.repositorio = panel.repositorio
        instancia._vehiculos: list[Vehiculo] = []
        instancia._columna_orden = "id"
        instancia._orden_inverso = True
        instancia._construir()
        instancia.actualizar_vista()

    def _construir(instancia) -> None:
        encabezado = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=22)
        encabezado.pack(fill="x")
        EncabezadoSeccion(
            encabezado,
            "Vehículos registrados",
            "Busca, filtra y actualiza la información de cada vehículo.",
        ).pack(side="left")
        Tema.boton(
            encabezado,
            "Registrar vehículo",
            accion=lambda: instancia.panel.navegar("registro"),
        ).pack(side="right", pady=6)
        Separador(instancia).pack(fill="x", padx=34)

        contenedor_filtros = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=16)
        contenedor_filtros.pack(fill="x")
        instancia.filtros = BarraFiltros(contenedor_filtros, instancia._aplicar_filtros)
        instancia.filtros.pack(fill="x")

        instancia.etiqueta_cantidad = tk.Label(
            instancia,
            text="",
            font=Tema.FUENTE_PEQUENA,
            bg=Tema.FONDO,
            fg=Tema.TEXTO_SECUNDARIO,
            anchor="w",
        )
        instancia.etiqueta_cantidad.pack(fill="x", padx=36, pady=(0, 6))

        tarjeta_tabla = Tema.tarjeta(instancia)
        tarjeta_tabla.pack(fill="both", expand=True, padx=34, pady=(0, 12))
        columnas = (
            "id", "marca", "modelo", "año", "color", "matricula",
            "estado", "costo_compra", "precio_venta",
        )
        instancia.tabla = ttk.Treeview(
            tarjeta_tabla,
            columns=columnas,
            show="headings",
            selectmode="browse",
        )
        datos_columnas = (
            ("id",           "ID",           55),
            ("marca",        "Marca",       150),
            ("modelo",       "Modelo",      170),
            ("año",          "Año",          80),
            ("color",        "Color",       120),
            ("matricula",    "Matrícula",   150),
            ("estado",       "Estado",      115),
            ("costo_compra", "Costo compra",115),
            ("precio_venta", "Precio venta",115),
        )
        for columna, encabezado_columna, ancho in datos_columnas:
            instancia.tabla.heading(
                columna,
                text=encabezado_columna,
                command=lambda c=columna: instancia._ordenar_columna(c),
            )
            instancia.tabla.column(columna, width=ancho, minwidth=55, anchor="center")

        vertical   = ttk.Scrollbar(tarjeta_tabla, orient="vertical",   command=instancia.tabla.yview)
        horizontal = ttk.Scrollbar(tarjeta_tabla, orient="horizontal",  command=instancia.tabla.xview)
        instancia.tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        instancia.tabla.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vertical.grid(  row=0, column=1, sticky="ns",  padx=(0, 8), pady=(8, 0))
        horizontal.grid(row=1, column=0, sticky="ew",  padx=(8, 0), pady=(0, 8))
        tarjeta_tabla.rowconfigure(0, weight=1)
        tarjeta_tabla.columnconfigure(0, weight=1)
        instancia.tabla.tag_configure("alterno", background="#F6F9FC")
        instancia.tabla.bind("<Double-1>", lambda _: instancia._editar_seleccionado())

        acciones = tk.Frame(instancia, bg=Tema.FONDO, padx=34)
        acciones.pack(fill="x", pady=(0, 20))
        Tema.boton(acciones, "Editar",       accion=instancia._editar_seleccionado,   variante="principal").pack(side="left", padx=(0, 8))
        Tema.boton(acciones, "Eliminar",     accion=instancia._eliminar_seleccionado, variante="peligro").pack(side="left",  padx=(0, 8))
        Tema.boton(acciones, "Ver detalles", accion=instancia._ver_detalle,           variante="secundario").pack(side="left")
        Tema.boton(acciones, "Actualizar",   accion=instancia.actualizar_vista,       variante="discreto").pack(side="right")


    def actualizar_vista(instancia) -> None:
        try:
            instancia._vehiculos = instancia.repositorio.obtener_todos()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudo cargar el listado: {error}",
                parent=instancia,
            )
            return
        instancia.filtros.llenar_opciones(
            [v.marca for v in instancia._vehiculos],
            [v.color for v in instancia._vehiculos],
        )
        instancia._aplicar_filtros()


    def _aplicar_filtros(instancia) -> None:
        f = instancia.filtros.obtener_filtros()
        resultados = instancia._vehiculos

        if f["busqueda"]:
            q = f["busqueda"]
            resultados = [
                v for v in resultados
                if q in " ".join((
                    v.marca, v.modelo, str(v.año), v.color, v.matricula, v.estado,
                    str(v.costo_compra) if v.costo_compra is not None else "",
                    str(v.precio_venta) if v.precio_venta is not None else "",
                )).casefold()
            ]

        marca = f["marca"]
        if marca and marca != "Todas":
            resultados = [v for v in resultados if v.marca.casefold() == marca.casefold()]

        color = f["color"]
        if color and color != "Todos":
            resultados = [v for v in resultados if v.color.casefold() == color.casefold()]

        estado = f["estado"]
        if estado and estado != "Todos":
            resultados = [v for v in resultados if v.estado == estado]

        error_msg, resultados = instancia._aplicar_rangos(f, resultados)
        if error_msg is not None:
            instancia._mostrar_error_filtro(error_msg)
            return

        orden_txt = f["orden"]
        if orden_txt in _MAPA_ORDEN:
            clave, inverso = _MAPA_ORDEN[orden_txt]
        else:
            clave, inverso = instancia._columna_orden, instancia._orden_inverso

        resultados = sorted(resultados, key=_CLAVES_ORDEN[clave], reverse=inverso)
        instancia._llenar_tabla(resultados)
        instancia.etiqueta_cantidad.configure(
            text=f"{len(resultados)} vehículo(s) mostrado(s) · {len(instancia._vehiculos)} en total"
        )

    def _aplicar_rangos(instancia, f: dict, resultados: list) -> tuple | None:
        """Aplica todos los filtros de rango. Devuelve (mensaje, []) en error o (None, lista)."""
        try:
            anio_desde  = int(f["anio_desde"])  if f["anio_desde"]  else None
            anio_hasta  = int(f["anio_hasta"])   if f["anio_hasta"]  else None
            precio_desde = float(f["precio_desde"].replace(",", "")) if f["precio_desde"] else None
            precio_hasta = float(f["precio_hasta"].replace(",", "")) if f["precio_hasta"] else None
            costo_desde  = float(f["costo_desde"].replace(",", ""))  if f["costo_desde"]  else None
            costo_hasta  = float(f["costo_hasta"].replace(",", ""))  if f["costo_hasta"]  else None
        except ValueError:
            return ("Revisa los valores de los rangos: solo números.", [])

        if anio_desde  is not None and anio_hasta  is not None and anio_desde  > anio_hasta:
            return ("El año inicial no puede superar al año final.", [])
        if precio_desde is not None and precio_hasta is not None and precio_desde > precio_hasta:
            return ("El precio mínimo no puede superar al máximo.", [])
        if costo_desde  is not None and costo_hasta  is not None and costo_desde  > costo_hasta:
            return ("El costo mínimo no puede superar al máximo.", [])

        if anio_desde  is not None:
            resultados = [v for v in resultados if v.año >= anio_desde]
        if anio_hasta  is not None:
            resultados = [v for v in resultados if v.año <= anio_hasta]
        if precio_desde is not None:
            resultados = [v for v in resultados if v.precio_venta is not None and v.precio_venta >= precio_desde]
        if precio_hasta is not None:
            resultados = [v for v in resultados if v.precio_venta is not None and v.precio_venta <= precio_hasta]
        if costo_desde  is not None:
            resultados = [v for v in resultados if v.costo_compra is not None and v.costo_compra >= costo_desde]
        if costo_hasta  is not None:
            resultados = [v for v in resultados if v.costo_compra is not None and v.costo_compra <= costo_hasta]

        return (None, resultados)

    def _ordenar_columna(instancia, columna: str) -> None:
        """Clic en encabezado de columna: alterna dirección y aplica."""
        if instancia._columna_orden == columna:
            instancia._orden_inverso = not instancia._orden_inverso
        else:
            instancia._columna_orden = columna
            instancia._orden_inverso = False
        instancia.filtros.variable_orden.set(OPCIONES_ORDEN[0])  
        instancia._aplicar_filtros()


    def _mostrar_error_filtro(instancia, mensaje: str) -> None:
        instancia.tabla.delete(*instancia.tabla.get_children())
        instancia.etiqueta_cantidad.configure(text=mensaje, fg=Tema.ROJO)

    def _llenar_tabla(instancia, vehiculos: list[Vehiculo]) -> None:
        instancia.etiqueta_cantidad.configure(fg=Tema.TEXTO_SECUNDARIO)
        instancia.tabla.delete(*instancia.tabla.get_children())
        for indice, vehiculo in enumerate(vehiculos):
            instancia.tabla.insert(
                "",
                "end",
                iid=str(vehiculo.id),
                values=(
                    vehiculo.id,
                    vehiculo.marca,
                    vehiculo.modelo or "Pendiente",
                    vehiculo.año,
                    vehiculo.color,
                    vehiculo.matricula,
                    vehiculo.estado,
                    f"{vehiculo.costo_compra:,.2f}" if vehiculo.costo_compra is not None else "—",
                    f"{vehiculo.precio_venta:,.2f}"  if vehiculo.precio_venta  is not None else "—",
                ),
                tags=("alterno",) if indice % 2 else (),
            )


    def _vehiculo_seleccionado(instancia) -> Vehiculo | None:
        seleccion = instancia.tabla.selection()
        if not seleccion:
            messagebox.showwarning(
                "Selecciona un vehículo",
                "Selecciona un vehículo de la lista para continuar.",
                parent=instancia,
            )
            return None
        try:
            return instancia.repositorio.obtener_por_id(int(seleccion[0]))
        except (LookupError, sqlite3.Error) as error:
            messagebox.showerror("No se pudo abrir el vehículo", str(error), parent=instancia)
            instancia.actualizar_vista()
            return None

    def _editar_seleccionado(instancia) -> None:
        vehiculo = instancia._vehiculo_seleccionado()
        if vehiculo is None:
            return
        ventana = tk.Toplevel(instancia)
        ventana.title("Editar vehículo")
        ventana.geometry("900x700")
        ventana.minsize(760, 640)
        ventana.configure(bg=Tema.FONDO)
        ventana.transient(instancia.winfo_toplevel())
        ventana.grab_set()
        FormularioVehiculo(
            ventana,
            instancia.panel,
            vehiculo=vehiculo,
            al_guardar=lambda: (ventana.destroy(), instancia.actualizar_vista()),
        ).pack(fill="both", expand=True)

    def _eliminar_seleccionado(instancia) -> None:
        vehiculo = instancia._vehiculo_seleccionado()
        if vehiculo is None:
            return
        confirmado = messagebox.askyesno(
            "Confirmar eliminación",
            (
                f"¿Eliminar {vehiculo.marca} {vehiculo.modelo} "
                f"({vehiculo.matricula})?\nEsta acción no se puede deshacer."
            ),
            parent=instancia,
        )
        if not confirmado:
            return
        try:
            instancia.repositorio.eliminar(vehiculo.id)
        except (LookupError, sqlite3.Error) as error:
            messagebox.showerror("No se pudo eliminar", str(error), parent=instancia)
            return
        instancia.actualizar_vista()

    def _ver_detalle(instancia) -> None:
        vehiculo = instancia._vehiculo_seleccionado()
        if vehiculo is None:
            return
        VentanaDetalle(instancia, vehiculo)


class VentanaDetalle(tk.Toplevel):
    def __init__(instancia, contenedor: tk.Widget, vehiculo: Vehiculo) -> None:
        super().__init__(contenedor)
        instancia.title("Detalle del vehículo")
        instancia.geometry("500x540")
        instancia.resizable(False, False)
        instancia.configure(bg=Tema.FONDO)
        instancia.transient(contenedor.winfo_toplevel())
        instancia.grab_set()

        tarjeta = Tema.tarjeta(instancia, padx=26, pady=24)
        tarjeta.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(
            tarjeta,
            text=f"{vehiculo.marca} {vehiculo.modelo}",
            font=Tema.FUENTE_TITULO,
            bg=Tema.TARJETA,
            fg=Tema.AZUL_MARINO,
            wraplength=350,
        ).pack(anchor="w", pady=(0, 16))
        Separador(tarjeta).pack(fill="x", pady=(0, 14))
        for etiqueta, valor in (
            ("Matrícula",      vehiculo.matricula),
            ("Marca",          vehiculo.marca),
            ("Modelo",         vehiculo.modelo or "Pendiente de actualizar"),
            ("Año",            str(vehiculo.año)),
            ("Color",          vehiculo.color),
            ("Estado",         vehiculo.estado),
            ("Costo de compra",
                f"{vehiculo.costo_compra:,.2f}" if vehiculo.costo_compra is not None else "No registrado"),
            ("Fecha de compra", vehiculo.fecha_compra or "No registrada"),
            ("Precio de venta",
                f"{vehiculo.precio_venta:,.2f}" if vehiculo.precio_venta is not None else "No registrado"),
            ("Fecha de venta",  vehiculo.fecha_venta or "No registrada"),
        ):
            fila = tk.Frame(tarjeta, bg=Tema.TARJETA)
            fila.pack(fill="x", pady=6)
            tk.Label(fila, text=etiqueta, font=Tema.FUENTE_ETIQUETA,
                     bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO, width=12, anchor="w").pack(side="left")
            tk.Label(fila, text=valor, font=Tema.FUENTE_CUERPO,
                     bg=Tema.TARJETA, fg=Tema.TEXTO).pack(side="left")
        Tema.boton(tarjeta, "Cerrar", accion=instancia.destroy, variante="secundario").pack(anchor="e", pady=(18, 0))
