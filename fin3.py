import cv2
import json
import numpy as np
from pdf2image import convert_from_path

# =============================
# CONFIGURACIÓN GLOBAL
# =============================
CONFIG_FILE = "configuracion_completa.json"
UMBRAL_BASE = 0.50

def cargar_configuracion():
    """Cargar configuración base"""
    with open(CONFIG_FILE, 'r') as f:
        return json.load(f)

def procesar_imagen_pagina(img_pil, config):
    """Procesar una página individual"""
    img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    
    # Aplicar recorte
    recorte = config["config_recorte"]
    img_recortada = img[recorte['y_inicio']:recorte['y_final'], 
                       recorte['x_inicio']:recorte['x_final']]
    
    # Aplicar escala
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    img_final = cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))
    
    return img_final

def preprocesar_imagen(img):
    """Preprocesamiento para detección"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    filtered = cv2.bilateralFilter(gray, 9, 75, 75)
    thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                  cv2.THRESH_BINARY_INV, 15, 5)
    kernel = np.ones((2,2), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    return thresh

def verificar_coincidencia_pagina(img_pagina, coordenadas_base, numero_pagina):
    """Verificación interactiva de coincidencia para cada página"""
    img_verificacion = img_pagina.copy()
    
    # Dibujar todas las coordenadas
    for coord in coordenadas_base:
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        cv2.rectangle(img_verificacion, (x, y), (x+w, y+h), (0, 255, 0), 2)
    
    # Mostrar información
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
        return True, None  # Coinciden, no necesita ajuste
    elif key == ord('n') or key == ord('N'):
        return False, img_pagina  # No coinciden, necesita ajuste
    else:  # ESC
        return None, None  # Salir

def ajustar_coordenadas_por_columna(img_pagina, coordenadas_base, numero_pagina, config):
    """Ajuste interactivo por COLUMNA (igual que el generador)"""
    print(f"\n🎯 AJUSTE POR COLUMNA - PÁGINA {numero_pagina}")
    
    # Reconstruir parámetros desde la configuración base
    parametros_columnas = config.get("parametros_columnas", [])
    puntos_originales = config.get("config_puntos", [])
    
    # Si no hay parámetros guardados, crear unos por defecto
    if not parametros_columnas:
        num_columnas = 6
        parametros_columnas = []
        for col in range(num_columnas):
            parametros_columnas.append({
                'desplazamiento_x': 30,
                'desplazamiento_inicial_x': -45,
                'correccion_y': 0,
                'w': 20,
                'h': 20
            })
    
    num_filas = 17
    num_columnas = 6
    total_preguntas = 99
    opciones = ["A", "B", "C", "D"]
    
    columna_actual = 0
    ajustando = True
    
    print("Teclas de ajuste para la columna actual:")
    print("A/Z: Desplazamiento horizontal entre óvalos")
    print("S/X: Desplazamiento inicial X")
    print("D/C: Corrección vertical Y")
    print("F/V: Ancho del cuadro")
    print("G/B: Alto del cuadro")
    print("N/M: Cambiar de columna (Next/Previous)")
    print("ESPACIO: Guardar todo")
    print("ESC: Salir sin guardar")
    
    while ajustando:
        img_ajuste = img_pagina.copy()
        coordenadas_ajustadas = []
        contador = 0
        
        # Calcular coordenadas para todas las columnas
        for col in range(num_columnas):
            if col < len(puntos_originales) // 2:
                (x1, y1) = puntos_originales[col*2]
                (x2, y2) = puntos_originales[col*2 + 1]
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
            cv2.rectangle(img_ajuste, (c["x"], c["y"]), 
                         (c["x"]+c["w"], c["y"]+c["h"]), c["color"], c["grosor"])
            
            if c["grosor"] == 3:  # Solo poner texto en columna actual
                cv2.putText(img_ajuste, f"{c['id']}{c['opcion']}", 
                           (c["x"], c["y"]-5), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255,0,0), 1)
        
        # Mostrar información
        params_actual = parametros_columnas[columna_actual]
        info_texto = [
            f"PAGINA {numero_pagina} - COLUMNA ACTUAL: {columna_actual + 1}",
            f"Desplazamiento X: {params_actual['desplazamiento_x']} (A/Z)",
            f"Desplazamiento Inicial: {params_actual['desplazamiento_inicial_x']} (S/X)",
            f"Correccion Y: {params_actual['correccion_y']} (D/C)",
            f"Ancho/Alto: {params_actual['w']}/{params_actual['h']} (F/V - G/B)",
            "N/M: Cambiar columna  ESPACIO: Guardar  ESC: Salir"
        ]
        
        for i, texto in enumerate(info_texto):
            cv2.putText(img_ajuste, texto, (10, 30 + i*25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        cv2.imshow(f"AJUSTE POR COLUMNA - Página {numero_pagina}", img_ajuste)
        
        key = cv2.waitKey(0) & 0xFF
        params_actual = parametros_columnas[columna_actual]
        
        # Manejar teclas de ajuste (IGUAL QUE EL GENERADOR)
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
                if col < len(puntos_originales) // 2:
                    (x1, y1) = puntos_originales[col*2]
                    (x2, y2) = puntos_originales[col*2 + 1]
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
            
            return coordenadas_finales, parametros_columnas
        elif key == 27:  # ESC - Salir
            print("❌ Ajuste cancelado")
            cv2.destroyAllWindows()
            return None, None

def detectar_respuestas_pagina(img_pagina, coordenadas, umbral, numero_pagina):
    """Detectar respuestas en una página específica"""
    img_procesada = preprocesar_imagen(img_pagina)
    img_resultado = img_pagina.copy()
    
    resultados = []
    detecciones_por_pregunta = {}
    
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
        
        # Dibujar resultado
        color = (0, 255, 0) if marcado else (0, 0, 255)
        cv2.rectangle(img_resultado, (x, y), (x+w, y+h), color, 2)
        
        if marcado:
            cv2.putText(img_resultado, f"{coord['id']}{coord['opcion']} ✓", 
                       (x, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
        
        resultados.append({
            "id": coord["id"], "opcion": coord["opcion"], 
            "pagina": numero_pagina,
            "marcado": marcado, "porcentaje": round(porcentaje, 3)
        })
    
    return resultados, img_resultado

def procesar_todas_las_paginas(ruta_pdf, umbral=UMBRAL_BASE):
    """Procesar todas las páginas del PDF"""
    print("📖 CARGANDO PDF...")
    
    # Cargar configuración base
    config = cargar_configuracion()
    coordenadas_base = config["coordenadas"]
    
    # Convertir todas las páginas
    pages = convert_from_path(ruta_pdf, dpi=100)
    total_paginas = len(pages)
    
    print(f"✅ PDF cargado: {total_paginas} páginas")
    
    resultados_totales = []
    ajustes_por_pagina = {}
    
    for numero_pagina, page in enumerate(pages, 1):
        print(f"\n📄 PROCESANDO PÁGINA {numero_pagina}/{total_paginas}")
        
        # Procesar imagen de la página
        img_pagina = procesar_imagen_pagina(page, config)
        
        # VERIFICACIÓN INTERACTIVA
        coinciden, img_verificacion = verificar_coincidencia_pagina(
            img_pagina, coordenadas_base, numero_pagina)
        
        if coinciden is None:  # Usuario presionó ESC
            print("⏹️ Proceso cancelado por el usuario")
            return None
        
        if not coinciden:
            # AJUSTE INTERACTIVO POR COLUMNA
            coordenadas_ajustadas, parametros_ajustados = ajustar_coordenadas_por_columna(
                img_pagina, coordenadas_base, numero_pagina, config)
            
            if coordenadas_ajustadas is None:
                print(f"⏹️ Ajuste cancelado para página {numero_pagina}")
                continue
            
            coordenadas_usar = coordenadas_ajustadas
            ajustes_por_pagina[numero_pagina] = {
                "ajuste_aplicado": True,
                "parametros_ajustados": parametros_ajustados
            }
            print(f"✅ Ajuste aplicado a página {numero_pagina}")
        else:
            coordenadas_usar = coordenadas_base
            ajustes_por_pagina[numero_pagina] = {"ajuste_aplicado": False}
            print(f"✅ Usando coordenadas base para página {numero_pagina}")
        
        # DETECCIÓN DE RESPUESTAS
        resultados_pagina, img_resultado = detectar_respuestas_pagina(
            img_pagina, coordenadas_usar, umbral, numero_pagina)
        
        resultados_totales.extend(resultados_pagina)
        
        # Mostrar resultado de la página
        cv2.imshow(f"PAGINA {numero_pagina} - RESULTADOS", img_resultado)
        print(f"✅ Página {numero_pagina} procesada. Presiona cualquier tecla para continuar...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
    
    return resultados_totales, ajustes_por_pagina, total_paginas

def analizar_resultados_completos(resultados):
    """Analizar todos los resultados"""
    if not resultados:
        return {}, {}
    
    # Agrupar por pregunta
    preguntas = {}
    for res in resultados:
        id_preg = res["id"]
        if id_preg not in preguntas:
            preguntas[id_preg] = []
        preguntas[id_preg].append(res)
    
    # Analizar cada pregunta
    respuestas_finales = {}
    estadisticas = {
        "total_preguntas": len(preguntas),
        "validas": 0,
        "multiples": 0,
        "sin_respuesta": 0
    }
    
    for id_preg, opciones in sorted(preguntas.items()):
        opciones_marcadas = [op for op in opciones if op["marcado"]]
        
        if len(opciones_marcadas) == 1:
            respuesta = opciones_marcadas[0]["opcion"]
            estado = "VÁLIDA"
            estadisticas["validas"] += 1
        elif len(opciones_marcadas) > 1:
            respuesta = "/".join([op["opcion"] for op in opciones_marcadas])
            estado = "MÚLTIPLE"
            estadisticas["multiples"] += 1
        else:
            respuesta = "N/A"
            estado = "SIN RESPUESTA"
            estadisticas["sin_respuesta"] += 1
        
        respuestas_finales[id_preg] = {
            "respuesta": respuesta,
            "estado": estado,
            "opciones_marcadas": len(opciones_marcadas),
            "paginas": list(set([op["pagina"] for op in opciones]))
        }
    
    return respuestas_finales, estadisticas

def main():
    """Función principal"""
    RUTA_PDF = r"img\Grupo_A.pdf"
    UMBRAL = 0.40
    
    print("🚀 SISTEMA DE PROCESAMIENTO MULTI-PÁGINA CON AJUSTE POR COLUMNA")
    print("="*70)
    
    try:
        resultados, ajustes, total_paginas = procesar_todas_las_paginas(RUTA_PDF, UMBRAL)
        
        if resultados is None:
            return
        
        respuestas_finales, estadisticas = analizar_resultados_completos(resultados)
        
        # MOSTRAR RESULTADOS
        print("\n" + "="*70)
        print("🎯 RESULTADOS FINALES")
        print("="*70)
        
        print(f"📊 ESTADÍSTICAS:")
        print(f"   • Páginas procesadas: {total_paginas}")
        print(f"   • Preguntas totales: {estadisticas['total_preguntas']}")
        print(f"   • ✅ Válidas: {estadisticas['validas']}")
        print(f"   • ⚠️  Múltiples: {estadisticas['multiples']}")
        print(f"   • ❌ Sin respuesta: {estadisticas['sin_respuesta']}")
        
        print(f"\n🔧 PÁGINAS CON AJUSTE:")
        for pagina, ajuste in ajustes.items():
            if ajuste["ajuste_aplicado"]:
                print(f"   • Página {pagina}: CON ajuste personalizado")
            else:
                print(f"   • Página {pagina}: SIN ajuste (coordenadas base)")
        
        # Guardar resultados
        resultado_completo = {
            "procesamiento": {
                "total_paginas": total_paginas,
                "umbral": UMBRAL,
                "ajustes_por_pagina": ajustes
            },
            "estadisticas": estadisticas,
            "respuestas": respuestas_finales
        }
        
        with open("resultado_final_multipagina.json", "w", encoding='utf-8') as f:
            json.dump(resultado_completo, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Resultados guardados en 'resultado_final_multipagina.json'")
        print("✅ Proceso completado!")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()