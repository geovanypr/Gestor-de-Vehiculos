from decimal import Decimal, InvalidOperation


def _normalizar_dos_separadores(texto):
    """El texto contiene tanto coma como punto; determina cuál es decimal."""
    if texto.rfind(",") > texto.rfind("."):
        return texto.replace(".", "").replace(",", ".")
    return texto.replace(",", "")


def _normalizar_un_separador(texto, sep):
    """El texto tiene solo coma o solo punto como separador."""
    partes = texto.split(sep)
    if len(partes) > 2:
        todos_miles = all(len(p) == 3 and p.isdecimal() for p in partes[1:])
        if todos_miles:
            return partes[0] + "".join(partes[1:])
        return texto
    if len(partes[1]) == 3 and partes[1].isdecimal():
        return partes[0] + partes[1]
    if sep == ",":
        return partes[0] + "." + partes[1]
    return texto


def _normalizar(texto):
    """Convierte el texto en una cadena decimal estándar (punto como separador)."""
    tiene_coma = "," in texto
    tiene_punto = "." in texto
    if tiene_coma and tiene_punto:
        return _normalizar_dos_separadores(texto)
    if tiene_coma or tiene_punto:
        sep = "," if tiene_coma else "."
        return _normalizar_un_separador(texto, sep)
    return texto


def parsear_importe(valor):
    texto = str(valor).strip().replace(" ", "")
    if not texto:
        raise InvalidOperation
    return Decimal(_normalizar(texto))


def formatear_importe(valor):
    monto = parsear_importe(valor)
    if not monto.is_finite() or monto < 0:
        raise ValueError("El importe debe ser un número positivo.")
    return f"{monto.quantize(Decimal('0.01')):,.2f}"
