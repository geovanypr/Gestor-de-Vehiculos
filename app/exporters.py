from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from html import escape
from pathlib import Path
from typing import Sequence

from Backend import ResumenContable, Vehiculo

CARACTERES_NO_VALIDOS_HOJA = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")
ENCABEZADOS_PDF = (
    "Marca",
    "Modelo",
    "Año",
    "Color",
    "Matrícula",
    "Estado",
    "Costo compra",
    "Fecha compra",
    "Precio venta",
    "Fecha venta",
    "Ganancia bruta",
)
ENCABEZADOS_HOJA_CALCULO = ENCABEZADOS_PDF


def _crear_estilos_pdf():
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet

    estilos = getSampleStyleSheet()
    estilo_titulo = estilos["Title"]
    estilo_titulo.textColor = colors.HexColor("#1A2740")
    estilo_titulo.fontName = "Helvetica-Bold"
    estilo_titulo.fontSize = 18
    estilo_titulo.alignment = 0
    estilo_pequeno = ParagraphStyle(
        "InformePequeno",
        parent=estilos["BodyText"],
        fontName="Helvetica",
        fontSize=6.5,
        leading=8,
    )
    estilo_encabezado = ParagraphStyle(
        "EncabezadoInforme",
        parent=estilo_pequeno,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )
    return estilo_titulo, estilo_pequeno, estilo_encabezado


def _crear_parrafo_pdf(valor: object, estilo):
    from reportlab.platypus import Paragraph

    texto_limpio = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", "", str(valor))
    return Paragraph(escape(texto_limpio, quote=False), estilo)


def _formatear_moneda_pdf(valor: Decimal) -> str:
    return f"{valor:,.2f}"


def _crear_tabla_resumen_pdf(
    vehiculos: Sequence[Vehiculo],
    resumen: ResumenContable,
    estilo_pequeno,
    estilo_encabezado,
):
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import Table, TableStyle

    filas = (
        ("Indicador", "Valor", "Indicador", "Valor"),
        (
            "Vehículos registrados",
            str(len(vehiculos)),
            "En inventario",
            str(resumen.cantidad_inventario),
        ),
        (
            "Vendidos",
            str(resumen.cantidad_vendidos),
            "Costo del inventario",
            _formatear_moneda_pdf(resumen.costo_inventario),
        ),
        (
            "Ingresos por ventas",
            _formatear_moneda_pdf(resumen.ingresos_ventas),
            "Costo de vehículos vendidos",
            _formatear_moneda_pdf(resumen.costo_vendidos),
        ),
        (
            "Ganancia bruta",
            _formatear_moneda_pdf(resumen.ganancia_bruta),
            "Datos contables incompletos",
            str(resumen.registros_incompletos),
        ),
    )
    tabla = Table(
        [
            [
                _crear_parrafo_pdf(celda, estilo_encabezado if indice_fila == 0 else estilo_pequeno)
                for celda in fila
            ]
            for indice_fila, fila in enumerate(filas)
        ],
        colWidths=(48 * mm, 34 * mm, 48 * mm, 34 * mm),
    )
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A2740")),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F0F4F8")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D1DCE8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tabla


def _crear_fila_vehiculo_pdf(vehiculo: Vehiculo, estilo_pequeno):
    ganancia = None
    if vehiculo.costo_compra is not None and vehiculo.precio_venta is not None:
        ganancia = Decimal(str(vehiculo.precio_venta)) - Decimal(
            str(vehiculo.costo_compra)
        )
    return [ _crear_parrafo_pdf(vehiculo.marca, estilo_pequeno),
        _crear_parrafo_pdf(vehiculo.modelo or "—", estilo_pequeno),
        _crear_parrafo_pdf(vehiculo.año, estilo_pequeno),
        _crear_parrafo_pdf(vehiculo.color, estilo_pequeno),
        _crear_parrafo_pdf(vehiculo.matricula, estilo_pequeno),
        _crear_parrafo_pdf(vehiculo.estado, estilo_pequeno),
        _crear_parrafo_pdf(
            _formatear_moneda_pdf(Decimal(str(vehiculo.costo_compra)))
            if vehiculo.costo_compra is not None
            else "—",
            estilo_pequeno,
        ),
        _crear_parrafo_pdf(vehiculo.fecha_compra or "—", estilo_pequeno),
        _crear_parrafo_pdf(
            _formatear_moneda_pdf(Decimal(str(vehiculo.precio_venta)))
            if vehiculo.precio_venta is not None
            else "—",
            estilo_pequeno,
        ),
        _crear_parrafo_pdf(vehiculo.fecha_venta or "—", estilo_pequeno),
        _crear_parrafo_pdf(_formatear_moneda_pdf(ganancia) if ganancia is not None else "—", estilo_pequeno),
    ]


def _crear_tabla_detalle_pdf(vehiculos: Sequence[Vehiculo], estilo_pequeno, estilo_encabezado):
    from reportlab.lib import colors
    from reportlab.lib.units import mm
    from reportlab.platypus import Table, TableStyle

    filas = [[_crear_parrafo_pdf(valor, estilo_encabezado) for valor in ENCABEZADOS_PDF]]
    filas.extend(_crear_fila_vehiculo_pdf(vehiculo, estilo_pequeno) for vehiculo in vehiculos)
    tabla = Table(
        filas,
        colWidths=(
            21 * mm,
            22 * mm,
            10 * mm,
            17 * mm,
            22 * mm,
            20 * mm,
            23 * mm,
            22 * mm,
            23 * mm,
            22 * mm,
            27 * mm,
        ),
        repeatRows=1,
        hAlign="LEFT",
    )
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A2740")),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    (colors.white, colors.HexColor("#F6F9FC")),
                ),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#D1DCE8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tabla


def exportar_informe_pdf(
    destino: str | Path,
    vehiculos: Sequence[Vehiculo],
    resumen: ResumenContable,
) -> None:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
    from reportlab.platypus.doctemplate import LayoutError

    estilo_titulo, estilo_pequeno, estilo_encabezado = _crear_estilos_pdf()
    documento = SimpleDocTemplate(
        str(destino),
        pagesize=landscape(A4),
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title="Informe de vehículos y contabilidad",
        author="Gestión de Vehículos",
    )
    contenido = [
        Paragraph("Informe de vehículos y contabilidad", estilo_titulo),
        _crear_parrafo_pdf(
            f"Generado el {datetime.now().astimezone().strftime('%d/%m/%Y %H:%M')}",
            estilo_pequeno,
        ),
        Spacer(1, 5 * mm),
        _crear_tabla_resumen_pdf(vehiculos, resumen, estilo_pequeno, estilo_encabezado),
        Spacer(1, 5 * mm),
        _crear_parrafo_pdf(
            "La ganancia bruta es el precio de venta menos el costo de compra. "
            "Los importes deben estar expresados en la misma moneda.",
            estilo_pequeno,
        ),
        Spacer(1, 3 * mm),
        _crear_tabla_detalle_pdf(vehiculos, estilo_pequeno, estilo_encabezado),
    ]
    try:
        documento.build(contenido)
    except LayoutError as error:
        raise ValueError(
            "El contenido de algún campo es demasiado largo para el informe PDF."
        ) from error


def _escribir_texto_hoja(hoja, fila: int, columna: int, valor: str) -> None:
    celda = hoja.cell(
        row=fila,
        column=columna,
        value=CARACTERES_NO_VALIDOS_HOJA.sub("", valor),
    )
    celda.data_type = "s"


def _escribir_titulo_hoja(hoja) -> None:
    from openpyxl.styles import Font, PatternFill

    hoja.merge_cells("A1:K1")
    hoja["A1"] = "Informe de vehículos y contabilidad"
    hoja["A1"].font = Font(name="Calibri", size=18, bold=True, color="FFFFFF")
    hoja["A1"].fill = PatternFill("solid", fgColor="1A2740")
    hoja["A1"].alignment = hoja["A1"].alignment.copy(vertical="center")
    hoja.row_dimensions[1].height = 32
    hoja.merge_cells("A2:K2")
    hoja["A2"] = (
        f"Generado el {datetime.now().astimezone().strftime('%d/%m/%Y %H:%M')}"
    )
    hoja["A2"].font = Font(italic=True, color="64748B")


def _escribir_resumen_hoja(hoja, vehiculos: Sequence[Vehiculo], resumen: ResumenContable):
    from openpyxl.styles import Font, PatternFill

    hoja.merge_cells("A4:B4")
    hoja["A4"] = "Resumen contable"
    hoja["A4"].font = Font(bold=True, color="FFFFFF")
    hoja["A4"].fill = PatternFill("solid", fgColor="2563EB")
    for celda in hoja[4][:2]:
        celda.fill = PatternFill("solid", fgColor="2563EB")
    hoja["A5"] = "Indicador"
    hoja["B5"] = "Valor"
    for celda in hoja[5][:2]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1A2740")

    elementos_resumen: tuple[tuple[str, int | Decimal], ...] = (
        ("Vehículos registrados", len(vehiculos)),
        ("Vehículos en inventario", resumen.cantidad_inventario),
        ("Vehículos vendidos", resumen.cantidad_vendidos),
        ("Costo del inventario", resumen.costo_inventario),
        ("Ingresos por ventas", resumen.ingresos_ventas),
        ("Costo de vehículos vendidos", resumen.costo_vendidos),
        ("Ganancia bruta", resumen.ganancia_bruta),
        ("Registros contables incompletos", resumen.registros_incompletos),
    )
    for indice_fila, (etiqueta, valor) in enumerate(elementos_resumen, start=6):
        hoja.cell(row=indice_fila, column=1, value=etiqueta)
        celda_valor = hoja.cell(
            row=indice_fila,
            column=2,
            value=float(valor) if isinstance(valor, Decimal) else valor,
        )
        if isinstance(valor, Decimal):
            celda_valor.number_format = "#,##0.00;[Red]-#,##0.00"


def _escribir_nota_hoja(hoja) -> None:
    from openpyxl.styles import Alignment, Font

    hoja.merge_cells("A15:K15")
    hoja["A15"] = (
        "Usa la misma moneda en todos los importes. La ganancia bruta es "
        "el precio de venta menos el costo de compra."
    )
    hoja["A15"].font = Font(italic=True, color="64748B")
    hoja["A15"].alignment = Alignment(wrap_text=True)
    hoja.row_dimensions[15].height = 30


def _escribir_encabezados_detalle_hoja(hoja) -> None:
    from openpyxl.styles import Font, PatternFill

    hoja.merge_cells("A17:K17")
    hoja["A17"] = "Detalle por vehículo"
    hoja["A17"].font = Font(bold=True, color="FFFFFF")
    hoja["A17"].fill = PatternFill("solid", fgColor="2563EB")
    for celda in hoja[17][:11]:
        celda.fill = PatternFill("solid", fgColor="2563EB")

    for indice, encabezado_columna in enumerate(ENCABEZADOS_HOJA_CALCULO, start=1):
        celda = hoja.cell(row=18, column=indice, value=encabezado_columna)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1A2740")
        celda.alignment = celda.alignment.copy(horizontal="center", wrap_text=True)


def _calcular_ganancia_vehiculo_hoja(vehiculo: Vehiculo) -> float | None:
    if vehiculo.costo_compra is None or vehiculo.precio_venta is None:
        return None
    return float(
        Decimal(str(vehiculo.precio_venta)) - Decimal(str(vehiculo.costo_compra))
    )


def _escribir_fila_vehiculo_hoja(hoja, indice_fila: int, vehiculo: Vehiculo) -> None:
    _escribir_texto_hoja(hoja, indice_fila, 1, vehiculo.marca)
    _escribir_texto_hoja(hoja, indice_fila, 2, vehiculo.modelo)
    hoja.cell(row=indice_fila, column=3, value=vehiculo.año)
    _escribir_texto_hoja(hoja, indice_fila, 4, vehiculo.color)
    _escribir_texto_hoja(hoja, indice_fila, 5, vehiculo.matricula)
    _escribir_texto_hoja(hoja, indice_fila, 6, vehiculo.estado)

    importes = (vehiculo.costo_compra, vehiculo.precio_venta, _calcular_ganancia_vehiculo_hoja(vehiculo))
    for columna, importe in zip((7, 9, 11), importes):
        celda = hoja.cell(
            row=indice_fila,
            column=columna,
            value=float(importe) if importe is not None else None,
        )
        celda.number_format = "#,##0.00;[Red]-#,##0.00"
    _escribir_texto_hoja(hoja, indice_fila, 8, vehiculo.fecha_compra or "")
    _escribir_texto_hoja(hoja, indice_fila, 10, vehiculo.fecha_venta or "")


def _escribir_filas_vehiculo_hoja(hoja, vehiculos: Sequence[Vehiculo]) -> None:
    for indice_fila, vehiculo in enumerate(vehiculos, start=19):
        _escribir_fila_vehiculo_hoja(hoja, indice_fila, vehiculo)


def _dar_formato_hoja(hoja, cantidad_vehiculos: int) -> None:
    from openpyxl.styles import Alignment

    hoja.freeze_panes = "A19"
    hoja.auto_filter.ref = f"A18:K{max(18, 18 + cantidad_vehiculos)}"
    for fila in hoja.iter_rows(
        min_row=5,
        max_row=max(5, 18 + cantidad_vehiculos),
        min_col=1,
        max_col=11,
    ):
        for celda in fila:
            celda.alignment = celda.alignment.copy(
                vertical="center",
                wrap_text=celda.row in {5, 18},
            )

    anchos = {
        "A": 22,
        "B": 20,
        "C": 10,
        "D": 16,
        "E": 18,
        "F": 17,
        "G": 17,
        "H": 16,
        "I": 17,
        "J": 16,
        "K": 17,
    }
    for columna, ancho in anchos.items():
        hoja.column_dimensions[columna].width = ancho


def exportar_contabilidad_hoja(
    destino: str | Path,
    vehiculos: Sequence[Vehiculo],
    resumen: ResumenContable,
) -> None:
    from openpyxl import Workbook

    libro = Workbook()
    hoja = libro.active
    hoja.title = "Contabilidad"
    hoja.sheet_view.showGridLines = False
    _escribir_titulo_hoja(hoja)
    _escribir_resumen_hoja(hoja, vehiculos, resumen)
    _escribir_nota_hoja(hoja)
    _escribir_encabezados_detalle_hoja(hoja)
    _escribir_filas_vehiculo_hoja(hoja, vehiculos)
    _dar_formato_hoja(hoja, len(vehiculos))
    libro.properties.title = "Informe de vehículos y contabilidad"
    libro.properties.subject = "Inventario, ventas y ganancia bruta"
    libro.save(destino)
