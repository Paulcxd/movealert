from flask import Blueprint, render_template, redirect, url_for, request, flash, session, g
from config import get_db_connection, hash_password, verify_password #hashing !!!!
import psycopg2
from datetime import datetime
import functools
from .calorie_calculations import calculate_bmr, calculate_age

auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash('Debes iniciar sesión para acceder a esta página.', 'error')
            return redirect(url_for('auth.login'))
        return view(**kwargs)
    return wrapped_view

@auth_bp.route('/register', methods=('GET', 'POST'))
def register():
    if g.user:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        gender = request.form['gender']
        birth_date_str = request.form['birth_date']
        height_cm_str = request.form['height_cm']
        weight_kg_str = request.form['weight_kg']

        error = None
        conn = None
        cur = None

        if not username:
            error = 'El nombre de usuario es requerido.'
        elif not password:
            error = 'La contraseña es requerida.'

        if error is None:
            try:
                conn = get_db_connection()
                cur = conn.cursor()

                birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date() if birth_date_str else None
                height_cm = int(height_cm_str) if height_cm_str else None
                weight_kg = float(weight_kg_str) if weight_kg_str else None
                
                # CALCULAR BMR SI TENEMOS TODOS LOS DATOS NECESARIOS
                bmr = None
                if all([weight_kg, height_cm, birth_date, gender]):
                    age = calculate_age(birth_date)
                    bmr = calculate_bmr(weight_kg, height_cm, age, gender)

                hashed_pwd = hash_password(password)
                cur.execute(
                    "INSERT INTO user_profiles (username, password_hash, gender, birth_date, height_cm, weight_kg, bmr) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (username, hashed_pwd, gender, birth_date, height_cm, weight_kg, bmr)
                )
                conn.commit()
                flash('¡Registro exitoso! Por favor inicia sesión.', 'success')
                return redirect(url_for('auth.login'))
            except psycopg2.IntegrityError:
                error = f"El usuario '{username}' ya está registrado."
            except ValueError:
                error = "Algunos datos numéricos o de fecha son inválidos."
            except Exception as e:
                error = f"Error al registrar usuario: {e}"
        
        flash(error, 'error')

    return render_template('register.html')

@auth_bp.route('/login', methods=('GET', 'POST'))
def login():
    if g.user:
        return redirect(url_for('dashboard.index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        error = None
        conn = None
        cur = None

        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT id, username, password_hash FROM user_profiles WHERE username = %s", (username,))
            user_data = cur.fetchone()

            if user_data is None:
                error = 'Nombre de usuario incorrecto.'
            elif not verify_password(user_data[2], password): # user_data[2] es password_hash
                error = 'Contraseña incorrecta.'

            if error is None:
                session.clear()
                session['user_id'] = user_data[0]
                flash('¡Has iniciado sesión con éxito!', 'success')
                return redirect(url_for('dashboard.index'))

        except Exception as e:
            error = f"Error al iniciar sesión: {e}"

        if error:
            flash(error, 'error')

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Has cerrado sesión.', 'success')
    return redirect(url_for('auth.login'))
