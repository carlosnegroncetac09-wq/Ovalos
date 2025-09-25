import cv2
import json
import numpy as np
from pdf2image import convert_from_path
import math

# =============================
# CONFIGURACIÓN GLOBAL
# =============================
CONFIG_FILE = "configuracion_completa.json"
UMBRAL_BASE = 0.40

def cargar_configuracion():
    """Cargar configuración base para referencia"""
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def encontrar_numero_pregunta(img, numero_pregunta=1):
    """Encontrar la posición del número de pregunta usando template matching"""
    # Convertir a escala de grises
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Crear un template simple del número (podemos mejorarlo después)
    # Por ahora, buscaremos áreas con texto que coincidan con el patrón del número
    height, width = gray.shape
    
    # Buscar en la zona izquierda donde suelen estar los números de pregunta
    zona_busqueda = gray[0:height, 0:width//3]
    
    # Usar detección de contornos para encontrar números
    _, thresh = cv2.threshold(zona_busqueda, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Encontrar contornos
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Filtrar contornos por tamaño (para encontrar números)
    posibles_numeros = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        # Los números de pregunta suelen ser pequeños y estar alineados
        if 10 < w < 50 and 15 < h < 40:
            # Ajustar coordenadas a la imagen completa
            x_global = x
            y_global = y
            posibles_numeros.append((x_global, y_global, w, h))
    
    # Ordenar por posición Y (de arriba a abajo)
    posibles_numeros.sort(key=lambda rect: rect[1])
    
    if len(posibles_numeros) >= numero_pregunta:
        return posibles_numeros[numero_pregunta - 1]  # Devolver el enésimo número
    
    return None

def calcular_transformacion(punto_referencia_original, punto_referencia_actual):
    """Calcular transformación necesaria basada en la posición del número de referencia"""
    x_orig, y_orig = punto_referencia_original
    x_actual, y_actual = punto_referencia_actual
    
    # Calcular desplazamiento
    dx = x_actual - x_orig
    dy = y_actual - y_orig
    
    # Por ahora, solo usamos traslación. Podemos agregar rotación después si es necesario
    return dx, dy, 0  # dx, dy, angulo_rotacion

def aplicar_transformacion_coordenadas(coordenadas, dx, dy, angulo=0, centro_rotacion=None):
    """Aplicar transformación a todas las coordenadas"""
    coordenadas_transformadas = []
    
    for coord in coordenadas:
        x_orig, y_orig = coord["x"], coord["y"]
        
        # Aplicar rotación (si hay ángulo)
        if angulo != 0 and centro_rotacion:
            cx, cy = centro_rotacion
            # Trasladar al centro de rotación
            x_rel = x_orig - cx
            y_rel = y_orig - cy
            
            # Rotar
            rad = math.radians(angulo)
            x_rot = x_rel * math.cos(rad) - y_rel * math.sin(rad)
            y_rot = x_rel * math.sin(rad) + y_rel * math.cos(rad)
            
            # Trasladar de vuelta
            x_new = x_rot + cx + dx
            y_new = y_rot + cy + dy
        else:
            # Solo traslación
            x_new = x_orig + dx
            y_new = y_orig + dy
        
        coord_transformada = coord.copy()
        coord_transformada["x"] = int(x_new)
        coord_transformada["y"] = int(y_new)
        coordenadas_transformadas.append(coord_transformada)
    
    return coordenadas_transformadas

def seleccionar_punto_referencia_manual(img, numero_pagina, numero_pregunta=1):
    """Permitir al usuario seleccionar manualmente la posición del número de pregunta"""
    img_seleccion = img.copy()
    punto_seleccionado = None
    
    def click_event(event, x, y, flags, param):
        nonlocal punto_seleccionado
        if event == cv2.EVENT_LBUTTONDOWN:
            punto_seleccionado = (x, y)
            cv2.circle(img_seleccion, (x, y), 8, (0, 0, 255), -1)
            cv2.putText(img_seleccion, f"Numero {numero_pregunta}", (x+10, y-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            cv2.imshow("Seleccionar punto de referencia", img_seleccion)
    
    # Mostrar instrucciones
    cv2.putText(img_seleccion, f"PAGINA {numero_pagina}", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.putText(img_seleccion, f"Selecciona el NUMERO {numero_pregunta} de la primera pregunta", (10, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    cv2.putText(img_seleccion, "Haz clic en el centro del numero", (10, 90), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    cv2.imshow("Seleccionar punto de referencia", img_seleccion)
    cv2.setMouseCallback("Seleccionar punto de referencia", click_event)
    
    print(f"🖱️ Selecciona el número {numero_pregunta} de la primera pregunta en la página {numero_pagina}")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    return punto_seleccionado

def verificar_y_ajustar_pagina(img_pagina, coordenadas_base, numero_pagina, config):
    """Verificar y ajustar coordenadas basándose en el número de pregunta"""
    print(f"\n🔍 VERIFICANDO PÁGINA {numero_pagina}")
    
    # 1. Intentar encontrar automáticamente el número 1
    numero_referencia = encontrar_numero_pregunta(img_pagina, 1)
    
    if numero_referencia is None:
        print("❌ No se pudo encontrar el número automáticamente. Selección manual requerida.")
        # Selección manual del número 1
        punto_actual = seleccionar_punto_referencia_manual(img_pagina, numero_pagina, 1)
        if punto_actual is None:
            return None
        x_actual, y_actual = punto_actual
        w, h = 20, 20  # Tamaño estimado
    else:
        x_actual, y_actual, w, h = numero_referencia
        print(f"✅ Número 1 encontrado en posición: ({x_actual}, {y_actual})")
    
    # 2. Obtener la posición de referencia ORIGINAL (de cuando generamos las coordenadas)
    # Necesitamos saber dónde estaba el número 1 en la página original
    print("📏 Necesitamos la posición ORIGINAL del número 1...")
    punto_original = seleccionar_punto_referencia_manual(img_pagina, numero_pagina, 1)
    if punto_original is None:
        return None
    
    x_original, y_original = punto_original
    
    # 3. Calcular transformación necesaria
    dx = x_actual - x_original
    dy = y_actual - y_original
    
    print(f"📐 Transformación calculada: dx={dx}, dy={dy}")
    
    # 4. Aplicar transformación a todas las coordenadas
    coordenadas_ajustadas = aplicar_transformacion_coordenadas(coordenadas_base, dx, dy)
    
    # 5. Verificar resultado
    img_verificacion = img_pagina.copy()
    
    # Dibujar punto de referencia
    cv2.circle(img_verificacion, (x_actual, y_actual), 8, (255, 0, 0), -1)
    cv2.putText(img_verificacion, "Punto referencia", (x_actual+10, y_actual-10), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 0, 0), 1)
    
    # Dibujar coordenadas ajustadas
    for coord in coordenadas_ajustadas[:20]:  # Solo primeras 20 para no saturar
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        cv2.rectangle(img_verificacion, (x, y), (x+w, y+h), (0, 255, 0), 2)
    
    cv2.putText(img_verificacion, f"PAGINA {numero_pagina} - VERIFICACION", (10, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    cv2.putText(img_verificacion, "¿Los cuadros VERDES coinciden con los ovalos?", (10, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    cv2.putText(img_verificacion, "S: Aceptar - N: Reajustar - ESC: Cancelar", (10, 90), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    
    cv2.imshow("Verificacion de ajuste", img_verificacion)
    key = cv2.waitKey(0) & 0xFF
    cv2.destroyAllWindows()
    
    if key == ord('s') or key == ord('S'):
        return coordenadas_ajustadas
    elif key == ord('n') or key == ord('N'):
        # Intentar con ajuste más fino
        return ajuste_fino_interactivo(img_pagina, coordenadas_ajustadas, numero_pagina)
    else:
        return None

def ajuste_fino_interactivo(img_pagina, coordenadas, numero_pagina):
    """Ajuste fino interactivo si el ajuste automático no fue suficiente"""
    print(f"🔧 AJUSTE FINO - PÁGINA {numero_pagina}")
    
    dx, dy = 0, 0
    ajustando = True
    
    while ajustando:
        img_ajuste = img_pagina.copy()
        coordenadas_ajustadas = aplicar_transformacion_coordenadas(coordenadas, dx, dy)
        
        # Dibujar coordenadas
        for coord in coordenadas_ajustadas[:30]:  # Mostrar solo algunas
            x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
            cv2.rectangle(img_ajuste, (x, y), (x+w, y+h), (0, 255, 0), 2)
        
        # Mostrar controles
        info = [
            f"PAGINA {numero_pagina} - AJUSTE FINO",
            f"Desplazamiento X: {dx} (A/Z)",
            f"Desplazamiento Y: {dy} (S/X)", 
            "ESPACIO: Aceptar  -  ESC: Cancelar"
        ]
        
        for i, texto in enumerate(info):
            cv2.putText(img_ajuste, texto, (10, 30 + i*25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        cv2.imshow("Ajuste fino manual", img_ajuste)
        key = cv2.waitKey(0) & 0xFF
        
        if key == ord('a'): dx += 1
        elif key == ord('z'): dx -= 1
        elif key == ord('s'): dy += 1
        elif key == ord('x'): dy -= 1
        elif key == 32:  # ESPACIO
            ajustando = False
            cv2.destroyAllWindows()
            return coordenadas_ajustadas
        elif key == 27:  # ESC
            cv2.destroyAllWindows()
            return None
    
    return coordenadas_ajustadas

def procesar_pagina_con_referencia(img_pil, config, numero_pagina, umbral):
    """Procesar una página individual usando referencia de números"""
    # Convertir y procesar imagen
    img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    recorte = config["config_recorte"]
    img_recortada = img[recorte['y_inicio']:recorte['y_final'], 
                       recorte['x_inicio']:recorte['x_final']]
    
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    img_final = cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))
    
    # Verificar y ajustar coordenadas
    coordenadas_base = config["coordenadas"]
    coordenadas_ajustadas = verificar_y_ajustar_pagina(img_final, coordenadas_base, numero_pagina, config)
    
    if coordenadas_ajustadas is None:
        return None, None
    
    # Detectar respuestas
    resultados = detectar_respuestas_pagina(img_final, coordenadas_ajustadas, umbral, numero_pagina)
    return resultados, img_final

def detectar_respuestas_pagina(img_pagina, coordenadas, umbral, numero_pagina):
    """Detectar respuestas en una página"""
    img_procesada = preprocesar_imagen(img_pagina)
    resultados = []
    
    for coord in coordenadas:
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        
        if (x < 0 or y < 0 or x+w > img_pagina.shape[1] or y+h > img_pagina.shape[0]):
            continue
            
        roi = img_procesada[y:y+h, x:x+w]
        if roi.size == 0:
            continue
            
        pixeles_oscuros = np.sum(roi == 255)
        porcentaje = pixeles_oscuros / (w * h)
        marcado = porcentaje > umbral
        
        resultados.append({
            "id": coord["id"], "opcion": coord["opcion"], 
            "pagina": numero_pagina,
            "marcado": marcado, "porcentaje": round(porcentaje, 3),
            "x": x, "y": y
        })
    
    return resultados

def preprocesar_imagen(img):
    """Preprocesamiento para detección"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    filtered = cv2.bilateralFilter(gray, 9, 75, 75)
    thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                  cv2.THRESH_BINARY_INV, 15, 5)
    kernel = np.ones((2,2), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    return thresh

def main():
    """Función principal"""
    RUTA_PDF = r"img\Grupo_A.pdf"
    UMBRAL = 0.40
    
    print("🚀 SISTEMA DE PROCESAMIENTO CON REFERENCIA POR NÚMEROS")
    print("="*70)
    
    try:
        # Cargar configuración
        config = cargar_configuracion()
        
        # Convertir PDF
        pages = convert_from_path(RUTA_PDF, dpi=100)
        total_paginas = len(pages)
        
        resultados_totales = []
        
        for numero_pagina, page in enumerate(pages, 1):
            print(f"\n📄 PROCESANDO PÁGINA {numero_pagina}/{total_paginas}")
            
            resultados_pagina, img_procesada = procesar_pagina_con_referencia(
                page, config, numero_pagina, UMBRAL)
            
            if resultados_pagina is None:
                print(f"⏹️ Saltando página {numero_pagina}")
                continue
            
            resultados_totales.extend(resultados_pagina)
            print(f"✅ Página {numero_pagina} procesada: {len(resultados_pagina)} opciones analizadas")
        
        # Analizar resultados
        if resultados_totales:
            # Agrupar por pregunta
            preguntas = {}
            for res in resultados_totales:
                id_preg = res["id"]
                if id_preg not in preguntas:
                    preguntas[id_preg] = []
                preguntas[id_preg].append(res)
            
            # Calcular estadísticas
            validas = multiples = sin_respuesta = 0
            respuestas_finales = {}
            
            for id_preg, opciones in preguntas.items():
                marcadas = [op for op in opciones if op["marcado"]]
                
                if len(marcadas) == 1:
                    validas += 1
                    estado = "VÁLIDA"
                elif len(marcadas) > 1:
                    multiples += 1
                    estado = "MÚLTIPLE"
                else:
                    sin_respuesta += 1
                    estado = "SIN RESPUESTA"
                
                respuestas_finales[id_preg] = estado
            
            # Mostrar resultados
            print("\n" + "="*70)
            print("🎯 RESULTADOS FINALES")
            print("="*70)
            print(f"📊 Páginas procesadas: {total_paginas}")
            print(f"✅ Preguntas válidas: {validas}")
            print(f"⚠️  Preguntas múltiples: {multiples}") 
            print(f"❌ Preguntas sin respuesta: {sin_respuesta}")
            
            # Guardar
            with open("resultado_por_referencia.json", "w") as f:
                json.dump({
                    "preguntas": respuestas_finales,
                    "estadisticas": {
                        "total_preguntas": len(preguntas),
                        "validas": validas,
                        "multiples": multiples,
                        "sin_respuesta": sin_respuesta
                    },
                    "detalles": resultados_totales
                }, f, indent=2)
            
            print("💾 Resultados guardados en 'resultado_por_referencia.json'")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()