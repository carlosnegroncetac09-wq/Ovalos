import cv2
import numpy as np

# Ruta de la hoja
ruta_imagen = r"img\foto1.jpg"

# Escala de reducción
escala = 0.2

# Leer en escala de grises
img = cv2.imread(ruta_imagen, cv2.IMREAD_GRAYSCALE)

# Redimensionar solo para trabajar
ancho = int(img.shape[1] * escala)
alto = int(img.shape[0] * escala)
img_reducida = cv2.resize(img, (ancho, alto))

# Coordenadas calibradas (en la imagen reducida)
cuadros = {
    1: {"A": (126, 38, 18, 20), "B": (146, 38, 18, 20), "C": (166, 38, 18, 20), "D": (186, 38, 18, 20)},
    2: {"A": (124, 66, 18, 20), "B": (144, 66, 18, 20), "C": (164, 66, 18, 20), "D": (184, 66, 18, 20)},
    3: {"A": (124, 95, 18, 20), "B": (144, 95, 18, 20), "C": (164, 95, 18, 20), "D": (184, 95, 18, 20)},
}

def detectar_respuestas(img_reducida, cuadros):
    respuestas = {}
    for pregunta, opciones in cuadros.items():
        nivel_oscuridad = {}
        for letra, (x, y, w, h) in opciones.items():
            recorte = img_reducida[y:y+h, x:x+w]
            media = np.mean(recorte)  # 0=negro, 255=blanco
            nivel_oscuridad[letra] = media
        # Opción más oscura = marcada
        opcion_marcada = min(nivel_oscuridad, key=nivel_oscuridad.get)
        respuestas[pregunta] = opcion_marcada
    return respuestas

# Detectar respuestas
respuestas = detectar_respuestas(img_reducida, cuadros)
print("📋 Respuestas detectadas:", respuestas)
