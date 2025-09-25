import cv2
import matplotlib.pyplot as plt

# Ruta de la hoja
ruta_imagen = r"img\foto1.jpg"

# Leer en OpenCV y convertir a RGB (porque matplotlib usa RGB)
img = cv2.imread(ruta_imagen)
img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

# Lista para guardar coordenadas
coordenadas = []

# Función al hacer clic
def onclick(event):
    if event.xdata is not None and event.ydata is not None:
        x, y = int(event.xdata), int(event.ydata)
        coordenadas.append((x, y))
        print(f"📍 Punto guardado: ({x}, {y})")
        # Dibujar un punto rojo en la imagen
        ax.plot(x, y, "ro")
        fig.canvas.draw()

# Mostrar imagen
fig, ax = plt.subplots(figsize=(8, 10))
ax.imshow(img_rgb)
plt.title("Haz clic en cada burbuja para calibrar (cierra la ventana al terminar)")

# Conectar evento de clic
cid = fig.canvas.mpl_connect("button_press_event", onclick)

plt.show()

# Mostrar coordenadas finales
print("\n✅ Coordenadas capturadas:")
for i, (x, y) in enumerate(coordenadas, 1):
    print(f"{i}: (x={x}, y={y})")
