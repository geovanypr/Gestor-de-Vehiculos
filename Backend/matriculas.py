import re

def validar_matricula(matricula):
    if not isinstance(matricula, str):
        raise ValueError("La matrícula debe contener letras o números.")
    limpia = " ".join(matricula.split()).upper()
    if not limpia:
        raise ValueError("La matrícula es obligatoria.")
    if not re.fullmatch(r"[A-Z0-9]+(?:[- ][A-Z0-9]+)*", limpia):
        raise ValueError("La matrícula solo puede contener letras, números, espacios y guiones.")
    sin_separadores = limpia.replace("-", "").replace(" ", "")
    if len(sin_separadores) < 3:
        raise ValueError("La matrícula debe tener al menos 3 caracteres.")
    if not any(c.isalpha() for c in limpia):
        raise ValueError("La matrícula debe contener al menos una letra.")
    return limpia
