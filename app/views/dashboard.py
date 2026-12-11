from __future__ import annotations

import tkinter as tk

from app.theme import Tema
from app.widgets import BarraLateral
from app.views.form import FormularioVehiculo
from app.views.home import VistaInicio
from app.views.reports import VistaInformes
from app.views.vehicles import VistaVehiculos

class VistaPanel:
    def __init__(instancia, raiz: tk.Tk) -> None:
        instancia.raiz = raiz
        instancia.repositorio = raiz.repositorio
        instancia._barra_lateral = BarraLateral(raiz, al_navegar=instancia._navegar)
        instancia._barra_lateral.pack(side="left", fill="y")
        instancia._contenido = tk.Frame(raiz, bg=Tema.FONDO)
        instancia._contenido.pack(side="left", fill="both", expand=True)
        instancia._vista_actual: tk.Frame | None = None
        instancia._navegar("inicio")
        instancia._barra_lateral.marcar_activo("inicio")

    def _navegar(instancia, clave: str) -> None:
        if instancia._vista_actual is not None:
            instancia._vista_actual.destroy()
        if clave == "vehiculos":
            vista = VistaVehiculos(instancia._contenido, instancia)
        elif clave == "registro":
            vista = FormularioVehiculo(
                instancia._contenido,
                instancia,
                al_guardar=lambda: instancia.navegar("vehiculos"),
            )
        elif clave == "informes":
            vista = VistaInformes(instancia._contenido, instancia)
        else:
            vista = VistaInicio(instancia._contenido, instancia)
        instancia._vista_actual = vista
        vista.pack(fill="both", expand=True)

    def navegar(instancia, clave: str) -> None:
        instancia._barra_lateral.marcar_activo(clave)
        instancia._navegar(clave)
