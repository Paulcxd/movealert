from flask import Blueprint, render_template, redirect, url_for, request, flash, g
from blueprints.auth import login_required
from config import get_db_connection, hash_password
import psycopg2
from datetime import datetime

profile_bp = Blueprint('profile', __name__, template_folder='../templates/profile')

@profile_bp.route('/settings', methods=('GET', 'POST'))
@login_required
def settings():
    user_id = g.user['id']
    conn = None
    cur = None
    
    if request.method == 'POST':
        username = request.form['username']
        gender = request.form['gender']
        birth_date_str = request.form['birth_date']
        height_cm_str = request.form['height_cm']
        weight_kg_str = request.form['weight_kg']
        new_password = request.form.get('new_password') # Campo opcional

        error = None
        
        if not username:
            error = 'El nombre de usuario es requerido.'

        if error is None:
            try:
                conn = get_db_connection()
                cur = conn.cursor()

                # Convertir datos numéricos y de fecha
                birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date() if birth_date_str else None
                height_cm = int(height_cm_str) if height_cm_str else None
                weight_kg = float(weight_kg_str) if weight_kg_str else None

                update_query = """
                    UPDATE user_profiles
                    SET username = %s, gender = %s, birth_date = %s, height_cm = %s, weight_kg = %s
                """
                params = [username, gender, birth_date, height_cm, weight_kg]

                if new_password:
                    hashed_pwd = hash_password(new_password)
                    update_query += ", password_hash = %s"
                    params.append(hashed_pwd)

                update_query += " WHERE id = %s"
                params.append(user_id)

                cur.execute(update_query, tuple(params))
                conn.commit()
                flash('Perfil actualizado con éxito.', 'success')
                # Recargar el usuario en g.user si se ha cambiado el username u otros datos críticos
                # Esto se manejará en el @app.before_request del app.py
                return redirect(url_for('profile.settings'))

            except psycopg2.IntegrityError:
                error = f"El usuario '{username}' ya está registrado con otro perfil."
            except ValueError:
                error = "Algunos datos numéricos o de fecha son inválidos."
            except Exception as e:
                error = f"Error al actualizar el perfil: {e}"
        
        if error:
            flash(error, 'error')

    # Para GET request, los datos del usuario ya están en g.user
    return render_template('settings.html')
