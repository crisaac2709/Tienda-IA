from flask import Blueprint, session, flash, redirect, url_for, render_template
from datetime import datetime
from auth.models import db, User, Purchase, PurchaseDetail
import pytz
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from flask import send_file
import io

compras_bp = Blueprint('compras', __name__)

# Define la zona horaria de Guayaquil
timezone = pytz.timezone("America/Guayaquil")

# Obtén la fecha y hora actual en la zona horaria de Guayaquil
current_time = datetime.now(timezone)

@compras_bp.route('/save_purchase', methods=['GET'])
def save_purchase():
    user_id = session.get('user_id')
    if not user_id:
        flash("Por favor, inicia sesión para realizar una compra.", "warning")
        return redirect(url_for('auth.login'))

    # Obtener `carrito` de la sesión y verificar si tiene datos
    carrito = session.get('carrito', [])
    if not carrito:
        flash("El carrito está vacío. Agrega productos antes de continuar.", "danger")
        return redirect(url_for('productos.detect_productos'))  # Redirige a la vista del carrito
    
    total_billetes = session.get('total_billetes', 0)

    # Calcula el total de la compra
    total_amount = sum(1 * item['precio'] for item in carrito)

    # Crear la compra
    new_purchase = Purchase(user_id=user_id, date=current_time, total_amount=total_amount)
    db.session.add(new_purchase)
    db.session.commit()

    # Agregar los detalles de la compra
    for item in carrito:
        new_detail = PurchaseDetail(
            purchase_id=new_purchase.id,
            product_name=item['nombre'],
            quantity=1,
            unit_price=item['precio'],
            subtotal=1 * item['precio']
        )
        db.session.add(new_detail)

    db.session.commit()

    # Limpiar el carrito después de guardar la compra
    session['carrito'] = carrito
    session['total_billetes'] = total_billetes
    session.modified = True

    flash("Compra guardada con éxito.", "success")
    return redirect(url_for('pago.pago'))  # Redirige a la página de pago



def generar_pdf_factura(nombre_cliente, carrito, total, pago, vuelto):
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    ancho, alto = A4

    # Logo y encabezado
    c.drawImage("static/images/logo_super.jpg", 40, alto - 80, width=100, height=50)  # Ajusta la ruta del logo
    c.setFont("Helvetica-Bold", 14)
    c.drawString(160, alto - 50, "Tienda Inteligente")
    c.setFont("Helvetica", 10)
    c.drawString(160, alto - 65, "Dirección: 9 de Octubre, Milagro")
    c.drawString(160, alto - 80, f"Fecha: {datetime.now(timezone).strftime('%Y-%m-%d %H:%M:%S')}")

    # Información del cliente
    c.setFont("Helvetica", 12)
    c.drawString(40, alto - 130, f"Nombre del Cliente: {nombre_cliente}")

    # Detalle de compra
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, alto - 160, "Detalle de la Compra")
    c.setFont("Helvetica", 10)
    y = alto - 180

    # Tabla de productos
    c.drawString(40, y, "Producto")
    c.drawString(200, y, "Cantidad")
    c.drawString(300, y, "Precio Unitario")
    c.drawString(420, y, "Subtotal")
    y -= 20
    c.line(40, y, 500, y)

    for producto in carrito:
        y -= 20
        c.drawString(40, y, producto['nombre'])
        c.drawString(200, y, "1")
        c.drawString(300, y, f"${producto['precio']}")
        c.drawString(420, y, f"${producto['precio']}")
    
    y -= 30
    c.drawString(300, y, "Total:")
    c.drawString(420, y, f"${total}")
    y -= 20
    c.drawString(300, y, "Pago con:")
    c.drawString(420, y, f"${pago}")
    y -= 20
    c.drawString(300, y, "Vuelto:")
    c.drawString(420, y, f"${vuelto}")

    # Finalizar y guardar PDF
    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer

@compras_bp.route('/generar_factura')
def generar_factura():
    user_id = session.get('user_id')
    user = User.query.get(user_id)
    nombre_cliente = user.nombre_completo if user else "Cliente Anónimo"

    carrito = session.get('carrito', [])
    total = sum(1 * item['precio'] for item in carrito)
    pago = session.get('total_billetes', 0)
    vuelto = max(0, pago - total)

    pdf_buffer = generar_pdf_factura(nombre_cliente, carrito, total, pago, vuelto)
    return send_file(pdf_buffer, as_attachment=True, download_name="factura.pdf", mimetype="application/pdf")


@compras_bp.route('/purchase_history')
def purchase_history():
    user_id = session.get('user_id')
    if not user_id:
        flash("Por favor, inicia sesión para ver tu historial de compras.", "warning")
        return redirect(url_for('auth.login'))

    # Obtener todas las compras del usuario logueado
    purchases = Purchase.query.filter_by(user_id=user_id).all()
    return render_template('purchase_history.html', purchases=purchases)
