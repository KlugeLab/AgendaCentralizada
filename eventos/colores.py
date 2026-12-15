TONOS = {
    "#7652df": "Violeta",
    "#267cde": "Azul",
    "#159876": "Verde esmeralda",
    "#e67d30": "Naranja",
    "#d5477a": "Rosa",
    "#07899d": "Turquesa",
    "#98723b": "Café",
    "#625f76": "Gris",
    "#6d5bd0": "Morado",
    "#2f80d1": "Azul",
    "#2e9e68": "Verde",
    "#8aa30f": "Verde oliva",
    "#d6a300": "Dorado",
    "#e0782b": "Naranja",
    "#d6457a": "Rosa",
    "#a84fcf": "Púrpura",
    "#3a9aa3": "Turquesa",
    "#ff0000": "Rojo",
    "#00ff00": "Verde lima",
    "#0000ff": "Azul intenso",
    "#ffffff": "Blanco",
    "#000000": "Negro",
    "#800020": "Guinda",
    "#ffdc00": "Amarillo",
    "#008000": "Verde oscuro",
    "#ff69b4": "Rosa intenso",
    "#800080": "Morado oscuro",
    "#ffa500": "Naranja claro",
    "#00ffff": "Cian",
    "#000080": "Azul marino",
    "#888888": "Gris medio"
}

def nombre_color(hexadecimal):
    def distancia(x):
        return sum((int(x[i:i+2], 16) - int(hexadecimal[i:i+2], 16))**2 for i in (1, 3, 5))
    return TONOS[min(TONOS, key=distancia)]
