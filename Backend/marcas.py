def validar_marca(marca):
    if not isinstance(marca, str):
        raise ValueError("La marca debe escribirse con letras.")
    limpia = " ".join(marca.split())
    if not limpia:
        raise ValueError("La marca es obligatoria.")
    if not any(c.isalpha() for c in limpia):
        raise ValueError("La marca debe contener al menos una letra.")
    if any(not (c.isalpha() or c.isspace() or c in ".&'-") for c in limpia):
        raise ValueError("La marca solo puede contener letras y los caracteres . & ' -")
    return limpia
