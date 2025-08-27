from flask import Flask, render_template, session, redirect, url_for
from productos.routes import productos_bp  # Blueprint de productos
from billetes.routes import billetes_bp  # Blueprint de billetes
from compras.routes import compras_bp  # Importa el blueprint de compras
from pago.routes import pago_bp  # Blueprint de pago
from auth.models import db, bcrypt
from auth.routes import auth

app = Flask(__name__)
app.secret_key = 'super_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'


# Inicializar extensiones
db.init_app(app)
bcrypt.init_app(app)

# Registro de blueprints
app.register_blueprint(productos_bp, url_prefix='/productos')
app.register_blueprint(billetes_bp, url_prefix='/billetes')
app.register_blueprint(pago_bp)  
app.register_blueprint(auth, url_prefix='/auth')
app.register_blueprint(compras_bp, url_prefix='/compras')


# Ruta de inicio
@app.route('/')
def welcome():
    # Verificar si el usuario ha iniciado sesión
    if 'user_id' not in session:
        # Redirigir al login si no hay sesión activa
        return redirect(url_for('auth.login'))
    
    # Limpiar las variables del carrito y total de billetes
    session['carrito'] = []
    session['total_billetes'] = 0
    return render_template('index.html')

@app.route('/contacto')
def contacto():
    return render_template('contacto.html')

@app.route('/about')
def about():
    return render_template('about.html')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
