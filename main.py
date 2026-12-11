from __future__ import annotations

import sqlite3
import tkinter as tk
from tkinter import messagebox

from app.theme import Tema
from app.views.dashboard import VistaPanel
from Backend import RepositorioVehiculos

class Aplicacion(tk.Tk):
    def __init__(instancia) -> None:
        super().__init__()
        instancia.title("Registro de vehículos")
        instancia.geometry("1200x740")
        instancia.minsize(1000, 640)
        instancia.configure(bg=Tema.FONDO)
        instancia.repositorio = RepositorioVehiculos()
        Tema.aplicar(instancia)
        VistaPanel(instancia)

def iniciar() -> None:
    try:
        aplicacion = Aplicacion()
        aplicacion.mainloop()
    except sqlite3.Error as excepcion:
        messagebox.showerror(
            "Error crítico",
            f"No se pudo iniciar la base de datos:\n{excepcion}",
        )

if __name__ == "__main__":
    iniciar()
