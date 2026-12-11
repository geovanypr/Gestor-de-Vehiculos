import re
import sqlite3
import tkinter as tk
from datetime import date
from decimal import InvalidOperation
from tkinter import messagebox, ttk

from app.theme import Tema
from app.widgets import EncabezadoSeccion, Separador
from Backend import formatear_importe
from tkcalendar import Calendar

class SelectorFecha(tk.Frame):
    def __init__(instancia, contenedor, valor=None, opcional=False):
        super().__init__(contenedor, bg=Tema.TARJETA)
        instancia._valor = tk.StringVar(master=instancia, value=valor or "")
        instancia._campo = ttk.Entry(instancia, textvariable=instancia._valor, state="readonly")
        instancia._campo.grid(row=0, column=0, sticky="ew")
        instancia._boton_elegir = ttk.Button(instancia, text="Elegir", command=instancia._abrir_calendario)
        instancia._boton_elegir.grid(row=0, column=1, padx=(6, 0))
        instancia._boton_limpiar = None
        if opcional:
            instancia._boton_limpiar = ttk.Button(instancia, text="Limpiar", command=instancia.limpiar)
            instancia._boton_limpiar.grid(row=0, column=2, padx=(4, 0))
        instancia.columnconfigure(0, weight=1)

    def obtener(instancia):
        return instancia._valor.get()

    def limpiar(instancia):
        instancia._valor.set("")

    def habilitar(instancia, activo):
        estado = "normal" if activo else "disabled"
        instancia._campo.configure(state="readonly" if activo else "disabled")
        instancia._boton_elegir.configure(state=estado)
        if instancia._boton_limpiar is not None:
            instancia._boton_limpiar.configure(state=estado)

    def _abrir_calendario(instancia):
        ventana = tk.Toplevel(instancia.winfo_toplevel())
        ventana.title("Seleccionar fecha")
        ventana.transient(instancia.winfo_toplevel())
        ventana.resizable(False, False)

        opciones = {}
        if instancia.obtener():
            try:
                fecha = date.fromisoformat(instancia.obtener())
                opciones = {"year": fecha.year, "month": fecha.month, "day": fecha.day}
            except ValueError:
                pass

        calendario = Calendar(ventana, locale="es_ES", date_pattern="yyyy-mm-dd", **opciones)
        calendario.pack(padx=12, pady=12)

        def confirmar(evento):
            instancia._valor.set(evento.widget.get_date())
            ventana.destroy()

        calendario.bind("<<CalendarSelected>>", confirmar)
        ventana.grab_set()

class FormularioVehiculo(tk.Frame):
    def __init__(instancia, contenedor, panel, vehiculo=None, al_guardar=None):
        super().__init__(contenedor, bg=Tema.FONDO)
        instancia.panel = panel
        instancia.repositorio = panel.repositorio
        instancia.vehiculo = vehiculo
        instancia.al_guardar = al_guardar
        instancia._campos = {}
        instancia._construir()

    def _construir(instancia):
        editando = instancia.vehiculo is not None

        encabezado = tk.Frame(instancia, bg=Tema.FONDO, padx=34, pady=20)
        encabezado.pack(fill="x")
        EncabezadoSeccion(
            encabezado,
            "Editar vehículo" if editando else "Registrar vehículo",
            (
                "Actualiza los datos del vehículo y su estado en el inventario."
                if editando
                else "Completa los datos del vehículo. Los campos de compra y venta son opcionales."
            ),
        ).pack(side="left")
        if not editando:
            Tema.boton(
                encabezado,
                "Volver al listado",
                variante="discreto",
                accion=lambda: instancia.panel.navegar("vehiculos"),
            ).pack(side="right")

        Separador(instancia).pack(fill="x", padx=34)

        tarjeta = Tema.tarjeta(instancia, padx=26, pady=20)
        tarjeta.pack(fill="x", padx=34, pady=18, anchor="n")
        tarjeta.columnconfigure(1, weight=1)
        tarjeta.columnconfigure(3, weight=1)

        tk.Label(
            tarjeta, text="Datos del vehículo",
            font=Tema.FUENTE_SUBTITULO, bg=Tema.TARJETA, fg=Tema.AZUL_MARINO,
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

        v = instancia.vehiculo
        campos_basicos = (
            ("Marca",      "marca",     v.marca     if v else ""),
            ("Modelo",     "modelo",    v.modelo    if v else ""),
            ("Año",        "año",       str(v.año)  if v else ""),
            ("Color",      "color",     v.color     if v else ""),
            ("Matrícula",  "matricula", v.matricula if v else ""),
        )
        for i, (etiqueta, clave, valor_inicial) in enumerate(campos_basicos):
            fila   = i // 2 + 1
            columna = (i % 2) * 2
            instancia._agregar_campo(tarjeta, fila, columna, etiqueta, clave, valor_inicial)

        tk.Label(
            tarjeta, text="Estado",
            font=Tema.FUENTE_ETIQUETA, bg=Tema.TARJETA, fg=Tema.AZUL_MARINO,
        ).grid(row=4, column=0, sticky="w", padx=(0, 10), pady=8)
        estado = ttk.Combobox(tarjeta, values=("En inventario", "Vendido"),
                              state="readonly", width=24)
        estado.set(v.estado if v else "En inventario")
        estado.grid(row=4, column=1, sticky="ew", padx=(0, 24), pady=8, ipady=5)
        estado.bind("<<ComboboxSelected>>", lambda _: instancia._actualizar_campos_venta(limpiar=True))
        instancia._campos["estado"] = estado

        Separador(tarjeta).grid(row=5, column=0, columnspan=4, sticky="ew", pady=(12, 14))

        tk.Label(
            tarjeta, text="Compra y venta",
            font=Tema.FUENTE_SUBTITULO, bg=Tema.TARJETA, fg=Tema.AZUL_MARINO,
        ).grid(row=6, column=0, columnspan=4, sticky="w", pady=(0, 4))
        tk.Label(
            tarjeta,
            text="Solo números en los montos. Selecciona las fechas desde el calendario.",
            font=Tema.FUENTE_PEQUENA, bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO,
        ).grid(row=7, column=0, columnspan=4, sticky="w", pady=(0, 6))

        campos_financieros = (
            ("Costo de compra", "costo_compra",
             str(v.costo_compra) if v and v.costo_compra is not None else ""),
            ("Fecha de compra", "fecha_compra",
             v.fecha_compra if v else ""),
            ("Precio de venta", "precio_venta",
             str(v.precio_venta) if v and v.precio_venta is not None else ""),
            ("Fecha de venta",  "fecha_venta",
             v.fecha_venta if v else ""),
        )
        for i, (etiqueta, clave, valor_inicial) in enumerate(campos_financieros):
            fila    = i // 2 + 8
            columna = (i % 2) * 2
            instancia._agregar_campo(tarjeta, fila, columna, etiqueta, clave, valor_inicial)

        tk.Label(
            tarjeta,
            text=(
                "Para registrar un vehículo como vendido, "
                "completa el costo, la fecha de compra, el precio y la fecha de venta."
            ),
            font=Tema.FUENTE_PEQUENA, bg=Tema.TARJETA, fg=Tema.TEXTO_SECUNDARIO,
            wraplength=800, justify="left",
        ).grid(row=10, column=0, columnspan=4, sticky="w", pady=(10, 4))

        botones = tk.Frame(tarjeta, bg=Tema.TARJETA)
        botones.grid(row=11, column=0, columnspan=4, sticky="w", pady=(12, 0))
        Tema.boton(
            botones,
            "Guardar cambios" if editando else "Registrar vehículo",
            accion=instancia._guardar,
        ).pack(side="left", padx=(0, 10))
        Tema.boton(botones, "Cancelar", accion=instancia._cancelar, variante="secundario").pack(side="left")

        instancia._actualizar_campos_venta()
        instancia._campos["marca"].focus_set()

    def _agregar_campo(instancia, contenedor, fila, columna, etiqueta, clave, valor):
        tk.Label(
            contenedor, text=etiqueta,
            font=Tema.FUENTE_ETIQUETA, bg=Tema.TARJETA, fg=Tema.AZUL_MARINO,
        ).grid(row=fila, column=columna, sticky="w", padx=(0, 10), pady=8)

        if clave in ("fecha_compra", "fecha_venta"):
            campo = SelectorFecha(contenedor, valor, opcional=clave == "fecha_compra")
            campo.grid(
                row=fila, column=columna + 1, sticky="ew",
                padx=(0, 24 if columna == 0 else 0), pady=8,
            )
        else:
            campo = Tema.entrada(contenedor)
            valor_inicial = valor or ""
            if clave in ("costo_compra", "precio_venta") and valor_inicial:
                try:
                    valor_inicial = formatear_importe(valor_inicial)
                except (InvalidOperation, ValueError):
                    pass
            campo.insert(0, valor_inicial)

            if clave == "año":
                campo.configure(
                    validate="key",
                    validatecommand=(instancia.register(instancia._solo_digitos), "%P"),
                )
            elif clave in ("marca", "modelo", "color", "matricula"):
                campo.configure(
                    validate="key",
                    validatecommand=(instancia.register(instancia._validar_texto), "%P", clave),
                )
            elif clave in ("costo_compra", "precio_venta"):
                campo.configure(
                    validate="key",
                    validatecommand=(instancia.register(instancia._validar_monto), "%P"),
                )
                campo.bind("<KeyPress>",   instancia._normalizar_coma)
                campo.bind("<KeyRelease>", instancia._formatear_monto_al_escribir)
                campo.bind("<FocusOut>",   instancia._formatear_monto_al_salir)

            campo.grid(
                row=fila, column=columna + 1, sticky="ew",
                padx=(0, 24 if columna == 0 else 0), pady=8, ipady=5,
            )

        instancia._campos[clave] = campo

    @staticmethod
    def _solo_digitos(valor):
        if not valor:
            return True
        return valor.isascii() and valor.isdigit() and len(valor) <= 4

    @staticmethod
    def _validar_texto(valor, campo):
        puntuacion_permitida = {
            "marca":     ".&'-",
            "modelo":    "-./+&'",
            "color":     "-/'",
            "matricula": "- ",
        }[campo]
        admite_numeros = campo in ("modelo", "matricula")
        for c in valor:
            if c.isalpha() or c.isspace():
                continue
            if admite_numeros and c.isdigit():
                continue
            if c in puntuacion_permitida:
                continue
            return False
        return True

    @staticmethod
    def _validar_monto(valor):
        if not valor:
            return True
        normalizado = FormularioVehiculo._normalizar_texto_monto(valor)
        return re.fullmatch(r"[0-9]*(?:\.[0-9]*)?", normalizado) is not None

    @staticmethod
    def _normalizar_coma(evento):
        if getattr(evento, "char", "") != ",":
            return None
        campo = evento.widget
        if "." in campo.get():
            return "break"
        campo.insert(tk.INSERT, ".")
        FormularioVehiculo._formatear_monto_al_escribir(evento)
        return "break"

    @staticmethod
    def _formatear_monto_al_escribir(evento):
        campo = evento.widget
        texto = campo.get()
        if not texto:
            return
        cursor = campo.index(tk.INSERT)
        separador_decimal = FormularioVehiculo._separador_decimal(texto)
        posicion_cursor = sum(c.isdigit() for c in texto[:cursor])
        if separador_decimal and separador_decimal in texto[:cursor]:
            posicion_cursor += 1
        valor = FormularioVehiculo._normalizar_texto_monto(texto)
        coincidencia = re.fullmatch(r"(-?)(\d*)(?:\.(\d*))?", valor)
        if coincidencia is None:
            return
        signo, entero, decimales = coincidencia.groups()
        entero_agrupado = re.sub(r"\B(?=(\d{3})+(?!\d))", ",", entero)
        formateado = signo + entero_agrupado
        if "." in valor:
            formateado += f".{decimales or ''}"
        if formateado == texto:
            return
        campo.delete(0, "end")
        campo.insert(0, formateado)
        if posicion_cursor == 0:
            campo.icursor(0)
            return
        visibles = 0
        for i, c in enumerate(formateado):
            if c != ",":
                visibles += 1
            if visibles >= posicion_cursor:
                campo.icursor(i + 1)
                return
        campo.icursor("end")

    @staticmethod
    def _separador_decimal(valor):
        if "," in valor and "." in valor:
            return "," if valor.rfind(",") > valor.rfind(".") else "."
        if "," in valor:
            return "," if len(valor.rsplit(",", 1)[1]) <= 2 else None
        if "." in valor:
            return "." if len(valor.rsplit(".", 1)[1]) <= 2 else None
        return None

    @staticmethod
    def _normalizar_texto_monto(valor):
        valor = valor.replace(" ", "")
        if "," in valor and "." in valor:
            if valor.rfind(",") > valor.rfind("."):
                return valor.replace(".", "").replace(",", ".")
            return valor.replace(",", "")
        sep = "," if "," in valor else "." if "." in valor else None
        if sep is None:
            return valor
        partes = valor.split(sep)
        if len(partes) > 2:
            if all(len(p) >= 3 and p.isdecimal() for p in partes[1:]):
                return partes[0] + "".join(partes[1:])
            return valor
        if sep == ",":
            if len(partes[1]) > 2 and partes[1].isdecimal():
                return partes[0] + partes[1]
            return f"{partes[0]}.{partes[1]}"
        if len(partes[1]) == 3 and partes[1].isdecimal():
            return partes[0] + partes[1]
        return valor

    @staticmethod
    def _formatear_monto_al_salir(evento):
        campo = evento.widget
        valor = campo.get().strip()
        if not valor:
            return
        try:
            formateado = formatear_importe(valor)
        except (InvalidOperation, ValueError):
            return
        campo.delete(0, "end")
        campo.insert(0, formateado)

    def _actualizar_campos_venta(instancia, limpiar=False):
        es_vendido = instancia._campos["estado"].get() == "Vendido"
        precio = instancia._campos["precio_venta"]
        precio.configure(state="normal" if es_vendido else "disabled")
        instancia._campos["fecha_venta"].habilitar(es_vendido)
        if limpiar and not es_vendido:
            precio.configure(state="normal")
            precio.delete(0, "end")
            precio.configure(state="disabled")
            instancia._campos["fecha_venta"].limpiar()

    def _cancelar(instancia):
        if instancia.vehiculo is None:
            instancia.panel.navegar("vehiculos")
        else:
            instancia.winfo_toplevel().destroy()

    def _guardar(instancia):
        def leer_campo(clave):
            campo = instancia._campos[clave]
            valor = campo.obtener() if isinstance(campo, SelectorFecha) else campo.get()
            return valor.strip()

        datos_basicos = tuple(leer_campo(c) for c in ("marca", "modelo", "año", "color", "matricula"))
        datos_financieros = (
            leer_campo("costo_compra") or None,
            leer_campo("fecha_compra") or None,
            leer_campo("precio_venta") or None,
            leer_campo("fecha_venta") or None,
            leer_campo("estado"),
        )
        try:
            if instancia.vehiculo is None:
                instancia.repositorio.crear(*datos_basicos, *datos_financieros)
                mensaje = "El vehículo se registró correctamente."
            else:
                instancia.repositorio.actualizar(instancia.vehiculo.id, *datos_basicos, *datos_financieros)
                mensaje = "Los cambios se guardaron correctamente."
        except ValueError as error:
            messagebox.showerror("Revisa los datos", str(error), parent=instancia)
            return
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Matrícula duplicada",
                "Ya existe un vehículo con esa matrícula.",
                parent=instancia,
            )
            return
        except (LookupError, sqlite3.Error) as error:
            messagebox.showerror("No se pudo guardar", str(error), parent=instancia)
            return

        messagebox.showinfo("Listo", mensaje, parent=instancia)
        if instancia.al_guardar:
            instancia.al_guardar()
        elif instancia.vehiculo is None:
            instancia._limpiar_formulario()
        else:
            instancia.winfo_toplevel().destroy()

    def _limpiar_formulario(instancia):
        for campo in instancia._campos.values():
            if isinstance(campo, ttk.Combobox):
                campo.set("En inventario")
            elif isinstance(campo, SelectorFecha):
                campo.limpiar()
            else:
                campo.configure(state="normal")
                campo.delete(0, "end")
        instancia._actualizar_campos_venta()
        instancia._campos["marca"].focus_set()

