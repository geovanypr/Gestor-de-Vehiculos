CARACTERES_PERMITIDOS = set("-./+&'")

def validar_modelo(modelo):
    if not isinstance(modelo, str):
        raise ValueError("El modelo debe ser texto.")
    limpio = " ".join(modelo.split())
    if not limpio:
        raise ValueError("El modelo es obligatorio.")
    if not any(c.isalnum() for c in limpio):
        raise ValueError("El modelo debe tener al menos una letra o número.")
    caracteres_invalidos = [
        c for c in limpio
        if not c.isalnum() and not c.isspace() and c not in CARACTERES_PERMITIDOS
    ]
    if caracteres_invalidos:
        raise ValueError("El modelo solo puede contener letras, números y los caracteres - . / + & '")
    return limpio
