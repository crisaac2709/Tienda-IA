from flask import Blueprint, render_template, session, flash, redirect, url_for
import qrcode
import json


pago_bp = Blueprint('pago', __name__)

def generate_payment_qr(monto, productos, comercio_id):
    payment_info = {
        "monto": monto,
        "productos": productos,
        "comercio_id": comercio_id,
        "id_transaccion": "TXN123456"  # Ejemplo de ID de transacción
    }
    payment_info_json = json.dumps(payment_info)
    qr = qrcode.make(payment_info_json)
    qr_path = "static/images/payment_qr.png"
    qr.save(qr_path)
    return qr_path

@pago_bp.route('/pago')
def pago():
    # Obtener `carrito` de la sesión y verificar si tiene datos
    carrito = session.get('carrito', [])
    total_billetes = session.get('total_billetes', 0)

    # Imprimir el carrito para depuración
    print("Carrito en la página de pago:", carrito)

    # Calcula el subtotal de los productos en el carrito
    subtotal_productos = sum(item['precio'] for item in carrito)
    qr_image_path = generate_payment_qr(subtotal_productos, carrito, "ID_COMERCIO_001")
    
    # Calcula el saldo restante o sobrante
    saldo = round(total_billetes - subtotal_productos, 2)

    # Envía los datos al template de pago
    return render_template('pago.html', carrito=carrito, subtotal_productos=subtotal_productos,
                           monto_total_billetes=total_billetes, saldo=saldo, qr_image_path=qr_image_path)
