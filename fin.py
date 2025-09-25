import cv2
import json
import numpy as np
from pdf2image import convert_from_path

def cargar_configuracion_completa(archivo_json="configuracion_completa.json"):
    """Cargar toda la configuración"""
    with open(archivo_json, 'r') as f:
        return json.load(f)

def procesar_imagen_exactamente_igual(ruta_pdf, config):
    """Procesar la imagen EXACTAMENTE igual que durante la generación"""
    pages = convert_from_path(ruta_pdf, dpi=100)
    img_pil = pages[0]
    img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    
    recorte = config["config_recorte"]
    img_recortada = img[recorte['y_inicio']:recorte['y_final'], 
                       recorte['x_inicio']:recorte['x_final']]
    
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    img_final = cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))
    
    return img_final

def preprocesar_imagen(img):
    """Preprocesar la imagen para detección"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                   cv2.THRESH_BINARY_INV, 11, 2)
    return thresh

def detectar_respuestas(imagen, coordenadas, umbral=0.25):
    """Detectar respuestas y mostrar resultados DETALLADOS"""
    img_procesada = preprocesar_imagen(imagen)
    img_viz = imagen.copy()
    resultados = []
    
    # Contadores para estadísticas
    total_opciones = len(coordenadas)
    opciones_marcadas = 0
    
    print("\n" + "="*80)
    print("🔍 DETECTANDO RESPUESTAS...")
    print("="*80)
    
    for i, coord in enumerate(coordenadas):
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        
        if (x < 0 or y < 0 or x+w > imagen.shape[1] or y+h > imagen.shape[0]):
            continue
            
        roi = img_procesada[y:y+h, x:x+w]
        if roi.size == 0:
            continue
            
        pixeles_oscuros = np.sum(roi == 255)
        porcentaje = pixeles_oscuros / (w * h)
        marcado = porcentaje > umbral
        
        if marcado:
            opciones_marcadas += 1
            color = (0, 255, 0)  # Verde
            texto = f"{coord['id']}{coord['opcion']} ✓"
            estado = "MARCADO"
        else:
            color = (0, 0, 255)  # Rojo
            texto = f"{coord['id']}{coord['opcion']}"
            estado = "NO MARCADO"
        
        # Dibujar en imagen
        cv2.rectangle(img_viz, (x, y), (x+w, y+h), color, 2)
        cv2.putText(img_viz, texto, (x, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
        
        # Mostrar en consola (solo algunas para no saturar)
        if i % 20 == 0 or marcado:  # Cada 20 opciones o si está marcado
            print(f"Pregunta {coord['id']}{coord['opcion']}: {estado} ({porcentaje:.1%})")
        
        resultados.append({
            "id": coord["id"], 
            "opcion": coord["opcion"], 
            "marcado": marcado, 
            "porcentaje": round(porcentaje, 3)
        })
    
    return resultados, img_viz, opciones_marcadas, total_opciones

def analizar_por_pregunta(resultados):
    """Agrupar resultados por pregunta y determinar respuestas"""
    print("\n" + "="*80)
    print("📊 ANALIZANDO POR PREGUNTA...")
    print("="*80)
    
    # Agrupar por pregunta
    preguntas = {}
    for res in resultados:
        id_preg = res["id"]
        if id_preg not in preguntas:
            preguntas[id_preg] = []
        preguntas[id_preg].append(res)
    
    # Analizar cada pregunta
    respuestas_finales = {}
    preguntas_validas = 0
    preguntas_multiples = 0
    preguntas_sin_respuesta = 0
    
    for id_preg, opciones in sorted(preguntas.items()):
        marcadas = [op for op in opciones if op["marcado"]]
        
        if len(marcadas) == 1:
            respuesta = marcadas[0]["opcion"]
            estado = "✅ VÁLIDA"
            preguntas_validas += 1
        elif len(marcadas) > 1:
            respuesta = "/".join([op["opcion"] for op in marcadas])
            estado = "⚠️  MÚLTIPLE"
            preguntas_multiples += 1
        else:
            respuesta = "N/A"
            estado = "❌ SIN RESPUESTA"
            preguntas_sin_respuesta += 1
        
        respuestas_finales[id_preg] = {
            "respuesta": respuesta,
            "estado": estado,
            "opciones_marcadas": len(marcadas)
        }
        
        # Mostrar resultado de la pregunta
        opciones_detalle = " | ".join([f"{op['opcion']}({op['porcentaje']:.0%})" for op in opciones])
        print(f"Pregunta {id_preg:2d}: {respuesta:3s} {estado} - [{opciones_detalle}]")
    
    return respuestas_finales, preguntas_validas, preguntas_multiples, preguntas_sin_respuesta

def mostrar_resultados_graficos(imagen, respuestas_finales, stats):
    """Mostrar resultados en una imagen con panel informativo"""
    img_con_info = imagen.copy()
    altura, ancho = img_con_info.shape[:2]
    
    # Crear panel lateral para información
    panel_ancho = 400
    img_con_panel = np.ones((altura, ancho + panel_ancho, 3), dtype=np.uint8) * 255
    
    # Copiar imagen original
    img_con_panel[0:altura, 0:ancho] = img_con_info
    
    # Agregar información al panel
    y_pos = 30
    linea_altura = 25
    
    def agregar_texto(texto, color=(0, 0, 0), tamaño=0.6, grosor=1):
        nonlocal y_pos
        cv2.putText(img_con_panel, texto, (ancho + 10, y_pos), 
                   cv2.FONT_HERSHEY_SIMPLEX, tamaño, color, grosor)
        y_pos += linea_altura
    
    # Título
    agregar_texto("📊 RESULTADOS DEL EXAMEN", (0, 0, 255), 0.8, 2)
    y_pos += 10
    
    # Estadísticas
    agregar_texto("ESTADÍSTICAS:", (0, 0, 0), 0.7, 2)
    agregar_texto(f"Total preguntas: {stats['total_preguntas']}", (0, 100, 0))
    agregar_texto(f"✅ Válidas: {stats['validas']}", (0, 200, 0))
    agregar_texto(f"⚠️  Múltiples: {stats['multiples']}", (0, 100, 100))
    agregar_texto(f"❌ Sin respuesta: {stats['sin_respuesta']}", (0, 0, 200))
    agregar_texto(f"📈 Porcentaje respondido: {stats['porcentaje']:.1%}", (0, 0, 255))
    y_pos += 10
    
    # Leyenda
    agregar_texto("LEYENDA:", (0, 0, 0), 0.7, 2)
    agregar_texto("🟢 VERDE: Opción marcada", (0, 200, 0))
    agregar_texto("🔴 ROJO: Opción no marcada", (0, 0, 200))
    agregar_texto("✓: Detección confirmada", (100, 100, 0))
    y_pos += 10
    
    # Primeras respuestas (mostrar algunas)
    agregar_texto("RESPUESTAS (primeras 20):", (0, 0, 0), 0.7, 2)
    preguntas_mostradas = 0
    for id_preg in sorted(respuestas_finales.keys()):
        if preguntas_mostradas >= 20:
            break
        resp = respuestas_finales[id_preg]
        color = (0, 200, 0) if resp["estado"] == "✅ VÁLIDA" else (0, 100, 100) if "MÚLTIPLE" in resp["estado"] else (0, 0, 200)
        agregar_texto(f"Preg {id_preg:2d}: {resp['respuesta']} {resp['estado']}", color)
        preguntas_mostradas += 1
    
    if len(respuestas_finales) > 20:
        agregar_texto(f"... y {len(respuestas_finales) - 20} más", (100, 100, 100))
    
    # Instrucciones
    y_pos = altura - 100
    agregar_texto("INSTRUCCIONES:", (0, 0, 0), 0.7, 2)
    agregar_texto("• Presiona 's' para guardar imagen", (0, 0, 255))
    agregar_texto("• Presiona 'q' o ESC para salir", (0, 0, 255))
    
    return img_con_panel

# =============================
# PROGRAMA PRINCIPAL MEJORADO
# =============================
if __name__ == "__main__":
    RUTA_EXAMEN = r"img\doco.pdf"  # Cambia por tu examen marcado
    ARCHIVO_CONFIG = "configuracion_completa.json"
    UMBRAL = 0.20
    
    try:
        print("🚀 INICIANDO PROCESAMIENTO DE EXAMEN...")
        print("="*80)
        
        # 1. Cargar configuración
        print("📖 Cargando configuración...")
        config = cargar_configuracion_completa(ARCHIVO_CONFIG)
        
        # 2. Procesar imagen
        print("🖼️ Procesando imagen del examen...")
        img_procesada = procesar_imagen_exactamente_igual(RUTA_EXAMEN, config)
        coordenadas = config["coordenadas"]
        
        # 3. Detectar respuestas
        resultados, img_deteccion, opciones_marcadas, total_opciones = detectar_respuestas(
            img_procesada, coordenadas, UMBRAL)
        
        # 4. Analizar por pregunta
        respuestas_finales, validas, multiples, sin_respuesta = analizar_por_pregunta(resultados)
        
        # 5. Calcular estadísticas
        total_preguntas = len(respuestas_finales)
        porcentaje_respondido = validas / total_preguntas if total_preguntas > 0 else 0
        
        stats = {
            'total_preguntas': total_preguntas,
            'validas': validas,
            'multiples': multiples,
            'sin_respuesta': sin_respuesta,
            'porcentaje': porcentaje_respondido,
            'opciones_marcadas': opciones_marcadas,
            'total_opciones': total_opciones
        }
        
        # 6. Mostrar resumen final
        print("\n" + "="*80)
        print("🎯 RESULTADO FINAL")
        print("="*80)
        print(f"📊 ESTADÍSTICAS GENERALES:")
        print(f"   • Preguntas totales: {total_preguntas}")
        print(f"   • Preguntas válidas: {validas} ({porcentaje_respondido:.1%})")
        print(f"   • Preguntas con múltiples respuestas: {multiples}")
        print(f"   • Preguntas sin respuesta: {sin_respuesta}")
        print(f"   • Opciones marcadas detectadas: {opciones_marcadas}/{total_opciones}")
        
        # 7. Mostrar imagen con resultados
        img_final = mostrar_resultados_graficos(img_deteccion, respuestas_finales, stats)
        
        # Ajustar tamaño de ventana
        cv2.namedWindow("RESULTADOS EXAMEN - Presiona 's' para guardar, 'q' para salir", cv2.WINDOW_NORMAL)
        cv2.resizeWindow("RESULTADOS EXAMEN - Presiona 's' para guardar, 'q' para salir", 1200, 800)
        
        while True:
            cv2.imshow("RESULTADOS EXAMEN - Presiona 's' para guardar, 'q' para salir", img_final)
            key = cv2.waitKey(0) & 0xFF
            
            if key == ord('s') or key == ord('S'):
                # Guardar imagen
                cv2.imwrite("resultado_examen.jpg", img_final)
                print("💾 Imagen guardada como 'resultado_examen.jpg'")
            elif key == ord('q') or key == 27:  # q o ESC
                break
        
        cv2.destroyAllWindows()
        
        # 8. Guardar resultados en JSON
        resultado_completo = {
            "estadisticas": stats,
            "respuestas_por_pregunta": respuestas_finales,
            "detalles_por_opcion": resultados,
            "configuracion": {
                "umbral_utilizado": UMBRAL,
                "archivo_examen": RUTA_EXAMEN
            }
        }
        
        with open("resultado_detallado.json", "w", encoding='utf-8') as f:
            json.dump(resultado_completo, f, indent=2, ensure_ascii=False)
        
        print("💾 Resultados detallados guardados en 'resultado_detallado.json'")
        print("✅ Proceso completado exitosamente!")
        
    except FileNotFoundError:
        print("❌ Error: No se encontró configuracion_completa.json")
        print("💡 Ejecuta primero el código de generación de coordenadas")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")