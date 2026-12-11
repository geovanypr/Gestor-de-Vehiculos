def validar_color(color):
    if not isinstance(color, str):
        raise ValueError("El color debe escribirse con letras.")
    limpio = " ".join(color.split())
    if not limpio:
        raise ValueError("El color es obligatorio.")
    if not any(c.isalpha() for c in limpio):
        raise ValueError("El color debe contener al menos una letra.")
    if any(not (c.isalpha() or c.isspace() or c in "-/'") for c in limpio):
        raise ValueError("El color solo puede contener letras y los caracteres - / '")
    return limpio
