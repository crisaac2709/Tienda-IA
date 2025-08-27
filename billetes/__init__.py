from flask import Blueprint

billetes_bp = Blueprint('billetes', __name__)

from . import routes  # Importa las rutas de billetes
