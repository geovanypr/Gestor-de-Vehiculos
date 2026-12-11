from __future__ import annotations

import tkinter as tk
from tkinter import ttk

class Tema:
    FONDO          = "#F0F4F8"
    BARRA_LATERAL     = "#1A2740"
    BARRA_LATERAL_SELECCIONADA = "#243550"
    BARRA_LATERAL_RESALTADA = "#1E2E49"
    TARJETA        = "#FFFFFF"
    BORDE      = "#D1DCE8"

    AZUL_MARINO        = "#1A2740"
    AZUL        = "#2563EB"
    AZUL_RESALTADO    = "#1D4ED8"
    AZUL_CLARO  = "#EFF6FF"
    VERDE       = "#16A34A"
    VERDE_CLARO = "#F0FDF4"
    ROJO         = "#DC2626"
    ROJO_CLARO   = "#FEF2F2"
    AMBAR       = "#D97706"
    AMBAR_CLARO = "#FFFBEB"

    TEXTO        = "#0F172A"
    TEXTO_SECUNDARIO  = "#64748B"
    TEXTO_SUAVE  = "#94A3B8"

    FUENTE_TITULO_PRINCIPAL    = ("Segoe UI", 22, "bold")
    FUENTE_TITULO    = ("Segoe UI", 16, "bold")
    FUENTE_SUBTITULO    = ("Segoe UI", 13, "bold")
    FUENTE_CUERPO  = ("Segoe UI", 11)
    FUENTE_PEQUENA = ("Segoe UI", 9)
    FUENTE_ETIQUETA = ("Segoe UI", 10, "bold")
    FUENTE_MONOESPACIADA  = ("Consolas", 10)

    @classmethod
    def aplicar(clase, raiz: tk.Tk) -> None:
        estilo = ttk.Style(raiz)
        estilo.theme_use("clam")

        estilo.configure(
            "Treeview",
            background=clase.TARJETA,
            foreground=clase.TEXTO,
            rowheight=32,
            font=clase.FUENTE_CUERPO,
            fieldbackground=clase.TARJETA,
            borderwidth=0,
        )
        estilo.configure(
            "Treeview.Heading",
            background=clase.FONDO,
            foreground=clase.TEXTO_SECUNDARIO,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            borderwidth=0,
        )
        estilo.map(
            "Treeview",
            background=[("selected", clase.AZUL_CLARO)],
            foreground=[("selected", clase.AZUL_MARINO)],
        )
        estilo.map("Treeview.Heading", background=[("active", clase.BORDE)])

        estilo.configure(
            "Vertical.TScrollbar",
            background=clase.FONDO,
            troughcolor=clase.FONDO,
            arrowsize=14,
            width=10,
        )
        estilo.configure(
            "Horizontal.TScrollbar",
            background=clase.FONDO,
            troughcolor=clase.FONDO,
            arrowsize=14,
            width=10,
        )
        estilo.configure(
            "TCombobox",
            font=clase.FUENTE_CUERPO,
            fieldbackground=clase.TARJETA,
            background=clase.TARJETA,
        )
        estilo.configure(
            "TNotebook",
            background=clase.FONDO,
            borderwidth=0,
        )
        estilo.configure(
            "TNotebook.Tab",
            font=clase.FUENTE_CUERPO,
            padding=(14, 8),
            background=clase.FONDO,
            foreground=clase.TEXTO_SECUNDARIO,
        )
        estilo.map(
            "TNotebook.Tab",
            background=[("selected", clase.TARJETA)],
            foreground=[("selected", clase.AZUL)],
        )

    @staticmethod
    def tarjeta(contenedor: tk.Widget, **opciones) -> tk.Frame:
        valores_base = dict(bg=Tema.TARJETA, highlightbackground=Tema.BORDE, highlightthickness=1)
        valores_base.update(opciones)
        return tk.Frame(contenedor, **valores_base)

    @staticmethod
    def boton(contenedor: tk.Widget, texto: str, accion=None, variante: str = "principal", **opciones) -> tk.Button:
        variantes = {
            "principal":   (Tema.AZUL,  Tema.AZUL_RESALTADO,  "white"),
            "peligro":    (Tema.ROJO,   "#B91C1C",        "white"),
            "secundario": (Tema.FONDO,    Tema.BORDE,     Tema.TEXTO),
            "exito":   (Tema.VERDE, "#15803D",        "white"),
            "discreto":     (Tema.TARJETA,  Tema.AZUL_CLARO, Tema.AZUL),
        }
        fondo, fondo_resaltado, color_texto = variantes.get(variante, variantes["principal"])
        boton = tk.Button(
            contenedor, text=texto, command=accion,
            font=("Segoe UI", 10, "bold"),
            bg=fondo, fg=color_texto,
            activebackground=fondo_resaltado, activeforeground=color_texto,
            relief="flat", cursor="hand2",
            bd=0, padx=16, pady=8,
            **opciones,
        )
        boton.bind("<Enter>", lambda _: boton.configure(bg=fondo_resaltado))
        boton.bind("<Leave>", lambda _: boton.configure(bg=fondo))
        return boton

    @staticmethod
    def entrada(contenedor: tk.Widget, **opciones) -> tk.Entry:
        valores_base = dict(
            font=Tema.FUENTE_CUERPO,
            bg=Tema.TARJETA,
            fg=Tema.TEXTO,
            insertbackground=Tema.TEXTO,
            relief="solid",
            highlightthickness=1,
            highlightbackground=Tema.BORDE,
            highlightcolor=Tema.AZUL,
            bd=0,
        )
        valores_base.update(opciones)
        return tk.Entry(contenedor, **valores_base)
