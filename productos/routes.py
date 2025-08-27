from flask import Blueprint, render_template, Response, request, jsonify, session
import cv2
from ultralytics import YOLO
from datetime import datetime

# Inicializar el modelo de detección de productos
modelo_productos = YOLO('productos.pt')

# Diccionario de productos con nombre y precio
clases = {
    0: {'nombre': 'aceite', 'precio': 5.5},
    1: {'nombre': 'cocoa', 'precio': 2.0},
    2: {'nombre': 'azucar', 'precio': 3.5},
    3: {'nombre': 'sal', 'precio': 1.0},
    4: {'nombre': 'leche', 'precio': 2.5},
    5: {'nombre': 'leche_toni', 'precio': 2.5},
    6: {'nombre': 'yogurt', 'precio': 1.8},
    7: {'nombre': 'atun', 'precio': 4.3},
    8: {'nombre': 'detergente', 'precio': 3.5},
    9: {'nombre': 'jabon', 'precio': 1.2}
}

# Configuración de Flask Blueprint
productos_bp = Blueprint("productos", __name__, template_folder="templates")

# Variable global para almacenar el último producto detectado
ultimo_producto_detectado = None

# URL de la cámara o video
url = 'https://192.168.100.8:8080/video'

# Función para inicializar el carrito en la sesión si no existe
def inicializar_carrito():
    if 'carrito' not in session:
        session['carrito'] = []

# Genera los frames de video con la detección de productos
def generar_frames_productos():
    global ultimo_producto_detectado
    captura = cv2.VideoCapture(0)

    try:
        while True:
            ret, frame = captura.read()
            if not ret:
                print("No se puede recibir el frame (final de transmisión o error)")
                break

            resultados = modelo_productos.predict(source=frame, imgsz=640, conf=0.30)
            frame_annotated = resultados[0].plot() if len(resultados) > 0 else frame

            if len(resultados[0].boxes) > 0:
                result = resultados[0].boxes[0]
                clase_id = int(result.cls)
                ultimo_producto_detectado = clases.get(clase_id, {'nombre': 'Desconocido', 'precio': 0})
            else:
                ultimo_producto_detectado = None

            _, buffer = cv2.imencode('.jpg', frame_annotated)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

    except GeneratorExit:
        print("Conexión cerrada, liberando cámara.")
    finally:
        captura.release()
        print("Cámara liberada para la vista de productos")

# Ruta principal para la detección de productos
@productos_bp.route("/detect_productos")
def detect_productos():
    inicializar_carrito()  # Asegura que el carrito esté inicializado
    return render_template("detect_productos.html", carrito=session['carrito'])

# Ruta para la transmisión de video con detección de productos
@productos_bp.route("/video_feed_productos")
def video_feed_productos():
    return Response(generar_frames_productos(),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

# Ruta para obtener el último producto detectado
@productos_bp.route("/get_last_product")
def get_last_product():
    global ultimo_producto_detectado
    return jsonify(producto=ultimo_producto_detectado)

# Ruta para agregar un producto al carrito
@productos_bp.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    inicializar_carrito()  # Asegura que el carrito esté inicializado
    producto = request.json.get("producto")
    if producto:
        # Añadir el producto al carrito incluyendo el ID generado en el frontend
        session['carrito'].append(producto)
        session.modified = True  # Notifica a Flask que la sesión ha cambiado
    print("Producto añadido al carrito:", session['carrito'])  # Depuración
    return jsonify(carrito=session['carrito'])

# Ruta para eliminar un producto del carrito
@productos_bp.route("/remove_from_cart", methods=["POST"])
def remove_from_cart():
    inicializar_carrito()  # Asegura que el carrito esté inicializado
    producto_id = request.json.get("producto_id")  # Obtener el ID del producto a eliminar

    # Imprimir carrito antes de la eliminación para depuración
    print("Estado inicial del carrito:", session['carrito'])
    print("Intentando eliminar el producto con ID:", producto_id)

    # Eliminar el producto que coincida con el ID
    session['carrito'] = [p for p in session['carrito'] if p.get('id') != producto_id]
    session.modified = True  # Notifica a Flask que la sesión ha cambiado

    # Imprimir carrito después de la eliminación para depuración
    print("Estado del carrito después de intentar eliminar:", session['carrito'])
    
    # Verificar si el producto fue eliminado
    if any(p.get('id') == producto_id for p in session['carrito']):
        return jsonify(success=False, error="Producto no encontrado o no se pudo eliminar.")
    else:
        return jsonify(success=True, carrito=session['carrito'])
