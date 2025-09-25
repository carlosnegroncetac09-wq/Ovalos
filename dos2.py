import cv2
import json
from pdf2image import convert_from_path
import numpy as np

# =============================
# CONFIGURACIÓN INICIAL
# =============================
ruta_pdf = r"img\doco.pdf"
escala = 1
pagina = 1  
num_opciones = 4  # A, B, C, D

# Convertir PDF a imagen
pages = convert_from_path(ruta_pdf, dpi=60)
img_pil = pages[pagina-1]
img_original = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

# =============================
# FUNCIÓN PARA SELECCIONAR ZONA CON RATÓN
# =============================
def seleccionar_zona_manual(img, titulo="Selecciona la zona de respuestas"):
    """
    Permite al usuario seleccionar una zona rectangular con el ratón
    Returns: (x1, y1, x2, y2) o None si se cancela
    """
    img_copy = img.copy()
    puntos_seleccion = []
    
    def mouse_callback(event, x, y, flags, param):
        nonlocal img_copy, puntos_seleccion
        
        if event == cv2.EVENT_LBUTTONDOWN:
            if len(puntos_seleccion) < 2:
                puntos_seleccion.append((x, y))
                cv2.circle(img_copy, (x, y), 5, (0, 255, 0), -1)
                
                # Dibujar rectángulo si tenemos 2 puntos
                if len(puntos_seleccion) == 2:
                    x1, y1 = puntos_seleccion[0]
                    x2, y2 = puntos_seleccion[1]
                    # Asegurar que x1,y1 es la esquina superior izquierda
                    x1, x2 = min(x1, x2), max(x1, x2)
                    y1, y2 = min(y1, y2), max(y1, y2)
                    cv2.rectangle(img_copy, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(img_copy, "Presiona ESPACIO para confirmar", (10, 30), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.putText(img_copy, "Presiona 'R' para reiniciar", (10, 60), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.imshow(titulo, img_copy)
    
    cv2.imshow(titulo, img_copy)
    cv2.setMouseCallback(titulo, mouse_callback)
    
    print("🎯 SELECCIÓN DE ZONA DE RESPUESTAS")
    print("1. Haz clic en dos puntos para definir un rectángulo")
    print("2. ESPACIO: Confirmar selección")
    print("3. 'R': Reiniciar selección")
    print("4. ESC: Cancelar")
    
    while True:
        key = cv2.waitKey(0) & 0xFF
        
        if key == 32:  # ESPACIO - Confirmar
            if len(puntos_seleccion) == 2:
                x1, y1 = puntos_seleccion[0]
                x2, y2 = puntos_seleccion[1]
                # Ordenar coordenadas
                x1, x2 = min(x1, x2), max(x1, x2)
                y1, y2 = min(y1, y2), max(y1, y2)
                cv2.destroyAllWindows()
                return x1, y1, x2, y2
            else:
                print("❌ Necesitas seleccionar 2 puntos")
                
        elif key == ord('r') or key == ord('R'):  # Reiniciar
            puntos_seleccion = []
            img_copy = img.copy()
            cv2.imshow(titulo, img_copy)
            print("🔄 Selección reiniciada")
            
        elif key == 27:  # ESC - Cancelar
            cv2.destroyAllWindows()
            return None

# =============================
# DETECCIÓN AUTOMÁTICA DE ÓVALOS
# =============================
def detectar_ovalos_automatico(img_zona, num_filas=17, num_columnas=6, total_preguntas=99):
    """
    Detecta automáticamente la posición de los óvalos en la zona seleccionada
    """
    # Convertir a escala de grises
    gris = cv2.cvtColor(img_zona, cv2.COLOR_BGR2GRAY)
    
    # Aplicar threshold para binarizar
    _, thresh = cv2.threshold(gris, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Encontrar contornos
    contornos, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Filtrar contornos por área (para eliminar ruido)
    contornos_filtrados = []
    for contorno in contornos:
        area = cv2.contourArea(contorno)
        x, y, w, h = cv2.boundingRect(contorno)
        relacion_aspecto = w / h if h > 0 else 0
        
        # Filtrar por área y relación de aspecto (óvalos típicos)
        if 50 < area < 500 and 0.5 < relacion_aspecto < 2.0:
            contornos_filtrados.append((x, y, w, h))
    
    print(f"🔍 Encontrados {len(contornos_filtrados)} contornos potenciales")
    
    # Si no encontramos suficientes contornos, usar método de rejilla
    if len(contornos_filtrados) < total_preguntas * 0.5:  # Menos del 50% de los esperados
        print("⚠️  Usando método de rejilla por defecto")
        return generar_rejilla_automatica(img_zona, num_filas, num_columnas, total_preguntas)
    
    # Ordenar contornos por posición (de arriba a abajo, izquierda a derecha)
    contornos_ordenados = sorted(contornos_filtrados, key=lambda c: (c[1] // 20, c[0]))
    
    # Agrupar por filas y columnas
    filas = {}
    for x, y, w, h in contornos_ordenados:
        fila_key = y // 20  # Agrupar por posición Y similar
        if fila_key not in filas:
            filas[fila_key] = []
        filas[fila_key].append((x, y, w, h))
    
    # Ordenar filas y columnas
    filas_ordenadas = sorted(filas.items())
    coordenadas = []
    opciones = ["A", "B", "C", "D"]
    pregunta_actual = 1
    
    for fila_idx, (fila_key, elementos_fila) in enumerate(filas_ordenadas[:num_filas]):
        # Ordenar elementos de la fila por X
        elementos_ordenados = sorted(elementos_fila, key=lambda e: e[0])
        
        # Agrupar por columnas (cada 4 óvalos = 1 pregunta)
        for columna_grupo in range(0, len(elementos_ordenados), num_opciones):
            if pregunta_actual > total_preguntas:
                break
            
            grupo = elementos_ordenados[columna_grupo:columna_grupo + num_opciones]
            if len(grupo) == num_opciones:
                # Ordenar el grupo por posición X
                grupo_ordenado = sorted(grupo, key=lambda g: g[0])
                
                for i, (x, y, w, h) in enumerate(grupo_ordenado):
                    if i < len(opciones):
                        coordenadas.append({
                            "id": pregunta_actual,
                            "opcion": opciones[i],
                            "x": x,
                            "y": y,
                            "w": w + 10,  # Margen adicional
                            "h": h + 10
                        })
                
                pregunta_actual += 1
    
    print(f"✅ Generadas {len(coordenadas)} coordenadas de óvalos")
    return coordenadas

def generar_rejilla_automatica(img_zona, num_filas, num_columnas, total_preguntas):
    """
    Genera una rejilla automática cuando la detección falla
    """
    alto, ancho = img_zona.shape[:2]
    opciones = ["A", "B", "C", "D"]
    
    # Calcular dimensiones de celda
    margen_x = ancho * 0.1
    margen_y = alto * 0.1
    ancho_util = ancho - 2 * margen_x
    alto_util = alto - 2 * margen_y
    
    ancho_celda = ancho_util / num_columnas
    alto_celda = alto_util / num_filas
    
    coordenadas = []
    pregunta_actual = 1
    
    for fila in range(num_filas):
        for col in range(num_columnas):
            if pregunta_actual > total_preguntas:
                break
            
            # Posición central de la celda
            x_centro = int(margen_x + col * ancho_celda + ancho_celda / 2)
            y_centro = int(margen_y + fila * alto_celda + alto_celda / 2)
            
            # Distribuir las 4 opciones horizontalmente
            for i, opcion in enumerate(opciones):
                x = int(x_centro - 60 + i * 40)  # Espaciado entre opciones
                y = y_centro
                
                coordenadas.append({
                    "id": pregunta_actual,
                    "opcion": opcion,
                    "x": x,
                    "y": y,
                    "w": 25,
                    "h": 25
                })
            
            pregunta_actual += 1
    
    return coordenadas

# =============================
# FUNCIÓN DE AJUSTE MANUAL
# =============================
def ajuste_manual_ovalos(img_zona, coordenadas_iniciales):
    """
    Permite ajustar manualmente la posición de los óvalos
    """
    img_ajuste = img_zona.copy()
    coordenadas = coordenadas_iniciales.copy()
    ovalo_actual = 0
    ajustando = True
    
    # Dibujar todos los óvalos iniciales
    for coord in coordenadas:
        cv2.rectangle(img_ajuste, (coord["x"], coord["y"]), 
                     (coord["x"]+coord["w"], coord["y"]+coord["h"]), (0, 255, 0), 1)
    
    def actualizar_display():
        nonlocal img_ajuste, coordenadas, ovalo_actual
        img_temp = img_zona.copy()
        
        # Dibujar todos los óvalos
        for idx, coord in enumerate(coordenadas):
            color = (0, 255, 0)  # Verde para óvalos normales
            grosor = 1
            
            if idx == ovalo_actual:
                color = (0, 0, 255)  # Rojo para óvalo actual
                grosor = 3
                
                # Mostrar información del óvalo actual
                cv2.putText(img_temp, f"P{coord['id']}{coord['opcion']}", 
                           (coord["x"], coord["y"]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            cv2.rectangle(img_temp, (coord["x"], coord["y"]), 
                         (coord["x"]+coord["w"], coord["y"]+coord["h"]), color, grosor)
        
        # Información de ayuda
        info = [
            f"Ovalo actual: {ovalo_actual + 1}/{len(coordenadas)}",
            "Flechas: Mover ovalo",
            "W/S: Cambiar ancho",
            "A/D: Cambiar alto", 
            "N/M: Siguiente/Anterior ovalo",
            "ESPACIO: Guardar",
            "ESC: Cancelar"
        ]
        
        for i, texto in enumerate(info):
            cv2.putText(img_temp, texto, (10, 30 + i*25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
        
        cv2.imshow("Ajuste Manual de Ovalos", img_temp)
        return img_temp
    
    print("\n🎯 AJUSTE MANUAL DE ÓVALOS")
    print("Usa las teclas para ajustar la posición y tamaño de cada óvalo")
    
    img_display = actualizar_display()
    
    while ajustando:
        key = cv2.waitKey(0) & 0xFF
        coord_actual = coordenadas[ovalo_actual]
        
        if key == 27:  # ESC
            print("❌ Ajuste cancelado")
            cv2.destroyAllWindows()
            return None
            
        elif key == 32:  # ESPACIO
            print("✅ Ajuste guardado")
            cv2.destroyAllWindows()
            return coordenadas
            
        elif key == ord('n'):  # Siguiente óvalo
            ovalo_actual = (ovalo_actual + 1) % len(coordenadas)
            print(f"▶️  Ovalo {ovalo_actual + 1}: P{coord_actual['id']}{coord_actual['opcion']}")
            
        elif key == ord('m'):  # Óvalo anterior
            ovalo_actual = (ovalo_actual - 1) % len(coordenadas)
            print(f"◀️  Ovalo {ovalo_actual + 1}: P{coord_actual['id']}{coord_actual['opcion']}")
            
        # Movimiento
        elif key == 81:  # Flecha izquierda
            coord_actual["x"] -= 1
        elif key == 83:  # Flecha derecha
            coord_actual["x"] += 1
        elif key == 82:  # Flecha arriba
            coord_actual["y"] -= 1
        elif key == 84:  # Flecha abajo
            coord_actual["y"] += 1
            
        # Tamaño
        elif key == ord('w'):  # Aumentar ancho
            coord_actual["w"] += 1
        elif key == ord('s'):  # Reducir ancho
            coord_actual["w"] = max(5, coord_actual["w"] - 1)
        elif key == ord('a'):  # Aumentar alto
            coord_actual["h"] += 1
        elif key == ord('d'):  # Reducir alto
            coord_actual["h"] = max(5, coord_actual["h"] - 1)
        
        actualizar_display()

# =============================
# PROGRAMA PRINCIPAL
# =============================

# 1. SELECCIONAR ZONA DE RESPUESTAS
print("🖱️  SELECCIÓN DE ZONA DE RESPUESTAS")
zona = seleccionar_zona_manual(img_original, "Selecciona la zona de respuestas")

if zona is None:
    print("❌ Proceso cancelado por el usuario")
    exit()

x1, y1, x2, y2 = zona
img_zona = img_original[y1:y2, x1:x2]

print(f"✅ Zona seleccionada: ({x1}, {y1}) a ({x2}, {y2})")
print(f"📏 Dimensiones de la zona: {img_zona.shape[1]}x{img_zona.shape[0]}")

# 2. DETECCIÓN AUTOMÁTICA DE ÓVALOS
print("\n🔍 DETECTANDO ÓVALOS AUTOMÁTICAMENTE...")
coordenadas_auto = detectar_ovalos_automatico(img_zona)

# 3. AJUSTE MANUAL (OPCIONAL)
print("\n¿Quieres ajustar manualmente los óvalos? (s/n)")
cv2.imshow("Deteccion Automatica", img_zona)
key = cv2.waitKey(0) & 0xFF
cv2.destroyAllWindows()

if key == ord('s') or key == ord('S'):
    print("🔧 INICIANDO AJUSTE MANUAL...")
    coordenadas_finales = ajuste_manual_ovalos(img_zona, coordenadas_auto)
    if coordenadas_finales is None:
        print("❌ Ajuste cancelado, usando detección automática")
        coordenadas_finales = coordenadas_auto
else:
    coordenadas_finales = coordenadas_auto

# 4. GUARDAR CONFIGURACIÓN
configuracion = {
    "coordenadas": coordenadas_finales,
    "zona_seleccionada": {
        "x1": x1, "y1": y1, "x2": x2, "y2": y2
    },
    "dimensiones_originales": img_original.shape[:2],
    "total_preguntas": len(set([c["id"] for c in coordenadas_finales]))
}

with open("configuracion_ovalos.json", "w") as f:
    json.dump(configuracion, f, indent=4)

print(f"💾 Configuración guardada en 'configuracion_ovalos.json'")
print(f"📊 Total de óvalos detectados: {len(coordenadas_finales)}")

# 5. MOSTRAR RESULTADO FINAL
img_resultado = img_original.copy()

# Dibujar zona seleccionada
cv2.rectangle(img_resultado, (x1, y1), (x2, y2), (0, 255, 0), 3)

# Dibujar todos los óvalos detectados
for coord in coordenadas_finales:
    # Ajustar coordenadas a la imagen original
    x_abs = x1 + coord["x"]
    y_abs = y1 + coord["y"]
    
    cv2.rectangle(img_resultado, (x_abs, y_abs), 
                 (x_abs + coord["w"], y_abs + coord["h"]), (0, 0, 255), 2)
    
    # Etiquetar cada óvalo
    cv2.putText(img_resultado, f"{coord['id']}{coord['opcion']}", 
               (x_abs, y_abs - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

# Redimensionar para visualización si es muy grande
alto_max = 800
if img_resultado.shape[0] > alto_max:
    escala_vis = alto_max / img_resultado.shape[0]
    ancho_vis = int(img_resultado.shape[1] * escala_vis)
    img_vis = cv2.resize(img_resultado, (ancho_vis, alto_max))
else:
    img_vis = img_resultado

cv2.imshow("Resultado Final - Ovalos Detectados", img_vis)
print("\n✅ PROCESO COMPLETADO")
print("Presiona cualquier tecla para cerrar...")
cv2.waitKey(0)
cv2.destroyAllWindows()