import cv2
import json
import numpy as np
from pdf2image import convert_from_path

def detectar_con_umbral_ajustado():
    print("🎯 DETECTANDO CON UMBRAL AJUSTADO...")
    
    # 1. Cargar configuración
    with open("configuracion_completa.json", 'r') as f:
        config = json.load(f)
    
    # 2. Procesar imagen
    pages = convert_from_path(r"img\doco.pdf", dpi=100)
    img_pil = pages[0]
    img_original = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
    
    recorte = config["config_recorte"]
    img_recortada = img_original[recorte['y_inicio']:recorte['y_final'], 
                               recorte['x_inicio']:recorte['x_final']]
    
    escala = config["escala"]
    alto, ancho = img_recortada.shape[:2]
    nuevo_ancho = int(ancho * escala)
    nuevo_alto = int(alto * escala)
    img_final = cv2.resize(img_recortada, (nuevo_ancho, nuevo_alto))
    
    # 3. MEJOR preprocesamiento para reducir ruido
    def preprocesar_mejor(img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Aplicar filtro bilateral para reducir ruido pero mantener bordes
        filtered = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Threshold adaptativo más estricto
        thresh = cv2.adaptiveThreshold(filtered, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                      cv2.THRESH_BINARY_INV, 15, 5)
        
        # Operación morfológica para eliminar ruido pequeño
        kernel = np.ones((2,2), np.uint8)
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
        
        return thresh
    
    img_procesada = preprocesar_mejor(img_final)
    
    # 4. DETECCIÓN CON UMBRAL MÁS ALTO Y VERIFICACIÓN
    coordenadas = config["coordenadas"]
    img_resultado = img_final.copy()
    
    # Probar diferentes umbrales
    UMBRALES = [0.30, 0.35, 0.40, 0.45, 0.50]
    
    for umbral in UMBRALES:
        print(f"\n🔍 Probando umbral: {umbral}")
        
        resultados = []
        detecciones_por_pregunta = {}
        
        for coord in coordenadas:
            x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
            
            if (x < 0 or y < 0 or x+w > img_final.shape[1] or y+h > img_final.shape[0]):
                continue
                
            roi = img_procesada[y:y+h, x:x+w]
            if roi.size == 0:
                continue
                
            pixeles_oscuros = np.sum(roi == 255)
            porcentaje = pixeles_oscuros / (w * h)
            marcado = porcentaje > umbral
            
            # Contar por pregunta
            id_pregunta = coord["id"]
            if id_pregunta not in detecciones_por_pregunta:
                detecciones_por_pregunta[id_pregunta] = []
            
            detecciones_por_pregunta[id_pregunta].append(marcado)
            
            resultados.append({
                "id": coord["id"], "opcion": coord["opcion"], 
                "marcado": marcado, "porcentaje": round(porcentaje, 3)
            })
        
        # Analizar resultados
        preguntas_validas = 0
        preguntas_multiples = 0
        preguntas_sin_respuesta = 0
        
        for id_preg, marcas in detecciones_por_pregunta.items():
            marcadas = sum(marcas)
            
            if marcadas == 1:
                preguntas_validas += 1
            elif marcadas > 1:
                preguntas_multiples += 1
            else:
                preguntas_sin_respuesta += 1
        
        print(f"   ✅ Válidas: {preguntas_validas}")
        print(f"   ⚠️  Múltiples: {preguntas_multiples}")
        print(f"   ❌ Sin respuesta: {preguntas_sin_respuesta}")
        
        # Si encontramos un umbral bueno, usarlo
        if preguntas_multiples < 50:  # Si hay menos de 50 preguntas con múltiples
            print(f"🎯 UMBRAL SELECCIONADO: {umbral}")
            UMBRAL_FINAL = umbral
            break
    else:
        UMBRAL_FINAL = 0.40  # Valor por defecto
        print(f"🎯 USANDO UMBRAL POR DEFECTO: {UMBRAL_FINAL}")
    
    # 5. DETECCIÓN FINAL con el mejor umbral
    print(f"\n🎯 DETECCIÓN FINAL CON UMBRAL {UMBRAL_FINAL}")
    
    resultados_finales = []
    detecciones_por_pregunta = {}
    
    for coord in coordenadas:
        x, y, w, h = coord["x"], coord["y"], coord["w"], coord["h"]
        
        if (x < 0 or y < 0 or x+w > img_final.shape[1] or y+h > img_final.shape[0]):
            continue
            
        roi = img_procesada[y:y+h, x:x+w]
        if roi.size == 0:
            continue
            
        pixeles_oscuros = np.sum(roi == 255)
        porcentaje = pixeles_oscuros / (w * h)
        marcado = porcentaje > UMBRAL_FINAL
        
        # Dibujar en imagen
        color = (0, 255, 0) if marcado else (0, 0, 255)
        cv2.rectangle(img_resultado, (x, y), (x+w, y+h), color, 2)
        
        if marcado:
            cv2.putText(img_resultado, f"{coord['id']}{coord['opcion']} ✓", 
                       (x, y-5), cv2.FONT_HERSHEY_SIMPLEX, 0.3, color, 1)
        
        resultados_finales.append({
            "id": coord["id"], "opcion": coord["opcion"], 
            "marcado": marcado, "porcentaje": round(porcentaje, 3)
        })
        
        # Agrupar por pregunta
        id_pregunta = coord["id"]
        if id_pregunta not in detecciones_por_pregunta:
            detecciones_por_pregunta[id_pregunta] = []
        detecciones_por_pregunta[id_pregunta].append((coord["opcion"], marcado, porcentaje))
    
    # 6. ANALIZAR RESULTADOS POR PREGUNTA
    print("\n" + "="*80)
    print("📊 RESULTADOS POR PREGUNTA")
    print("="*80)
    
    respuestas_finales = {}
    preguntas_validas = 0
    preguntas_multiples = 0
    preguntas_sin_respuesta = 0
    
    for id_preg in sorted(detecciones_por_pregunta.keys()):
        opciones = detecciones_por_pregunta[id_preg]
        opciones_marcadas = [op for op in opciones if op[1]]  # Filtrar marcadas
        
        if len(opciones_marcadas) == 1:
            respuesta = opciones_marcadas[0][0]
            estado = "✅ VÁLIDA"
            preguntas_validas += 1
        elif len(opciones_marcadas) > 1:
            # Mostrar porcentajes para debug
            respuesta = "/".join([op[0] for op in opciones_marcadas])
            estado = "⚠️  MÚLTIPLE"
            preguntas_multiples += 1
            
            # Debug: mostrar por qué se detectaron múltiples
            print(f"Pregunta {id_preg}: MÚLTIPLES - ", end="")
            for opcion, marcado, porcentaje in opciones:
                simbolo = "✓" if marcado else "✗"
                print(f"{opcion}({porcentaje:.1%}){simbolo} ", end="")
            print()
        else:
            respuesta = "N/A"
            estado = "❌ SIN RESPUESTA"
            preguntas_sin_respuesta += 1
        
        respuestas_finales[id_preg] = {
            "respuesta": respuesta,
            "estado": estado,
            "opciones_marcadas": len(opciones_marcadas)
        }
        
        # Mostrar solo preguntas con problemas o algunas ejemplos
        if estado != "✅ VÁLIDA" or id_preg <= 5:
            print(f"Pregunta {id_preg:2d}: {respuesta} - {estado}")
    
    # 7. ESTADÍSTICAS FINALES
    print("\n" + "="*80)
    print("🎯 ESTADÍSTICAS FINALES")
    print("="*80)
    print(f"Umbral utilizado: {UMBRAL_FINAL}")
    print(f"Total preguntas: {len(respuestas_finales)}")
    print(f"✅ Preguntas válidas: {preguntas_validas}")
    print(f"⚠️  Preguntas con múltiples respuestas: {preguntas_multiples}")
    print(f"❌ Preguntas sin respuesta: {preguntas_sin_respuesta}")
    
    if preguntas_multiples > 0:
        print(f"\n🔧 RECOMENDACIÓN:")
        print(f"   Si hay muchas múltiples, prueba aumentar el umbral a {UMBRAL_FINAL + 0.05}")
    
    # 8. MOSTRAR IMAGEN
    cv2.imshow(f"RESULTADO - Umbral: {UMBRAL_FINAL} - VERDE: marcado", img_resultado)
    print(f"\n👀 Verifica la imagen:")
    print(f"   - Los óvalos REALMENTE marcados deben estar en VERDE")
    print(f"   - Los no marcados en ROJO")
    print(f"   - Presiona cualquier tecla para continuar...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    # 9. GUARDAR RESULTADOS
    resultado_completo = {
        "umbral_utilizado": UMBRAL_FINAL,
        "estadisticas": {
            "total_preguntas": len(respuestas_finales),
            "validas": preguntas_validas,
            "multiples": preguntas_multiples,
            "sin_respuesta": preguntas_sin_respuesta
        },
        "respuestas": respuestas_finales
    }
    
    with open("resultado_ajustado.json", "w") as f:
        json.dump(resultado_completo, f, indent=2)
    
    print("💾 Resultados guardados en 'resultado_ajustado.json'")
    
    return resultado_completo

# Ejecutar
resultado = detectar_con_umbral_ajustado()