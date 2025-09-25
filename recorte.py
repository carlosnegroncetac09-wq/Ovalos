import fitz  # PyMuPDF
from PIL import Image, ImageTk
import tkinter as tk
import json

# --- Función para abrir PDF y convertir la primera página en imagen ---
def pdf_to_image(pdf_path):
    doc = fitz.open(pdf_path)
    page = doc[0]  # primera hoja
    pix = page.get_pixmap()  # renderizar la página
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    return img

# --- Clase para la app de recorte ---
class PDFCropper:
    def __init__(self, root, image):
        self.root = root
        self.image = image
        self.tk_image = ImageTk.PhotoImage(image)

        self.canvas = tk.Canvas(root, width=image.width, height=image.height)
        self.canvas.pack()

        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)

        # Eventos del mouse
        self.rect = None
        self.start_x = None
        self.start_y = None
        self.coords = None

        self.canvas.bind("<ButtonPress-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

    def on_click(self, event):
        self.start_x = event.x
        self.start_y = event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y, outline="red")

    def on_drag(self, event):
        curX, curY = (event.x, event.y)
        self.canvas.coords(self.rect, self.start_x, self.start_y, curX, curY)

    def on_release(self, event):
        end_x, end_y = (event.x, event.y)
        self.coords = (self.start_x, self.start_y, end_x, end_y)
        print("Coordenadas del recorte:", self.coords)

        # Guardar en archivo JSON
        with open("recorte_coords.json", "w") as f:
            json.dump({"coords": self.coords}, f)
        print("Coordenadas guardadas en recorte_coords.json")

# --- Ejecución ---
if __name__ == "__main__":
    pdf_path = r"img\Grupo_A.pdf"  # cambia a tu archivo
    image = pdf_to_image(pdf_path)

    root = tk.Tk()
    root.title("Recorte de PDF")
    app = PDFCropper(root, image)
    root.mainloop()
