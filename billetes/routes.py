from flask import render_template, jsonify, Response, session, flash
from . import billetes_bp
import cv2
from ultralytics import YOLO
import time

# Configuración del modelo y clases de billetes
modelo_billetes = YOLO('billetes_best.pt')
clases_billetes = {
    0: {'denominacion': 'billete_5', 'valor': 5},
    1: {'denominacion': 'billete_10', 'valor': 10},
    2: {'denominacion': 'billete_20', 'valor': 20}
}


# Variables globales
ultimo_tiempo_deteccion = {0: 0, 1: 0, 2: 0}
inicio_deteccion = {0: None, 1: None, 2: None}
intervalo_deteccion = 12
tiempo_espera = 7
total_billetes = 0  # Variable global para acumular billetes detectados


url = 'https://192.168.100.8:8080/video'

def inicializar_total_billetes():
    global total_billetes
    total_billetes = 0  # Reinicia el total al inicio de la detección

def generar_frames_billetes():
    global total_billetes
    #captura = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # Cambia a CAP_DSHOW para evitar MSMF en Windows
    captura = cv2.VideoCapture(0)

    try:
        while True:
            ret, frame = captura.read()
            if not ret:
                print("No se puede recibir el frame (final de transmisión o error)")
                break

            resultados = modelo_billetes.predict(source=frame, imgsz=640, conf=0.50)
            frame_annotated = resultados[0].plot() if len(resultados) > 0 else frame

            for result in resultados[0].boxes:
                clase_id = int(result.cls)
                valor_billete = clases_billetes.get(clase_id, {'valor': 0})['valor']
                
                tiempo_actual = time.time()
                
                # Comprobar si es la primera detección estable
                if inicio_deteccion[clase_id] is None:
                    inicio_deteccion[clase_id] = tiempo_actual
                
                # Comprobar si la detección es continua y ha pasado el tiempo de espera
                if tiempo_actual - inicio_deteccion[clase_id] >= tiempo_espera:
                    # Verificar si ha pasado el intervalo desde la última detección acumulada
                    if tiempo_actual - ultimo_tiempo_deteccion[clase_id] >= intervalo_deteccion:
                        ultimo_tiempo_deteccion[clase_id] = tiempo_actual
                        total_billetes += valor_billete  # Actualiza la variable global
                        print(f"Billete detectado: {clases_billetes[clase_id]['denominacion']} - Valor: ${valor_billete}")
                        print(f"Total acumulado de billetes (global): ${total_billetes}")
                    
                    inicio_deteccion[clase_id] = None

            # Codificar el frame para transmisión
            _, buffer = cv2.imencode('.jpg', frame_annotated)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

    except GeneratorExit:
        # Este bloque se ejecuta cuando el cliente cierra la conexión.
        print("Conexión cerrada, liberando cámara.")
    finally:
        captura.release()
        print("Cámara liberada para la vista de biletes")

@billetes_bp.route('/detect_billetes')
def detect_billetes():
    inicializar_total_billetes()  # Reinicia el total al iniciar la detección
    return render_template('detect_billetes.html')

@billetes_bp.route('/get_total_billetes')
def get_total_billetes():
    # Sincroniza `total_billetes` global con `session` para que esté disponible en todas las rutas
    session['total_billetes'] = total_billetes
    session.modified = True
    return jsonify(total_billetes=session['total_billetes'])

@billetes_bp.route('/video_feed_billetes')
def video_feed_billetes():
    return Response(generar_frames_billetes(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')
