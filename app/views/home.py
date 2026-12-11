from __future__ import annotations

import sqlite3
import tkinter as tk
from collections import Counter
from tkinter import messagebox, ttk

from app.theme import Tema
from app.widgets import EncabezadoSeccion, Separador

COLORES_GRAFICA = (
    "#2563EB",
    "#16A34A",
    "#D97706",
    "#7C3AED",
    "#0891B2",
    "#94A3B8",
)

class VistaInicio(tk.Frame):
    def __init__(instancia, contenedor: tk.Widget, panel) -> None:
        super().__init__(contenedor, bg=Tema.FONDO)
        instancia.panel = panel
        instancia._construir()

    def _construir(instancia) -> None:
        encabezado = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=24)
        encabezado.pack(fill="x")
        EncabezadoSeccion(
            encabezado,
            "Registro de vehículos",
            "Consulta de un vistazo los vehículos que tienes registrados.",
        ).pack(side="left")
        Tema.boton(
            encabezado,
            "＋  Registrar vehículo",
            accion=lambda: instancia.panel.navegar("registro"),
        ).pack(side="right", pady=5)

        Separador(instancia).pack(fill="x", padx=34)

        try:
            vehiculos = instancia.panel.repositorio.obtener_todos()
        except sqlite3.Error as error:
            messagebox.showerror(
                "Error de base de datos",
                f"No se pudieron cargar los vehículos: {error}",
                parent=instancia,
            )
            return

        etiquetas_marcas: dict[str, str] = {}
        for vehiculo in vehiculos:
            etiquetas_marcas.setdefault(vehiculo.marca.casefold(), vehiculo.marca)
        total = len(vehiculos)
        cantidad_marcas = len(etiquetas_marcas)
        cantidad_modelos = len(
            {vehiculo.modelo.casefold() for vehiculo in vehiculos if vehiculo.modelo}
        )
        instancia._construir_resumen(total, cantidad_marcas, cantidad_modelos)

        conteo_marcas = Counter(vehiculo.marca.casefold() for vehiculo in vehiculos)
        instancia._datos_marcas = [
            (etiquetas_marcas[clave], cantidad)
            for clave, cantidad in sorted(
                conteo_marcas.items(), key=lambda elemento: (-elemento[1], etiquetas_marcas[elemento[0]])
            )
        ]
        instancia._datos_anios = sorted(Counter(vehiculo.año for vehiculo in vehiculos).items())[
            -8:
        ]
        instancia._construir_graficos()
        instancia._construir_vehiculos_recientes(vehiculos)

    def _construir_resumen(instancia, total: int, cantidad_marcas: int, cantidad_modelos: int) -> None:
        resumen = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=18)
        resumen.pack(fill="x")
        metricas = (
            ("Vehículos registrados", total, Tema.AZUL),
            ("Marcas diferentes", cantidad_marcas, Tema.VERDE),
            ("Modelos registrados", cantidad_modelos, Tema.AMBAR),
        )
        for columna, (etiqueta, valor, acento) in enumerate(metricas):
            tarjeta = Tema.tarjeta(resumen, padx=20, pady=15)
            tarjeta.grid(row=0, column=columna, padx=(0, 14), sticky="nsew")
            tk.Frame(tarjeta, bg=acento, width=4).pack(
                side="left", fill="y", padx=(0, 14)
            )
            texto = tk.Frame(tarjeta, bg=Tema.TARJETA)
            texto.pack(side="left", fill="both", expand=True)
            tk.Label(
                texto,
                text=str(valor),
                font=("Segoe UI", 22, "bold"),
                bg=Tema.TARJETA,
                fg=Tema.AZUL_MARINO,
            ).pack(anchor="w")
            tk.Label(
                texto,
                text=etiqueta,
                font=Tema.FUENTE_PEQUENA,
                bg=Tema.TARJETA,
                fg=Tema.TEXTO_SECUNDARIO,
            ).pack(anchor="w")
            resumen.columnconfigure(columna, weight=1)

    def _construir_graficos(instancia) -> None:
        graficos = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=4)
        graficos.pack(fill="x")

        tarjeta_marcas = Tema.tarjeta(graficos, padx=16, pady=12)
        tarjeta_marcas.pack(side="left", fill="both", expand=True, padx=(0, 8))
        tk.Label(
            tarjeta_marcas,
            text="Vehículos por marca",
            font=Tema.FUENTE_SUBTITULO,
            bg=Tema.TARJETA,
            fg=Tema.AZUL_MARINO,
        ).pack(anchor="w", pady=(0, 6))
        instancia.grafico_marcas = tk.Canvas(
            tarjeta_marcas, height=190, bg=Tema.TARJETA, highlightthickness=0
        )
        instancia.grafico_marcas.pack(fill="both", expand=True)
        instancia.grafico_marcas.bind("<Configure>", instancia._dibujar_grafico_marcas)

        tarjeta_anio = Tema.tarjeta(graficos, padx=16, pady=12)
        tarjeta_anio.pack(side="left", fill="both", expand=True, padx=(8, 0))
        tk.Label(
            tarjeta_anio,
            text="Registros por año · últimos 8 años con actividad",
            font=Tema.FUENTE_SUBTITULO,
            bg=Tema.TARJETA,
            fg=Tema.AZUL_MARINO,
        ).pack(anchor="w", pady=(0, 6))
        instancia.grafico_anio = tk.Canvas(
            tarjeta_anio, height=190, bg=Tema.TARJETA, highlightthickness=0
        )
        instancia.grafico_anio.pack(fill="both", expand=True)
        instancia.grafico_anio.bind("<Configure>", instancia._dibujar_grafico_anios)

    def _dibujar_grafico_marcas(instancia, evento: tk.Event) -> None:
        lienzo = instancia.grafico_marcas
        lienzo.delete("all")
        ancho, alto = evento.width, evento.height
        if ancho < 100 or alto < 80:
            return
        if not instancia._datos_marcas:
            instancia._dibujar_vacio(lienzo, ancho, alto)
            return

        elementos = instancia._datos_marcas[:5]
        restante = sum(cantidad for _, cantidad in instancia._datos_marcas[5:])
        if restante:
            elementos.append(("Otras", restante))
        total = sum(cantidad for _, cantidad in elementos)
        radio = max(34, min(alto / 2 - 8, ancho * 0.19))
        centro_x = radio + 14
        centro_y = alto / 2
        angulo_inicial = 90
        for indice, (etiqueta, cantidad) in enumerate(elementos):
            amplitud = cantidad / total * 360
            color = COLORES_GRAFICA[indice % len(COLORES_GRAFICA)]
            lienzo.create_arc(
                centro_x - radio,
                centro_y - radio,
                centro_x + radio,
                centro_y + radio,
                start=angulo_inicial,
                extent=amplitud,
                style="pieslice",
                fill=color,
                outline=Tema.TARJETA,
                width=2,
            )
            angulo_inicial += amplitud

        radio_interno = radio * 0.57
        lienzo.create_oval(
            centro_x - radio_interno,
            centro_y - radio_interno,
            centro_x + radio_interno,
            centro_y + radio_interno,
            fill=Tema.TARJETA,
            outline=Tema.TARJETA,
        )
        lienzo.create_text(
            centro_x,
            centro_y - 4,
            text=str(total),
            font=("Segoe UI", 16, "bold"),
            fill=Tema.AZUL_MARINO,
        )
        lienzo.create_text(
            centro_x,
            centro_y + 15,
            text="vehículos",
            font=("Segoe UI", 8),
            fill=Tema.TEXTO_SECUNDARIO,
        )

        posicion_leyenda = centro_x + radio + 22
        ancho_disponible = max(50, ancho - posicion_leyenda - 8)
        separacion_filas = min(29, (alto - 12) / len(elementos))
        for indice, (etiqueta, cantidad) in enumerate(elementos):
            y = 12 + indice * separacion_filas
            color = COLORES_GRAFICA[indice % len(COLORES_GRAFICA)]
            lienzo.create_oval(
                posicion_leyenda,
                y + 3,
                posicion_leyenda + 10,
                y + 13,
                fill=color,
                outline=color,
            )
            lienzo.create_text(
                posicion_leyenda + 17,
                y + 8,
                text=etiqueta[: max(6, int(ancho_disponible / 8) - 5)],
                anchor="w",
                font=("Segoe UI", 9),
                fill=Tema.TEXTO,
            )
            lienzo.create_text(
                ancho - 8,
                y + 8,
                text=f"{cantidad} · {cantidad / total:.0%}",
                anchor="e",
                font=("Segoe UI", 8, "bold"),
                fill=Tema.TEXTO_SECUNDARIO,
            )

    def _dibujar_grafico_anios(instancia, evento: tk.Event) -> None:
        lienzo = instancia.grafico_anio
        lienzo.delete("all")
        ancho, alto = evento.width, evento.height
        if ancho < 100 or alto < 80:
            return
        if not instancia._datos_anios:
            instancia._dibujar_vacio(lienzo, ancho, alto)
            return

        posicion_etiqueta = 48
        limite_izquierdo = 60
        limite_derecho = ancho - 30
        ancho_grafico = max(20, limite_derecho - limite_izquierdo)
        top, abajo = 10, alto - 12
        cantidad_maxima = max(cantidad for _, cantidad in instancia._datos_anios)
        alto_fila = (abajo - top) / len(instancia._datos_anios)

        for paso in range(1, 5):
            x = limite_izquierdo + ancho_grafico * paso / 4
            lienzo.create_line(x, top, x, abajo, fill=Tema.BORDE, dash=(2, 3))

        for indice, (año, cantidad) in enumerate(instancia._datos_anios):
            centro_y = top + alto_fila * (indice + 0.5)
            ancho_barra = ancho_grafico * cantidad / cantidad_maxima
            lienzo.create_text(
                posicion_etiqueta,
                centro_y,
                text=str(año),
                anchor="e",
                font=("Segoe UI", 9),
                fill=Tema.TEXTO_SECUNDARIO,
            )
            lienzo.create_rectangle(
                limite_izquierdo,
                centro_y - min(8, alto_fila * 0.27),
                limite_izquierdo + ancho_barra,
                centro_y + min(8, alto_fila * 0.27),
                fill=Tema.AZUL,
                outline="",
            )
            lienzo.create_text(
                min(limite_izquierdo + ancho_barra + 13, ancho - 12),
                centro_y,
                text=str(cantidad),
                anchor="w",
                font=("Segoe UI", 9, "bold"),
                fill=Tema.AZUL_MARINO,
            )

    @staticmethod
    def _dibujar_vacio(lienzo: tk.Canvas, ancho: int, alto: int) -> None:
        lienzo.create_text(
            ancho / 2,
            alto / 2,
            text="Registra vehículos para ver la distribución.",
            font=("Segoe UI", 9),
            fill=Tema.TEXTO_SECUNDARIO,
            width=max(120, ancho - 24),
        )

    def _construir_vehiculos_recientes(instancia, vehiculos) -> None:
        encabezado_recientes = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=8)
        encabezado_recientes.pack(fill="x", pady=(8, 4))
        tk.Label(
            encabezado_recientes,
            text="Registros recientes",
            font=Tema.FUENTE_SUBTITULO,
            bg=Tema.FONDO,
            fg=Tema.AZUL_MARINO,
        ).pack(side="left")
        Tema.boton(
            encabezado_recientes,
            "Ver todos",
            variante="discreto",
            accion=lambda: instancia.panel.navegar("vehiculos"),
        ).pack(side="right")

        tarjeta_tabla = Tema.tarjeta(instancia)
        tarjeta_tabla.pack(fill="both", expand=True, padx=34, pady=(0, 22))
        columnas = ("marca", "modelo", "año", "color", "matricula")
        tabla = ttk.Treeview(tarjeta_tabla, columns=columnas, show="headings", height=7)
        for columna, titulo, ancho in (
            ("marca", "Marca", 150),
            ("modelo", "Modelo", 170),
            ("año", "Año", 90),
            ("color", "Color", 130),
            ("matricula", "Matrícula", 150),
        ):
            tabla.heading(columna, text=titulo)
            tabla.column(columna, width=ancho, anchor="center")
        barra_desplazamiento = ttk.Scrollbar(tarjeta_tabla, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=barra_desplazamiento.set)
        tabla.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        barra_desplazamiento.pack(side="right", fill="y", padx=(0, 8), pady=8)

        for vehiculo in sorted(vehiculos, key=lambda elemento: elemento.id, reverse=True)[:8]:
            tabla.insert(
                "",
                "end",
                values=(
                    vehiculo.marca,
                    vehiculo.modelo or "Pendiente",
                    vehiculo.año,
                    vehiculo.color,
                    vehiculo.matricula,
                ),
            )
