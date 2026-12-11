import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, fields
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import años, colores, marcas, matriculas, modelos
from .moneda import parsear_importe

@dataclass(frozen=True)
class Vehiculo:
    id: int
    marca: str
    modelo: str
    año: int
    color: str
    matricula: str
    costo_compra: float | None = None
    fecha_compra: str | None = None
    precio_venta: float | None = None
    fecha_venta: str | None = None
    estado: str = "En inventario"

@dataclass(frozen=True)
class DatosVehiculo:
    marca: str
    modelo: str
    año: int | str
    color: str
    matricula: str
    costo_compra: float | str | None = None
    fecha_compra: str | None = None
    precio_venta: float | str | None = None
    fecha_venta: str | None = None
    estado: str = "En inventario"


@dataclass(frozen=True)
class ResumenContable:
    cantidad_inventario: int
    cantidad_vendidos: int
    costo_inventario: Decimal
    ingresos_ventas: Decimal
    costo_vendidos: Decimal
    ganancia_bruta: Decimal
    registros_incompletos: int

class RepositorioVehiculos:
    def __init__(instancia, ruta_bd=None):
        instancia.ruta_bd = (
            Path(ruta_bd) if ruta_bd is not None
            else Path(__file__).with_name("vehiculos.db")
        )
        instancia.ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        instancia._inicializar_bd()

    def _conectar(instancia):
        conexion = sqlite3.connect(instancia.ruta_bd)
        conexion.row_factory = sqlite3.Row
        return conexion

    def _inicializar_bd(instancia):
        with closing(instancia._conectar()) as conexion, conexion:
            conexion.execute("""
                CREATE TABLE IF NOT EXISTS vehiculos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    marca TEXT NOT NULL,
                    modelo TEXT NOT NULL DEFAULT '',
                    "año" INTEGER NOT NULL CHECK ("año" > 0),
                    color TEXT NOT NULL,
                    matricula TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    costo_compra REAL,
                    fecha_compra TEXT,
                    precio_venta REAL,
                    fecha_venta TEXT,
                    estado TEXT NOT NULL DEFAULT 'En inventario'
                )
            """)
            columnas = {
                fila["name"]
                for fila in conexion.execute("PRAGMA table_info(vehiculos)")
            }
            if "anio" in columnas and "año" not in columnas:
                conexion.execute('ALTER TABLE vehiculos RENAME COLUMN "anio" TO "año"')
                columnas.discard("anio")
                columnas.add("año")
            nuevas_columnas = [
                ("modelo",        "TEXT NOT NULL DEFAULT ''"),
                ("costo_compra",  "REAL"),
                ("fecha_compra",  "TEXT"),
                ("precio_venta",  "REAL"),
                ("fecha_venta",   "TEXT"),
                ("estado",        "TEXT NOT NULL DEFAULT 'En inventario'"),
            ]
            for columna_auxiliar, definicion in nuevas_columnas:
                if columna_auxiliar not in columnas:
                    conexion.execute(f'ALTER TABLE vehiculos ADD COLUMN "{columna_auxiliar}" {definicion}')

    @classmethod
    def _validar_vehiculo(clase, datos: DatosVehiculo):
        estado = datos.estado.strip()
        if estado not in ("En inventario", "Vendido"):
            raise ValueError("El estado debe ser 'En inventario' o 'Vendido'.")

        costo, fecha_compra = clase._validar_compra(datos, estado)
        precio, fecha_venta = clase._validar_venta(datos, estado, fecha_compra)

        return (
            marcas.validar_marca(datos.marca),
            modelos.validar_modelo(datos.modelo),
            años.validar_año(datos.año),
            colores.validar_color(datos.color),
            matriculas.validar_matricula(datos.matricula),
            costo,
            fecha_compra,
            precio,
            fecha_venta,
            estado,
        )

    @classmethod
    def _validar_compra(clase, datos: DatosVehiculo, estado: str):
        vendiendo = estado == "Vendido"
        costo = clase._validar_monto(
            datos.costo_compra, "El costo de compra", obligatorio=vendiendo
        )
        fecha_compra = clase._validar_fecha(
            datos.fecha_compra, "La fecha de compra", obligatoria=vendiendo
        )
        if (costo is None) != (fecha_compra is None):
            raise ValueError(
                "Indica tanto el costo como la fecha de compra, o deja ambos vacíos."
            )
        return costo, fecha_compra

    @classmethod
    def _validar_venta(
        clase, datos: DatosVehiculo, estado: str, fecha_compra: str | None
    ):
        if estado != "Vendido":
            return None, None
        precio = clase._validar_monto(datos.precio_venta, "El precio de venta", True)
        fecha_venta = clase._validar_fecha(datos.fecha_venta, "La fecha de venta", True)
        assert fecha_compra is not None
        assert fecha_venta is not None
        if fecha_venta < fecha_compra:
            raise ValueError("La fecha de venta no puede ser anterior a la fecha de compra.")
        return precio, fecha_venta

    @staticmethod
    def _valor_vacio(valor):
        if valor is None:
            return True
        return isinstance(valor, str) and not valor.strip()

    @classmethod
    def _validar_monto(clase, valor, etiqueta, obligatorio=False):
        if clase._valor_vacio(valor):
            if obligatorio:
                raise ValueError(f"{etiqueta} es obligatorio.")
            return None
        try:
            monto = parsear_importe(valor)
        except InvalidOperation:
            raise ValueError(f"{etiqueta} debe ser un número válido.")
        if not monto.is_finite():
            raise ValueError(f"{etiqueta} no puede ser negativo.")
        if monto < 0:
            raise ValueError(f"{etiqueta} no puede ser negativo.")
        try:
            redondeado = monto.quantize(Decimal("0.01"))
        except InvalidOperation:
            raise ValueError(f"{etiqueta} es demasiado grande.")
        if not redondeado.is_finite():
            raise ValueError(f"{etiqueta} debe ser un número válido.")
        return float(redondeado)

    @staticmethod
    def _validar_fecha(valor, etiqueta, obligatoria=False):
        if valor is None:
            if obligatoria:
                raise ValueError(f"{etiqueta} es obligatoria.")
            return None
        if not isinstance(valor, str):
            raise ValueError(f"{etiqueta} debe tener formato AAAA-MM-DD.")
        limpio = valor.strip()
        if not limpio:
            if obligatoria:
                raise ValueError(f"{etiqueta} es obligatoria.")
            return None
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", limpio):
            raise ValueError(f"{etiqueta} debe tener formato AAAA-MM-DD.")
        try:
            return date.fromisoformat(limpio).isoformat()
        except ValueError:
            raise ValueError(f"{etiqueta} debe tener formato AAAA-MM-DD.")

    @staticmethod
    def _fila_a_vehiculo(fila):
        return Vehiculo(**{campo.name: fila[campo.name] for campo in fields(Vehiculo)})

    def crear(instancia, *argumentos, **opciones):
        datos = DatosVehiculo(*argumentos, **opciones)
        valores = instancia._validar_vehiculo(datos)
        with closing(instancia._conectar()) as conexion, conexion:
            cursor = conexion.execute("""
                INSERT INTO vehiculos (
                    marca, modelo, "año", color, matricula,
                    costo_compra, fecha_compra, precio_venta, fecha_venta, estado
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, valores)
            fila = conexion.execute(
                "SELECT * FROM vehiculos WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            return instancia._fila_a_vehiculo(fila)

    def obtener_todos(instancia):
        with closing(instancia._conectar()) as conexion:
            filas = conexion.execute("""
                SELECT * FROM vehiculos
                ORDER BY marca COLLATE NOCASE, modelo COLLATE NOCASE, id
            """).fetchall()
        return [instancia._fila_a_vehiculo(f) for f in filas]

    def obtener_por_id(instancia, vehiculo_id):
        with closing(instancia._conectar()) as conexion:
            fila = conexion.execute(
                "SELECT * FROM vehiculos WHERE id = ?", (vehiculo_id,)
            ).fetchone()
        if fila is None:
            raise LookupError("No se encontró el vehículo.")
        return instancia._fila_a_vehiculo(fila)

    def actualizar(instancia, vehiculo_id, *argumentos, **opciones):
        datos = DatosVehiculo(*argumentos, **opciones)
        valores = instancia._validar_vehiculo(datos)
        with closing(instancia._conectar()) as conexion, conexion:
            cursor = conexion.execute("""
                UPDATE vehiculos
                SET marca=?, modelo=?, "año"=?, color=?, matricula=?,
                    costo_compra=?, fecha_compra=?, precio_venta=?,
                    fecha_venta=?, estado=?
                WHERE id=?
            """, (*valores, vehiculo_id))
            if cursor.rowcount == 0:
                raise LookupError("No se encontró el vehículo.")
            fila = conexion.execute(
                "SELECT * FROM vehiculos WHERE id = ?", (vehiculo_id,)
            ).fetchone()
            return instancia._fila_a_vehiculo(fila)

    def eliminar(instancia, vehiculo_id):
        with closing(instancia._conectar()) as conexion, conexion:
            cursor = conexion.execute(
                "DELETE FROM vehiculos WHERE id = ?", (vehiculo_id,)
            )
            if cursor.rowcount == 0:
                raise LookupError("No se encontró el vehículo.")

            fila_max = conexion.execute("SELECT MAX(id) FROM vehiculos").fetchone()[0]
            if fila_max is None:

                conexion.execute("DELETE FROM sqlite_sequence WHERE name='vehiculos'")
            else:
                conexion.execute(
                    "UPDATE sqlite_sequence SET seq = ? WHERE name = 'vehiculos'",
                    (fila_max,)
                )

    def buscar(instancia, campo, valor):
        columnas = {
            "marca":     "marca",
            "modelo":    "modelo",
            "año":       '"año"',
            "color":     "color",
            "matricula": "matricula",
            "estado":    "estado",
        }
        if campo not in columnas:
            raise ValueError("El campo de búsqueda no es válido.")
        limpio = valor.strip()
        if not limpio:
            return instancia.obtener_todos()
        condicion, valor_consulta = instancia._preparar_busqueda(campo, limpio)
        if condicion is None:
            return []
        with closing(instancia._conectar()) as conexion:
            filas = conexion.execute(f"""
                SELECT * FROM vehiculos WHERE {condicion}
                ORDER BY marca COLLATE NOCASE, modelo COLLATE NOCASE, id
            """, (valor_consulta,)).fetchall()
        return [instancia._fila_a_vehiculo(f) for f in filas]

    @staticmethod
    def _preparar_busqueda(campo, limpio):
        if campo == "año":
            try:
                valor_consulta = int(limpio)
            except ValueError:
                return None, None
            return '"año" = ?', valor_consulta
        if campo in ("matricula", "estado"):
            valor_consulta = (
                matriculas.validar_matricula(limpio) if campo == "matricula"
                else limpio
            )
            return f"{campo} = ? COLLATE NOCASE", valor_consulta
        return f"{campo} LIKE ? COLLATE NOCASE", f"%{limpio}%"

    def resumen_contable(instancia):
        vehiculos = instancia.obtener_todos()
        inventario = [v for v in vehiculos if v.estado == "En inventario"]
        vendidos = [v for v in vehiculos if v.estado == "Vendido"]
        return ResumenContable(
            cantidad_inventario=len(inventario),
            cantidad_vendidos=len(vendidos),
            costo_inventario=instancia._sumar_importes(
                [v.costo_compra for v in inventario]
            ),
            ingresos_ventas=instancia._sumar_importes(
                [v.precio_venta for v in vendidos]
            ),
            costo_vendidos=instancia._sumar_importes(
                [v.costo_compra for v in vendidos]
            ),
            ganancia_bruta=instancia._calcular_ganancia(vendidos),
            registros_incompletos=instancia._contar_incompletos(vehiculos),
        )

    @staticmethod
    def _sumar_importes(importes):
        return sum(
            (Decimal(str(importe)) for importe in importes if importe is not None),
            Decimal("0"),
        )

    @staticmethod
    def _calcular_ganancia(vendidos):
        return sum(
            (
                Decimal(str(vehiculo.precio_venta))
                - Decimal(str(vehiculo.costo_compra))
                for vehiculo in vendidos
                if vehiculo.costo_compra is not None
                and vehiculo.precio_venta is not None
            ),
            Decimal("0"),
        )

    @classmethod
    def _contar_incompletos(clase, vehiculos):
        return sum(clase._esta_incompleto(vehiculo) for vehiculo in vehiculos)

    @staticmethod
    def _esta_incompleto(vehiculo):
        if vehiculo.costo_compra is None or vehiculo.fecha_compra is None:
            return True
        if vehiculo.estado != "Vendido":
            return False
        return vehiculo.precio_venta is None or vehiculo.fecha_venta is None

