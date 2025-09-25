import cv2
import json
import numpy as np
from pdf2image import convert_from_path

# =============================
# CONFIGURACIÓN GLOBAL
# =============================
CONFIG_FILE = "configuracion_completa.json"
UMBRAL_BASE = 0.40

def cargar_configuracion():
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def procesar_imagen_pagina(img_pil, config):
    img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    recorte = config["config_recorte"]
    img_recortada = img[recorte['y_inicio']:recorte['y_final'], 
                       recorte['x_inicio']:recorte['x_final']]
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    return cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))

def preprocesar_imagen(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    filtered = cv2.bilateralFilter(gray, 9, 75, 75)
    thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                  cv2.THRESH_BINARY_INV, 15, 5)
    kernel = np.ones((2,2), np.uint8)
    return cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

def verificar_coincidencia_pagina(img_pagina, coordenadas_base, numero_pagina):
    img_verificacion = img_pagina.copy()
    
    for coord in coordenadas_base:
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        cv2.rectangle(img_verificacion, (x, y), (x+w, y+h), (0, 255, 0), 2)
    
    cv2.putText(img_verificacion, f"PAGINA {numero_pagina} - VERIFICACION", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    cv2.putText(img_verificacion, "¿Los cuadros VERDES coinciden con los ovalos?", (10, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    cv2.putText(img_verificacion, "S: SI coinciden - N: NO coinciden - ESC: Salir", (10, 90), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    cv2.imshow("VERIFICACION DE COINCIDENCIA", img_verificacion)
    key = cv2.waitKey(0) & 0xFF
    cv2.destroyAllWindows()
    
    if key == ord('s') or key == ord('S'):
        return True, None
    elif key == ord('n') or key == ord('N'):
        return False, img_pagina
    else:
        return None, None

def ajustar_coordenadas_por_columna(img_pagina, coordenadas_base, numero_pagina, config):
    """Ajuste interactivo por columna con posibilidad de reintento"""
    parametros_columnas = config.get("parametros_columnas", [])
    puntos_originales = config.get("config_puntos", [])
    
    if not parametros_columnas:
        num_columnas = 6
        parametros_columnas = []
        for col in range(num_columnas):
            parametros_columnas.append({
                'desplazamiento_x': 30, 'desplazamiento_inicial_x': -45,
                'correccion_y': 0, 'w': 20, 'h': 20
            })
    
    num_filas, num_columnas, total_preguntas = 17, 6, 99
    opciones = ["A", "B", "C", "D"]
    columna_actual = 0
    
    while True:  # Bucle principal para permitir reintentos
        ajustando = True
        while ajustando:
            img_ajuste = img_pagina.copy()
            coordenadas_ajustadas = []
            contador = 0
            
            for col in range(num_columnas):
                if col < len(puntos_originales) // 2:
                    (x1, y1) = puntos_originales[col*2]
                    (x2, y2) = puntos_originales[col*2 + 1]
                    dy = (y2 - y1) / (num_filas - 1)
                    x_col = int((x1 + x2) / 2)
                    
                    params = parametros_columnas[col]
                    
                    for fila in range(num_filas):
                        contador += 1
                        if contador > total_preguntas: break
                        
                        for i, opcion in enumerate(opciones):
                            x = int(x_col + params['desplazamiento_inicial_x'] + i * params['desplazamiento_x'])
                            y = int(y1 + fila * dy + params['correccion_y'])
                            
                            color = (0, 255, 0) if col != columna_actual else (255, 0, 0)
                            grosor = 1 if col != columna_actual else 3
                            
                            coordenadas_ajustadas.append({
                                "id": contador, "opcion": opcion, 
                                "x": x, "y": y, "w": params['w'], "h": params['h'],
                                "color": color, "grosor": grosor
                            })
            
            # Dibujar
            for c in coordenadas_ajustadas:
                cv2.rectangle(img_ajuste, (c["x"], c["y"]), 
                             (c["x"]+c["w"], c["y"]+c["h"]), c["color"], c["grosor"])
                if c["grosor"] == 3:
                    cv2.putText(img_ajuste, f"{c['id']}{c['opcion']}", 
                               (c["x"], c["y"]-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255,0,0), 1)
            
            # Información
            params_actual = parametros_columnas[columna_actual]
            info_texto = [
                f"PAGINA {numero_pagina} - COLUMNA: {columna_actual + 1}",
                f"Desplazamiento X: {params_actual['desplazamiento_x']} (A/Z)",
                f"Desplazamiento Inicial: {params_actual['desplazamiento_inicial_x']} (S/X)",
                f"Correccion Y: {params_actual['correccion_y']} (D/C)",
                f"Ancho/Alto: {params_actual['w']}/{params_actual['h']} (F/V - G/B)",
                "N/M: Cambiar columna  ESPACIO: Aceptar  R: Reintentar  ESC: Salir"
            ]
            
            for i, texto in enumerate(info_texto):
                cv2.putText(img_ajuste, texto, (10, 30 + i*25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            cv2.imshow(f"AJUSTE Página {numero_pagina}", img_ajuste)
            key = cv2.waitKey(0) & 0xFF
            params_actual = parametros_columnas[columna_actual]
            
            if key == ord('a'): params_actual['desplazamiento_x'] += 1
            elif key == ord('z'): params_actual['desplazamiento_x'] -= 1
            elif key == ord('s'): params_actual['desplazamiento_inicial_x'] += 1
            elif key == ord('x'): params_actual['desplazamiento_inicial_x'] -= 1
            elif key == ord('d'): params_actual['correccion_y'] += 1
            elif key == ord('c'): params_actual['correccion_y'] -= 1
            elif key == ord('f'): params_actual['w'] += 1
            elif key == ord('v'): params_actual['w'] -= 1
            elif key == ord('g'): params_actual['h'] += 1
            elif key == ord('b'): params_actual['h'] -= 1
            elif key == ord('n'): 
                columna_actual = (columna_actual + 1) % num_columnas
                print(f"🔷 Columna {columna_actual + 1}")
            elif key == ord('m'): 
                columna_actual = (columna_actual - 1) % num_columnas
                print(f"🔷 Columna {columna_actual + 1}")
            elif key == 32:  # ESPACIO - Aceptar ajuste
                cv2.destroyAllWindows()
                # Generar coordenadas finales
                coordenadas_finales = []
                contador_final = 0
                for col in range(num_columnas):
                    if col < len(puntos_originales) // 2:
                        (x1, y1) = puntos_originales[col*2]
                        (x2, y2) = puntos_originales[col*2 + 1]
                        dy = (y2 - y1) / (num_filas - 1)
                        x_col = int((x1 + x2) / 2)
                        params = parametros_columnas[col]
                        for fila in range(num_filas):
                            contador_final += 1
                            if contador_final > total_preguntas: break
                            for i, opcion in enumerate(opciones):
                                x = int(x_col + params['desplazamiento_inicial_x'] + i * params['desplazamiento_x'])
                                y = int(y1 + fila * dy + params['correccion_y'])
                                coordenadas_finales.append({
                                    "id": contador_final, "opcion": opcion, 
                                    "x": x, "y": y, "w": params['w'], "h": params['h']
                                })
                return coordenadas_finales, parametros_columnas, "ajuste"
            elif key == ord('r') or key == ord('R'):  # Reintentar desde cero
                cv2.destroyAllWindows()
                print("🔄 Reintentando ajuste...")
                break  # Rompe el bucle interno, reinicia el ajuste
            elif key == 27:  # ESC - Cancelar
                cv2.destroyAllWindows()
                return None, None, "cancelado"

def detectar_respuestas_con_umbral_ajustable(img_pagina, coordenadas, umbral_inicial, numero_pagina):
    """Detección con ajuste interactivo del umbral"""
    img_procesada = preprocesar_imagen(img_pagina)
    umbral_actual = umbral_inicial
    
    while True:  # Bucle para ajustar umbral
        img_resultado = img_pagina.copy()
        resultados = []
        estadisticas = {"marcados": 0, "total": 0}
        
        for coord in coordenadas:
            x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
            if (x < 0 or y < 0 or x+w > img_pagina.shape[1] or y+h > img_pagina.shape[0]):
                continue
                
            roi = img_procesada[y:y+h, x:x+w]
            if roi.size == 0: continue
                
            pixeles_oscuros = np.sum(roi == 255)
            porcentaje = pixeles_oscuros / (w * h)
            marcado = porcentaje > umbral_actual
            
            color = (0, 255, 0) if marcado else (0, 0, 255)
            cv2.rectangle(img_resultado, (x, y), (x+w, y+h), color, 2)
            
            if marcado:
                cv2.putText(img_resultado, f"{coord['id']}{coord['opcion']} ✓", 
                           (x, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
                estadisticas["marcados"] += 1
            
            estadisticas["total"] += 1
            resultados.append({
                "id": coord["id"], "opcion": coord["opcion"], "pagina": numero_pagina,
                "marcado": marcado, "porcentaje": round(porcentaje, 3)
            })
        
        # Mostrar información del umbral
        cv2.putText(img_resultado, f"UMBRAL: {umbral_actual:.2f} (Q/E: ajustar)", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        cv2.putText(img_resultado, f"Marcados: {estadisticas['marcados']}/{estadisticas['total']}", (10, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        cv2.putText(img_resultado, "ESPACIO: Aceptar  R: Reajustar coordenadas  ESC: Cancelar", (10, 90), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        
        cv2.imshow(f"DETECCION Página {numero_pagina} - Ajusta umbral", img_resultado)
        key = cv2.waitKey(0) & 0xFF
        
        if key == ord('q') or key == ord('Q'):  # Aumentar umbral
            umbral_actual = min(0.8, umbral_actual + 0.05)
            print(f"📊 Umbral aumentado a: {umbral_actual:.2f}")
        elif key == ord('e') or key == ord('E'):  # Disminuir umbral
            umbral_actual = max(0.1, umbral_actual - 0.05)
            print(f"📊 Umbral disminuido a: {umbral_actual:.2f}")
        elif key == ord('r') or key == ord('R'):  # Reajustar coordenadas
            cv2.destroyAllWindows()
            return None, None, "reajustar"
        elif key == 32:  # ESPACIO - Aceptar
            cv2.destroyAllWindows()
            return resultados, img_resultado, umbral_actual
        elif key == 27:  # ESC - Cancelar
            cv2.destroyAllWindows()
            return None, None, "cancelado"

def procesar_pagina_con_reintentos(page, numero_pagina, config, umbral_global):
    """Procesar una página con posibilidad de reintentos múltiples"""
    img_pagina = procesar_imagen_pagina(page, config)
    coordenadas_base = config["coordenadas"]
    
    while True:  # Bucle principal de reintentos
        # 1. VERIFICAR COINCIDENCIA
        coinciden, _ = verificar_coincidencia_pagina(img_pagina, coordenadas_base, numero_pagina)
        if coinciden is None: return None, None, "cancelado"
        
        if not coinciden:
            # 2. AJUSTAR COORDENADAS
            coordenadas_ajustadas, parametros, estado_ajuste = ajustar_coordenadas_por_columna(
                img_pagina, coordenadas_base, numero_pagina, config)
            if estado_ajuste == "cancelado": return None, None, "cancelado"
            coordenadas_usar = coordenadas_ajustadas
        else:
            coordenadas_usar = coordenadas_base
        
        # 3. DETECTAR CON UMBRAL AJUSTABLE
        resultados, img_resultado, estado_deteccion = detectar_respuestas_con_umbral_ajustable(
            img_pagina, coordenadas_usar, umbral_global, numero_pagina)
        
        if estado_deteccion == "reajustar":
            print("🔄 Volviendo a ajustar coordenadas...")
            continue  # Vuelve al inicio del bucle
        elif estado_deteccion == "cancelado":
            return None, None, "cancelado"
        else:
            # Éxito - retornar resultados
            return resultados, img_resultado, estado_deteccion  # estado_deteccion es el umbral usado

def procesar_todas_las_paginas(ruta_pdf, umbral_inicial=UMBRAL_BASE):
    print("📖 CARGANDO PDF...")
    config = cargar_configuracion()
    pages = convert_from_path(ruta_pdf, dpi=100)
    total_paginas = len(pages)
    print(f"✅ PDF cargado: {total_paginas} páginas")
    
    resultados_totales = []
    ajustes_por_pagina = {}
    umbral_actual = umbral_inicial
    
    for numero_pagina, page in enumerate(pages, 1):
        print(f"\n📄 PROCESANDO PÁGINA {numero_pagina}/{total_paginas}")
        print(f"📊 Umbral inicial: {umbral_actual:.2f}")
        
        resultados_pagina, img_resultado, estado = procesar_pagina_con_reintentos(
            page, numero_pagina, config, umbral_actual)
        
        if estado == "cancelado":
            print("⏹️ Proceso cancelado por el usuario")
            return None
        
        if resultados_pagina:
            # Actualizar umbral para la siguiente página (usar el último que funcionó)
            if isinstance(estado, (int, float)):
                umbral_actual = estado
                print(f"✅ Umbral actualizado a: {umbral_actual:.2f}")
            
            resultados_totales.extend(resultados_pagina)
            ajustes_por_pagina[numero_pagina] = {"procesada": True, "umbral": umbral_actual}
            
            # Mostrar resultado temporal
            cv2.imshow(f"PAGINA {numero_pagina} - RESULTADO FINAL", img_resultado)
            print(f"✅ Página {numero_pagina} completada. Presiona cualquier tecla...")
            cv2.waitKey(0)
            cv2.destroyAllWindows()
        else:
            ajustes_por_pagina[numero_pagina] = {"procesada": False}
            print(f"❌ Página {numero_pagina} no procesada")
    
    return resultados_totales, ajustes_por_pagina, total_paginas, umbral_actual

def main():
    RUTA_PDF = r"img\Grupo_A2.pdf"
    UMBRAL = 0.40
    
    print("🚀 SISTEMA CON REINTENTOS Y AJUSTE DE UMBRAL")
    print("="*70)
    
    try:
        resultados, ajustes, total_paginas, umbral_final = procesar_todas_las_paginas(RUTA_PDF, UMBRAL)
        
        if resultados is None:
            return
        
        # ... (análisis y guardado de resultados - igual que antes)
        print(f"\n✅ Procesamiento completado! Umbral final: {umbral_final:.2f}")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()