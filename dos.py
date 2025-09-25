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

# Convertir PDF a imagen
pages = convert_from_path(ruta_pdf, dpi=100)
img_pil = pages[pagina-1]
img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

# =============================
# RECORTE (GUARDAR ESTOS VALORES)
# =============================
x_inicio, x_final = 0, 826
y_inicio, y_final = 473, 1161
img = img[y_inicio:y_final, x_inicio:x_final]

# =============================
# ESCALAR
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
num_opciones = 4

# =============================
# SELECCIÓN DE PUNTOS
# =============================
print("👉 Selecciona 2 puntos por columna (arriba y abajo).")
coords = []

def click_event(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        coords.append((x, y))
        cv2.circle(img_resized, (x, y), 5, (0, 0, 255), -1)
        cv2.putText(img_resized, f"{len(coords)}", (x+10, y-10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,255), 2)
        cv2.imshow("Seleccion", img_resized)
        print(f"Punto {len(coords)} seleccionado: ({x}, {y})")

cv2.imshow("Seleccion", img_resized)
cv2.setMouseCallback("Seleccion", click_event)
print(f"Necesitas seleccionar {num_columnas * 2} puntos (2 por cada columna)")
cv2.waitKey(0)
cv2.destroyAllWindows()

# =============================
# FUNCIÓN DE CALIBRACIÓN POR COLUMNA INDIVIDUAL (MODIFICADA)
# =============================
def ajustar_columnas_individualmente(img_base, coords, num_filas, num_columnas, total_preguntas):
    opciones = ["A", "B", "C", "D"]
    
    # Inicializar parámetros por columna
    parametros_columnas = []
    for col in range(num_columnas):
        parametros_columnas.append({
            'desplazamiento_x': 30,
            'desplazamiento_inicial_x': -45,
            'correccion_y': 0,
            'w': 20,
            'h': 20
        })
    
    columna_actual = 0
    ajustando = True
    
    print("\n🎯 AJUSTE POR COLUMNA INDIVIDUAL")
    print("Teclas de ajuste para la columna actual:")
    print("A/Z: Desplazamiento horizontal entre óvalos")
    print("S/X: Desplazamiento inicial X")
    print("D/C: Corrección vertical Y")
    print("F/V: Ancho del cuadro")
    print("G/B: Alto del cuadro")
    print("N/M: Cambiar de columna (Next/Previous)")
    print("ESPACIO: Guardar todo")
    print("ESC: Salir")
    
    while ajustando:
        preview_ajuste = img_base.copy()
        coordenadas_ajustadas = []
        contador = 0
        
        # Calcular coordenadas para todas las columnas
        for col in range(num_columnas):
            if col * 2 + 1 < len(coords):
                (x1, y1) = coords[col*2]
                (x2, y2) = coords[col*2 + 1]
                dy = (y2 - y1) / (num_filas - 1)
                x_col = int((x1 + x2) / 2)
                
                # Usar parámetros específicos de esta columna
                params = parametros_columnas[col]
                
                for fila in range(num_filas):
                    contador += 1
                    if contador > total_preguntas:
                        break
                    
                    for i, opcion in enumerate(opciones):
                        x = int(x_col + params['desplazamiento_inicial_x'] + i * params['desplazamiento_x'])
                        y = int(y1 + fila * dy + params['correccion_y'])
                        
                        # Resaltar la columna actual
                        color = (0, 255, 0)  # Verde para otras columnas
                        grosor = 1
                        
                        if col == columna_actual:
                            color = (255, 0, 0)  # Azul para columna actual
                            grosor = 3
                        
                        coordenadas_ajustadas.append({
                            "id": contador, 
                            "opcion": opcion, 
                            "x": x, 
                            "y": y, 
                            "w": params['w'], 
                            "h": params['h'],
                            "color": color,
                            "grosor": grosor
                        })
        
        # Dibujar todos los cuadros
        for c in coordenadas_ajustadas:
            cv2.rectangle(preview_ajuste, (c["x"], c["y"]), 
                         (c["x"]+c["w"], c["y"]+c["h"]), c["color"], c["grosor"])
            
            if c["grosor"] == 3:  # Solo poner texto en columna actual
                cv2.putText(preview_ajuste, f"{c['id']}{c['opcion']}", 
                           (c["x"], c["y"]-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255,0,0), 1)
        
        # Mostrar información
        params_actual = parametros_columnas[columna_actual]
        info_texto = [
            f"COLUMNA ACTUAL: {columna_actual + 1} de {num_columnas}",
            f"Desplazamiento X: {params_actual['desplazamiento_x']}",
            f"Desplazamiento Inicial: {params_actual['desplazamiento_inicial_x']}",
            f"Correccion Y: {params_actual['correccion_y']}",
            f"Ancho/Alto: {params_actual['w']}/{params_actual['h']}",
            "N/M: Cambiar columna  ESPACIO: Guardar  ESC: Salir"
        ]
        
        for i, texto in enumerate(info_texto):
            cv2.putText(preview_ajuste, texto, (10, 30 + i*25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        cv2.imshow("Ajuste por Columna - Columna actual en AZUL", preview_ajuste)
        
        key = cv2.waitKey(0) & 0xFF
        params_actual = parametros_columnas[columna_actual]
        
        # Manejar teclas de ajuste para la columna actual
        if key == ord('a'): 
            params_actual['desplazamiento_x'] += 1
            print(f"Col {columna_actual+1} - Desplazamiento X: {params_actual['desplazamiento_x']}")
        elif key == ord('z'): 
            params_actual['desplazamiento_x'] -= 1
            print(f"Col {columna_actual+1} - Desplazamiento X: {params_actual['desplazamiento_x']}")
        elif key == ord('s'): 
            params_actual['desplazamiento_inicial_x'] += 1
            print(f"Col {columna_actual+1} - Desplazamiento Inicial: {params_actual['desplazamiento_inicial_x']}")
        elif key == ord('x'): 
            params_actual['desplazamiento_inicial_x'] -= 1
            print(f"Col {columna_actual+1} - Desplazamiento Inicial: {params_actual['desplazamiento_inicial_x']}")
        elif key == ord('d'): 
            params_actual['correccion_y'] += 1
            print(f"Col {columna_actual+1} - Correccion Y: {params_actual['correccion_y']}")
        elif key == ord('c'): 
            params_actual['correccion_y'] -= 1
            print(f"Col {columna_actual+1} - Correccion Y: {params_actual['correccion_y']}")
        elif key == ord('f'): 
            params_actual['w'] += 1
            print(f"Col {columna_actual+1} - Ancho: {params_actual['w']}")
        elif key == ord('v'): 
            params_actual['w'] -= 1
            print(f"Col {columna_actual+1} - Ancho: {params_actual['w']}")
        elif key == ord('g'): 
            params_actual['h'] += 1
            print(f"Col {columna_actual+1} - Alto: {params_actual['h']}")
        elif key == ord('b'): 
            params_actual['h'] -= 1
            print(f"Col {columna_actual+1} - Alto: {params_actual['h']}")
        elif key == ord('n'):  # Siguiente columna
            columna_actual = (columna_actual + 1) % num_columnas
            print(f"🔷 Cambiando a COLUMNA {columna_actual + 1}")
        elif key == ord('m'):  # Columna anterior
            columna_actual = (columna_actual - 1) % num_columnas
            print(f"🔷 Cambiando a COLUMNA {columna_actual + 1}")
        elif key == 32:  # ESPACIO - Guardar
            print("✅ Ajuste guardado para todas las columnas")
            cv2.destroyAllWindows()
            
            # Crear lista final de coordenadas sin info de visualización
            coordenadas_finales = []
            contador_final = 0
            
            for col in range(num_columnas):
                if col * 2 + 1 < len(coords):
                    (x1, y1) = coords[col*2]
                    (x2, y2) = coords[col*2 + 1]
                    dy = (y2 - y1) / (num_filas - 1)
                    x_col = int((x1 + x2) / 2)
                    
                    params = parametros_columnas[col]
                    
                    for fila in range(num_filas):
                        contador_final += 1
                        if contador_final > total_preguntas:
                            break
                        
                        for i, opcion in enumerate(opciones):
                            x = int(x_col + params['desplazamiento_inicial_x'] + i * params['desplazamiento_x'])
                            y = int(y1 + fila * dy + params['correccion_y'])
                            
                            coordenadas_finales.append({
                                "id": contador_final, 
                                "opcion": opcion, 
                                "x": x, 
                                "y": y, 
                                "w": params['w'], 
                                "h": params['h']
                            })
            
            # RETORNAR ambos: coordenadas Y parámetros
            return coordenadas_finales, parametros_columnas
        elif key == 27:  # ESC - Salir
            print("❌ Ajuste cancelado")
            cv2.destroyAllWindows()
            return None, None

# =============================
# APLICAR CALIBRACIÓN POR COLUMNAS (MODIFICADO)
# =============================
coordenadas, parametros_columnas = ajustar_columnas_individualmente(
    img_resized, coords, num_filas, num_columnas, total_preguntas)

if coordenadas is None:
    print("Proceso cancelado por el usuario")
    exit()

# =============================
# GUARDAR CONFIGURACIÓN COMPLETA (NUEVO)
# =============================
# 1. Guardar coordenadas simples (para compatibilidad)
with open("coordenadas.json", "w") as f:
    json.dump(coordenadas, f, indent=4)

# 2. Guardar configuración COMPLETA (IMPORTANTE)
configuracion_completa = {
    "coordenadas": coordenadas,
    "parametros_columnas": parametros_columnas,  # ← Ahora SÍ está definida
    "config_recorte": {
        'x_inicio': x_inicio,
        'x_final': x_final,
        'y_inicio': y_inicio, 
        'y_final': y_final
    },
    "escala": escala,
    "config_puntos": coords,
    "num_filas": num_filas,
    "num_columnas": num_columnas,
    "total_preguntas": total_preguntas
}

with open("configuracion_completa.json", "w") as f:
    json.dump(configuracion_completa, f, indent=4)

print("✅ Configuración COMPLETA guardada en 'configuracion_completa.json'")

# =============================
# PREVIEW FINAL
# =============================
preview_final = img_resized.copy()
for c in coordenadas:
    cv2.rectangle(preview_final, (c["x"], c["y"]), (c["x"]+c["w"], c["y"]+c["h"]), (0, 255, 0), 2)
    cv2.putText(preview_final, f"{c['id']}{c['opcion']}", (c["x"], c["y"]-5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,255,0), 1)

cv2.imshow("Preview Final - Todas las columnas ajustadas", preview_final)
print("✅ Preview final mostrado. Presiona cualquier tecla para cerrar...")
cv2.waitKey(0)
cv2.destroyAllWindows()

print(f"✅ {len(coordenadas)} cuadros generados")
print(f"💾 Archivos guardados:")
print(f"   - coordenadas.json (compatibilidad)")
print(f"   - configuracion_completa.json (para detección)")