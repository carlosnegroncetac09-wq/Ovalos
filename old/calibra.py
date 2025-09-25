import cv2
import json

# =============================
# CONFIGURACIÓN INICIAL
# =============================
ruta_imagen = r"img\foto1.jpg"

# Factor de escala
escala = 0.2  

# Cargar imagen original
img = cv2.imread(ruta_imagen)

# Reducir tamaño
alto, ancho = img.shape[:2]
nuevo_ancho = int(ancho * escala)
nuevo_alto = int(alto * escala)
img_resized = cv2.resize(img, (nuevo_ancho, nuevo_alto))

# Imagen de trabajo
img_calibracion = img_resized.copy()

# Coordenadas iniciales
x, y, w, h = 50, 100, 25, 25  

# Lista para guardar coordenadas
coordenadas = []

def dibujar_rectangulo(img, x, y, w, h, color=(0, 255, 0)):
    img_copy = img.copy()
    cv2.rectangle(img_copy, (x, y), (x+w, y+h), color, 2)
    return img_copy

# =============================
# LOOP DE CALIBRACIÓN
# =============================
print("👉 Controles: ")
print("   W / S : mover arriba / abajo")
print("   A / D : mover izquierda / derecha")
print("   I / K : aumentar / reducir altura")
print("   J / L : aumentar / reducir ancho")
print("   ENTER : guardar coordenada actual (azul)")
print("   Q     : salir y guardar JSON")

while True:
    vista = img_calibracion.copy()
    vista = dibujar_rectangulo(vista, x, y, w, h)  # rectángulo verde actual
    cv2.imshow("Calibracion", vista)

    key = cv2.waitKey(0) & 0xFF

    if key == ord('q'):  # salir
        break
    elif key == 13:  # ENTER (guardar coordenada actual)
        coord = {"x": x, "y": y, "w": w, "h": h}
        coordenadas.append(coord)
        print(f"💾 Coordenada guardada: {coord}")
        # Dibujar el rectángulo fijo en azul sobre la imagen de calibración
        cv2.rectangle(img_calibracion, (x, y), (x+w, y+h), (255, 0, 0), 2)
    elif key == ord('w'):
        y -= 2
    elif key == ord('s'):
        y += 2
    elif key == ord('a'):
        x -= 2
    elif key == ord('d'):
        x += 2
    elif key == ord('i'):
        h += 2
    elif key == ord('k'):
        h = max(2, h-2)
    elif key == ord('l'):
        w += 2
    elif key == ord('j'):
        w = max(2, w-2)

cv2.destroyAllWindows()

# =============================
# GUARDAR COORDENADAS EN JSON
# =============================
with open("coordenadas.json", "w") as f:
    json.dump(coordenadas, f, indent=4)

print("✅ Coordenadas guardadas en coordenadas.json")
