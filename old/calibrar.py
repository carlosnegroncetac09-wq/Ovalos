import cv2
import json
from pdf2image import convert_from_path
import numpy as np

# =============================
# CONFIGURACIÓN INICIAL
# =============================
ruta_pdf = r"img\doco.pdf"
escala = 0.8   # Ajusta este valor si quieres más grande/pequeña la vista
pagina = 1     # número de página que quieres procesar (1 = primera)

# Convertir PDF a imagen
pages = convert_from_path(ruta_pdf, dpi=300)
img_pil = pages[pagina-1]   # tomar la página deseada
img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

# =============================
# RECORTAR ZONA DE INTERÉS (óvalos)
# =============================
x_inicio, x_final = 0, 826
y_inicio, y_final = 473, 1161
img = img[y_inicio:y_final, x_inicio:x_final]

# =============================
# ESCALAR IMAGEN PARA SELECCIÓN
# =============================
alto, ancho = img.shape[:2]
nuevo_ancho = int(ancho * escala)
nuevo_alto = int(alto * escala)
img_resized = cv2.resize(img, (nuevo_ancho, nuevo_alto))

# =============================
# DATOS DE LA HOJA
# =============================
num_filas = 17
num_columnas = 6
total_preguntas = 99
num_opciones = 4   # A-D
desplazamiento_x = 30
w, h = 20, 20

# =============================
# SELECCIONAR PUNTOS DE REFERENCIA
# =============================
print("👉 Selecciona 2 puntos por columna: (1) primera burbuja arriba, (2) última burbuja abajo.")
print("   Haz esto para las 6 columnas (en total 12 clics).")

coords = []

def click_event(event, x, y, flags, param):
    global coords
    if event == cv2.EVENT_LBUTTONDOWN:
        coords.append((x, y))
        cv2.circle(img_resized, (x, y), 5, (0, 0, 255), -1)
        cv2.imshow("Seleccion", img_resized)

cv2.imshow("Seleccion", img_resized)
cv2.setMouseCallback("Seleccion", click_event)
cv2.waitKey(0)
cv2.destroyAllWindows()

if len(coords) < num_columnas*2:
    raise ValueError(f"Debes seleccionar {num_columnas*2} puntos (2 por columna).")

# =============================
# CALCULAR REJILLA POR COLUMNA
# =============================
coordenadas = []
contador = 0
opciones = ["A", "B", "C", "D"]

for col in range(num_columnas):
    (x1, y1) = coords[col*2]
    (x2, y2) = coords[col*2 + 1]

    dy = (y2 - y1) / (num_filas - 1)
    x_col = int((x1 + x2) / 2)

    for fila in range(num_filas):
        contador += 1
        if contador > total_preguntas:
            break

        for i, opcion in enumerate(opciones):
            x = int(x_col + i * desplazamiento_x)
            y = int(y1 + fila * dy)
            coordenadas.append({
                "id": contador,
                "opcion": opcion,
                "x": x,
                "y": y,
                "w": w,
                "h": h
            })

# =============================
# GUARDAR Y MOSTRAR RESULTADOS
# =============================
with open("coordenadas.json", "w") as f:
    json.dump(coordenadas, f, indent=4)

preview = img_resized.copy()
for c in coordenadas:
    cv2.rectangle(preview, (c["x"], c["y"]), (c["x"]+c["w"], c["y"]+c["h"]), (0, 255, 0), 1)
    cv2.putText(preview, f"{c['id']}{c['opcion']}", (c["x"], c["y"]-3),
                cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0,255,0), 1)

cv2.imshow("Preview", preview)
cv2.waitKey(0)
cv2.destroyAllWindows()

print(f"✅ {len(coordenadas)} cuadros generados desde PDF ({total_preguntas} preguntas × {num_opciones} opciones).")
