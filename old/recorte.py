import cv2
import numpy as np
from pdf2image import convert_from_path

# =============================
# CONFIGURACIÓN
# =============================
ruta_pdf = r"img\doco.pdf"
pagina = 1
poppler_path = None   # pon aquí la ruta si usas Windows (ej. r"C:\poppler\bin")

# Convertir PDF a imagen
pages = convert_from_path(ruta_pdf, dpi=100, poppler_path=poppler_path)  
img_pil = pages[pagina-1]
img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

alto, ancho = img.shape[:2]

# =============================
# CALLBACK DE LOS SLIDERS
# =============================
def nothing(x):
    pass

# Crear ventana y sliders
cv2.namedWindow("Recorte")

cv2.createTrackbar("x_inicio", "Recorte", 0, ancho, nothing)
cv2.createTrackbar("x_final", "Recorte", ancho, ancho, nothing)
cv2.createTrackbar("y_inicio", "Recorte", 0, alto, nothing)
cv2.createTrackbar("y_final", "Recorte", alto, alto, nothing)

while True:
    # Leer valores de sliders
    x_inicio = cv2.getTrackbarPos("x_inicio", "Recorte")
    x_final  = cv2.getTrackbarPos("x_final", "Recorte")
    y_inicio = cv2.getTrackbarPos("y_inicio", "Recorte")
    y_final  = cv2.getTrackbarPos("y_final", "Recorte")

    # Asegurar que los valores tengan sentido
    if x_final <= x_inicio: x_final = x_inicio + 1
    if y_final <= y_inicio: y_final = y_inicio + 1

    # Copiar y dibujar área de recorte
    preview = img.copy()
    cv2.rectangle(preview, (x_inicio, y_inicio), (x_final, y_final), (0, 0, 255), 2)

    # Mostrar recorte
    recortada = img[y_inicio:y_final, x_inicio:x_final]

    cv2.imshow("Recorte", preview)
    cv2.imshow("Zona recortada", recortada)

    key = cv2.waitKey(1) & 0xFF
    if key == 27:  # ESC para salir
        break

cv2.destroyAllWindows()

# Al terminar, imprime los valores finales para copiarlos
print(f"x_inicio={x_inicio}, x_final={x_final}, y_inicio={y_inicio}, y_final={y_final}")
