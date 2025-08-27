from flask import Blueprint

pago_bp = Blueprint('pago', __name__)

from . import routes  # Importa las rutas después de definir el blueprint
