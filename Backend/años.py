import re
from datetime import date

def validar_año(año):
    if isinstance(año, bool) or not re.fullmatch(r"[0-9]+", str(año).strip()):
        raise ValueError("El año debe contener solo números.")
    valor = int(año)
    año_minimo = 1886
    año_maximo = date.today().year + 1
    if valor < año_minimo:
        raise ValueError(f"El año no puede ser anterior a {año_minimo}.")
    if valor > año_maximo:
        raise ValueError(f"El año no puede ser posterior a {año_maximo}.")
    return valor
