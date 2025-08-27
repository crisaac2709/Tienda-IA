from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from .models import db, User, bcrypt

auth = Blueprint('auth', __name__)

from sqlalchemy.exc import IntegrityError

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nombre_completo = request.form['nombre_completo']
        email = request.form['email']
        password = request.form['password']
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        
        # Verificar si el nombre completo o el email ya existen
        existing_user = User.query.filter(
            (User.nombre_completo == nombre_completo) | (User.email == email)
        ).first()
        
        if existing_user:
            flash("El nombre completo o el correo electrónico ya están registrados. Intenta con otros.", "error")
            return redirect(url_for('auth.register'))
        
        # Si no existe, procede con el registro
        new_user = User(nombre_completo=nombre_completo, email=email, password=hashed_password)
        db.session.add(new_user)
        
        try:
            db.session.commit()
            flash("Registro exitoso. Por favor, inicia sesión.", "success")
            return redirect(url_for('auth.login'))
        except IntegrityError:
            db.session.rollback()
            flash("Error en el registro. Inténtalo de nuevo.", "error")
            return redirect(url_for('auth.register'))
    
    return render_template('registro.html')


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['nombre_completo'] = user.nombre_completo
            flash("Login successful!", "success")
            return redirect(url_for('welcome'))
        else:
            flash("Login failed. Check your credentials.", "danger")
    
    return render_template('login.html')

@auth.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('nombre_completo', None)
    flash("You have been logged out.", "info")
    return redirect(url_for('auth.login'))
