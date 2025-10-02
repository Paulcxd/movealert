import os
from flask import Flask, render_template, redirect, url_for, flash, session, g
from config import Config, get_db_connection
import psycopg2 # Importar psycopg2 para manejar excepciones específicas
from datetime import datetime, timezone

# Importar Blueprints
from blueprints.auth import auth_bp
from blueprints.dashboard import dashboard_bp
from blueprints.exercises import exercises_bp
from blueprints.stats import stats_bp
from blueprints.profile import profile_bp
from blueprints.nutrition import nutrition_bp

app = Flask(__name__)
app.config.from_object(Config)

# Registrar Blueprints
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
app.register_blueprint(exercises_bp, url_prefix='/exercises')
app.register_blueprint(stats_bp, url_prefix='/stats')
app.register_blueprint(profile_bp, url_prefix='/profile')
app.register_blueprint(nutrition_bp, url_prefix='/nutrition')

# Context processor para hacer que el usuario actual esté disponible en todas las plantillas
@app.before_request
def load_logged_in_user():
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        conn = None
        cur = None
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT id, username, gender, birth_date, height_cm, weight_kg FROM user_profiles WHERE id = %s", (user_id,))
            user_data = cur.fetchone()
            if user_data:
                g.user = {
                    'id': user_data[0],
                    'username': user_data[1],
                    'gender': user_data[2],
                    'birth_date': user_data[3],
                    'height_cm': user_data[4],
                    'weight_kg': user_data[5]
                }
            else:
                g.user = None
                session.clear() # Limpiar sesión si el usuario no existe
        except psycopg2.Error as e:
            print(f"Database error loading user: {e}")
            g.user = None
            session.clear()
        except Exception as e:
            print(f"Error loading user: {e}")
            g.user = None
            session.clear()
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

# Redireccionar la ruta raíz al dashboard si hay un usuario logeado, de lo contrario al login
@app.route('/')
def index():
    if g.user:
        return redirect(url_for('dashboard.index'))
    return redirect(url_for('auth.login'))

@app.context_processor
def inject_global_data():
    return dict(current_year=datetime.now().year, datetime=datetime)

# Agregar este filtro personalizado a Jinja2
@app.template_filter('to_date')
def to_date_filter(date_string):
    """Convierte un string a objeto date"""
    try:
        if isinstance(date_string, str):
            # Asumiendo formato YYYY-MM-DD
            return datetime.strptime(date_string, '%Y-%m-%d').date()
        return date_string
    except (ValueError, TypeError):
        return None

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
