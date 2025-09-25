import cv2
import json
import numpy as np
from pdf2image import convert_from_path

def reconstruir_y_detectar():
    print("🔄 RECONSTRUYENDO COORDENADAS DESDE CERO...")
    
    # 1. Cargar configuración
    with open("configuracion_completa.json", 'r') as f:
        config = json.load(f)
    
    # 2. Procesar imagen
    pages = convert_from_path(r"img\doco.pdf", dpi=100)
    img_pil = pages[0]
    img_original = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    
    # Aplicar recorte y escala
    recorte = config["config_recorte"]
    img_recortada = img_original[recorte['y_inicio']:recorte['y_final'], 
                               recorte['x_inicio']:recorte['x_final']]
    
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    img_final = cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))
    
    # 3. RECONSTRUIR coordenadas usando los puntos originales y parámetros
    parametros_columnas = config["parametros_columnas"]
    puntos_originales = config["config_puntos"]
    
    coordenadas_reconstruidas = []
    num_filas = 17
    num_columnas = 6
    total_preguntas = 99
    opciones = ["A", "B", "C", "D"]
    contador = 0
    
    print("🔧 Reconstruyendo coordenadas con ajustes por columna...")
    
    for col in range(num_columnas):
        if col * 2 + 1 < len(puntos_originales):
            (x1, y1) = puntos_originales[col*2]
            (x2, y2) = puntos_originales[col*2 + 1]
            dy = (y2 - y1) / (num_filas - 1)
            x_col = int((x1 + x2) / 2)
            
            # Usar parámetros específicos de esta columna
            if col < len(parametros_columnas):
                params = parametros_columnas[col]
            else:
                params = {'desplazamiento_x': 30, 'desplazamiento_inicial_x': -45, 
                         'correccion_y': 0, 'w': 20, 'h': 20}
            
            for fila in range(num_filas):
                contador += 1
                if contador > total_preguntas:
                    break
                
                for i, opcion in enumerate(opciones):
                    x = int(x_col + params['desplazamiento_inicial_x'] + i * params['desplazamiento_x'])
                    y = int(y1 + fila * dy + params['correccion_y'])
                    
                    coordenadas_reconstruidas.append({
                        "id": contador, 
                        "opcion": opcion, 
                        "x": x, 
                        "y": y, 
                        "w": params['w'], 
                        "h": params['h']
                    })
    
    print(f"✅ Reconstruidas {len(coordenadas_reconstruidas)} coordenadas")
    
    # 4. VERIFICAR coincidencia
    img_verificacion = img_final.copy()
    for coord in coordenadas_reconstruidas[:20]:  # Solo primeras 20 para prueba
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        cv2.rectangle(img_verificacion, (x, y), (x+w, y+h), (0, 255, 0), 2)
    
    cv2.imshow("VERIFICACIÓN RECONSTRUCCIÓN", img_verificacion)
    print("🔍 ¿Los cuadros VERDES coinciden AHORA con los óvalos?")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    # 5. DETECTAR respuestas
    umbral = 0.20
    img_procesada = cv2.cvtColor(img_final, cv2.COLOR_BGR2GRAY)
    img_procesada = cv2.GaussianBlur(img_procesada, (3, 3), 0)
    img_procesada = cv2.adaptiveThreshold(img_procesada, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                         cv2.THRESH_BINARY_INV, 11, 2)
    
    img_resultado = img_final.copy()
    resultados = []
    
    for coord in coordenadas_reconstruidas:
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        
        if (x < 0 or y < 0 or x+w > img_final.shape[1] or y+h > img_final.shape[0]):
            continue
            
        roi = img_procesada[y:y+h, x:x+w]
        if roi.size == 0:
            continue
            
        pixeles_oscuros = np.sum(roi == 255)
        porcentaje = pixeles_oscuros / (w * h)
        marcado = porcentaje > umbral
        
        color = (0, 255, 0) if marcado else (0, 0, 255)
        cv2.rectangle(img_resultado, (x, y), (x+w, y+h), color, 2)
        
        if marcado:
            cv2.putText(img_resultado, f"{coord['id']}{coord['opcion']} ✓", 
                       (x, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
            print(f"✅ {coord['id']}{coord['opcion']}: MARCADO ({porcentaje:.1%})")
        
        resultados.append({
            "id": coord["id"], "opcion": coord["opcion"], 
            "marcado": marcado, "porcentaje": round(porcentaje, 3)
        })
    
    # 6. Mostrar resultados finales
    cv2.imshow("RESULTADO FINAL - VERDE: marcado, ROJO: no marcado", img_resultado)
    print("\n🎯 PRESIONA CUALQUIER TECLA PARA SALIR")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    return resultados

# Ejecutar
resultados = reconstruir_y_detectar()