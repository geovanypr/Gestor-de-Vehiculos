from __future__ import annotations

import sqlite3
import tkinter as tk
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Literal

from app.theme import Tema
from app.exporters import exportar_contabilidad_hoja, exportar_informe_pdf
from app.widgets import EncabezadoSeccion, Separador
from Backend import ResumenContable, Vehiculo

MetricaInforme = tuple[str, int | Decimal, str, bool]


class VistaInformes(tk.Frame):
    def __init__(instancia, contenedor: tk.Widget, panel) -> None:
        super().__init__(contenedor, bg=Tema.FONDO)
        instancia.panel = panel
        instancia.repositorio = panel.repositorio
        instancia._construir()

    def _construir(instancia) -> None:
        instancia._construir_encabezado()

        try:
            vehiculos = instancia.repositorio.obtener_todos()
            resumen = instancia.repositorio.resumen_contable()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudo generar el informe: {error}",
                parent=instancia,
            )
            return

        instancia._construir_resumen(vehiculos, resumen)
        instancia._construir_informe_vehiculos(vehiculos)

    def _construir_encabezado(instancia) -> None:
        encabezado = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=22)
        encabezado.pack(fill="x")
        EncabezadoSeccion(
            encabezado,
            "Informes e inventario",
            "Resumen operativo de existencias, compras y ventas registradas.",
        ).pack(side="left")
        Separador(instancia).pack(fill="x", padx=34)

        acciones = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=12)
        acciones.pack(fill="x")
        Tema.boton(
            acciones,
            "Exportar PDF",
            variante="secundario",
            accion=instancia._exportar_pdf,
        ).pack(side="right", padx=(8, 0))
        Tema.boton(
            acciones,
            "Contabilidad Excel",
            variante="exito",
            accion=instancia._exportar_hoja_calculo,
        ).pack(side="right", padx=(8, 0))
        Tema.boton(
            acciones,
            "Actualizar",
            variante="discreto",
            accion=lambda: instancia.panel.navegar("informes"),
        ).pack(side="right")

    def _construir_resumen(
        instancia, vehiculos: list[Vehiculo], resumen: ResumenContable
    ) -> None:
        metricas: tuple[MetricaInforme, ...] = (
            ("Vehículos registrados", len(vehiculos), Tema.AZUL, False),
            ("En inventario", resumen.cantidad_inventario, Tema.VERDE, False),
            ("Vendidos", resumen.cantidad_vendidos, Tema.AMBAR, False),
            ("Valor registrado del inventario", resumen.costo_inventario, Tema.AZUL, True),
            ("Ingresos por ventas", resumen.ingresos_ventas, Tema.VERDE, True),
            ("Ganancia bruta registrada", resumen.ganancia_bruta, Tema.AMBAR, True),
        )
        marco_metricas = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=18)
        marco_metricas.pack(fill="x")
        for columna, metrica in enumerate(metricas):
            instancia._tarjeta_metrica(marco_metricas, columna, metrica)

        instancia._construir_aviso_incompletos(resumen.registros_incompletos)
        instancia._construir_nota_contable()

    def _construir_aviso_incompletos(instancia, registros_incompletos: int) -> None:
        if not registros_incompletos:
            return
        aviso = tk.Frame(
            instancia,
            bg=Tema.AMBAR_CLARO,
            highlightbackground=Tema.AMBAR,
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        aviso.pack(fill="x", padx=34, pady=(0, 12))
        tk.Label(
            aviso,
            text=(
                f"{registros_incompletos} vehículo(s) no tienen todos los "
                "datos de compra/venta. Los totales reflejan únicamente los "
                "importes registrados."
            ),
            font=Tema.FUENTE_CUERPO,
            bg=Tema.AMBAR_CLARO,
            fg=Tema.AMBAR,
            wraplength=850,
            justify="left",
        ).pack(anchor="w")

    def _construir_nota_contable(instancia) -> None:
        nota = tk.Label(
            instancia,
            text=(
                "La ganancia bruta es el precio de venta menos el costo de compra "
                "de los vehículos vendidos. Usa la misma moneda en todos los importes."
            ),
            font=Tema.FUENTE_PEQUENA,
            bg=Tema.FONDO,
            fg=Tema.TEXTO_SECUNDARIO,
            wraplength=900,
            justify="left",
        )
        nota.pack(anchor="w", padx=36, pady=(0, 8))

    def _exportar_pdf(instancia) -> None:
        instancia._seleccionar_destino_exportacion("PDF")

    def _exportar_hoja_calculo(instancia) -> None:
        instancia._seleccionar_destino_exportacion("Excel")

    def _seleccionar_destino_exportacion(instancia, tipo_archivo: Literal["PDF", "Excel"]) -> None:
        if tipo_archivo == "PDF":
            titulo = "Guardar informe en PDF"
            extension = ".pdf"
            archivo_inicial = "informe_vehiculos.pdf"
            descripcion_archivo = "Documento PDF"
            exportador = exportar_informe_pdf
        else:
            titulo = "Guardar contabilidad en Excel"
            extension = ".xlsx"
            archivo_inicial = "contabilidad_vehiculos.xlsx"
            descripcion_archivo = "Libro de Excel"
            exportador = exportar_contabilidad_hoja

        destino = filedialog.asksaveasfilename(
            parent=instancia,
            title=titulo,
            defaultextension=extension,
            initialfile=archivo_inicial,
            filetypes=((descripcion_archivo, f"*{extension}"),),
        )
        if destino:
            instancia._exportar(destino, exportador, tipo_archivo)

    def _exportar(
        instancia,
        destino: str,
        exportador: Callable[
            [str | Path, list[Vehiculo], ResumenContable], None
        ],
        tipo_archivo: str,
    ) -> None:
        try:
            vehiculos = instancia.repositorio.obtener_todos()
            resumen = instancia.repositorio.resumen_contable()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudieron cargar los datos para exportar: {error}",
                parent=instancia,
            )
            return

        try:
            exportador(destino, vehiculos, resumen)
        except ImportError:
            messagebox.showerror(
                "Dependencia no instalada",
                "Instala las dependencias del proyecto con: "
                "python -m pip install -r requirements.txt",
                parent=instancia,
            )
        except (OSError, UnicodeError, ValueError) as error:
            messagebox.showerror(
                "Error al exportar",
                f"No se pudo guardar el archivo {tipo_archivo}: {error}",
                parent=instancia,
            )
        else:
            messagebox.showinfo(
                "Exportación completada",
                f"El archivo {tipo_archivo} se guardó correctamente en:\n{Path(destino)}",
                parent=instancia,
            )

    @staticmethod
    def _tarjeta_metrica(
        contenedor: tk.Frame,
        columna: int,
        metrica: MetricaInforme,
    ) -> None:
        etiqueta, valor, acento, es_importe = metrica
        tarjeta = Tema.tarjeta(contenedor, padx=14, pady=13)
        tarjeta.grid(row=columna // 3, column=columna % 3, sticky="nsew", padx=5, pady=5)
        tk.Frame(tarjeta, bg=acento, width=4).pack(
            side="left", fill="y", padx=(0, 10)
        )
        cuerpo = tk.Frame(tarjeta, bg=Tema.TARJETA)
        cuerpo.pack(side="left", fill="both", expand=True)
        valor_mostrado = f"{valor:,.2f}" if es_importe else str(valor)
        tk.Label(
            cuerpo,
            text=valor_mostrado,
            font=("Segoe UI", 17, "bold"),
            bg=Tema.TARJETA,
            fg=Tema.AZUL_MARINO,
        ).pack(anchor="w")
        tk.Label(
            cuerpo,
            text=etiqueta,
            font=Tema.FUENTE_PEQUENA,
            bg=Tema.TARJETA,
            fg=Tema.TEXTO_SECUNDARIO,
            wraplength=210,
        ).pack(anchor="w")
        contenedor.columnconfigure(columna % 3, weight=1)

    def _construir_informe_vehiculos(instancia, vehiculos: list[Vehiculo]) -> None:
        seccion = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=8)
        seccion.pack(fill="x")
        tk.Label(
            seccion,
            text="Detalle por vehículo",
            font=Tema.FUENTE_SUBTITULO,
            bg=Tema.FONDO,
            fg=Tema.AZUL_MARINO,
        ).pack(anchor="w")

        tarjeta = Tema.tarjeta(instancia)
        tarjeta.pack(fill="both", expand=True, padx=34, pady=(0, 22))
        columnas = (
            "vehiculo",
            "matricula",
            "estado",
            "costo",
            "fecha_compra",
            "venta",
            "fecha_venta",
            "ganancia",
        )
        encabezados = (
            ("vehiculo", "Vehículo", 180),
            ("matricula", "Matrícula", 120),
            ("estado", "Estado", 110),
            ("costo", "Costo compra", 115),
            ("fecha_compra", "Fecha compra", 110),
            ("venta", "Precio venta", 115),
            ("fecha_venta", "Fecha venta", 110),
            ("ganancia", "Ganancia bruta", 120),
        )
        tabla = ttk.Treeview(tarjeta, columns=columnas, show="headings", height=12)
        for columna, encabezado_columna, ancho in encabezados:
            tabla.heading(columna, text=encabezado_columna)
            tabla.column(columna, width=ancho, minwidth=75, anchor="center")
        vertical = ttk.Scrollbar(tarjeta, orient="vertical", command=tabla.yview)
        horizontal = ttk.Scrollbar(tarjeta, orient="horizontal", command=tabla.xview)
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tabla.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vertical.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=(8, 0))
        horizontal.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 8))
        tarjeta.rowconfigure(0, weight=1)
        tarjeta.columnconfigure(0, weight=1)
        tabla.tag_configure("vendido", foreground=Tema.AMBAR)
        tabla.tag_configure("inventario", foreground=Tema.VERDE)

        for vehiculo in vehiculos:
            ganancia = None
            if vehiculo.costo_compra is not None and vehiculo.precio_venta is not None:
                ganancia = Decimal(str(vehiculo.precio_venta)) - Decimal(
                    str(vehiculo.costo_compra)
                )
            tabla.insert(
                "",
                "end",
                values=(
                    f"{vehiculo.marca} {vehiculo.modelo}",
                    vehiculo.matricula,
                    vehiculo.estado,
                    instancia._formatear_importe(vehiculo.costo_compra),
                    vehiculo.fecha_compra or "—",
                    instancia._formatear_importe(vehiculo.precio_venta),
                    vehiculo.fecha_venta or "—",
                    f"{ganancia:,.2f}" if ganancia is not None else "—",
                ),
                tags=("vendido" if vehiculo.estado == "Vendido" else "inventario",),
            )

    @staticmethod
    def _formatear_importe(valor: float | None) -> str:
        return f"{valor:,.2f}" if valor is not None else "—"
