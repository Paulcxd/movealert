from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone

dashboard_bp = Blueprint('dashboard', __name__, template_folder='../templates/dashboard')

@dashboard_bp.route('/')
@login_required
def index():
    user_id = g.user['id']
    conn = None
    cur = None
    latest_exercises = []
    daily_stats = {
        'total_squats': 0, 'total_lunges': 0, 'total_pushups': 0,
        'total_calf_raises': 0, 'total_plank_duration': 0,
        'calories_burned_today': 0
    }

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Obtener los últimos ejercicios registrados (ejemplo: las últimas 10 entradas combinadas)
        cur.execute("""
            (SELECT 'Sentadillas' as type, squats_count as count_or_duration, timestamp FROM squat_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 2)
            UNION ALL
            (SELECT 'Zancadas' as type, lunges_count as count_or_duration, timestamp FROM lunge_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 2)
            UNION ALL
            (SELECT 'Flexiones' as type, pushups_count as count_or_duration, timestamp FROM pushup_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 2)
            UNION ALL
            (SELECT 'Elevación de Talones' as type, calf_raises_count as count_or_duration, timestamp FROM calf_raise_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 2)
            UNION ALL
            (SELECT 'Plancha' as type, duration_seconds as count_or_duration, timestamp FROM plank_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 2)
            ORDER BY timestamp DESC
            LIMIT 10;
        """, (user_id, user_id, user_id, user_id, user_id))
        latest_exercises_raw = cur.fetchall()

        for exercise in latest_exercises_raw:
            local_time = exercise[2].astimezone(timezone.utc).astimezone(None)
            latest_exercises.append({
                'type': exercise[0],
                'value': exercise[1],
                'timestamp': local_time.strftime('%Y-%m-%d %H:%M')
            })

        # --- Calcular estadísticas del día ---
        today = datetime.now(timezone.utc).date()
        
        # Sentadillas
        cur.execute("SELECT COALESCE(SUM(squats_count), 0) FROM squat_entries WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, today))
        daily_stats['total_squats'] = cur.fetchone()[0]

        # Zancadas
        cur.execute("SELECT COALESCE(SUM(lunges_count), 0) FROM lunge_entries WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, today))
        daily_stats['total_lunges'] = cur.fetchone()[0]

        # Flexiones
        cur.execute("SELECT COALESCE(SUM(pushups_count), 0) FROM pushup_entries WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, today))
        daily_stats['total_pushups'] = cur.fetchone()[0]

        # Elevación de Talones
        cur.execute("SELECT COALESCE(SUM(calf_raises_count), 0) FROM calf_raise_entries WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, today))
        daily_stats['total_calf_raises'] = cur.fetchone()[0]

        # Plancha
        cur.execute("SELECT COALESCE(SUM(duration_seconds), 0) FROM plank_entries WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, today))
        daily_stats['total_plank_duration'] = cur.fetchone()[0] # En segundos

        # Calcular calorías quemadas hoy
        # Esta es una simplificación; en realidad, el cálculo de calorías por ejercicio se haría
        # al registrar cada uno. Aquí sumamos un estimado.
        # Asumimos que la función de cálculo de calorías está en exercises.py o utils.py
        # Para el dashboard, podemos sumar las calorías que ya fueron calculadas y guardadas
        # o hacer una estimación rápida. Por simplicidad, aquí haremos una suma hipotética
        # de calorías. Un sistema real calcularía esto por cada entrada y lo almacenaría.

        # Fetch MET values for calculation
        cur.execute("SELECT exercise_name, met_value FROM exercise_met_values;")
        met_values_raw = cur.fetchall()
        met_values = {name: value for name, value in met_values_raw}

        # Calculate calories for today's exercises
        calories_today = 0
        weight_kg = g.user.get('weight_kg', 70) # Usar peso del usuario, default 70kg si no definido

        # Sumar calorías quemadas para cada ejercicio hoy
        # Sentadillas
        calories_today += (met_values.get('Sentadillas', 0) * weight_kg * (daily_stats['total_squats'] / 100)) # Ajuste por repetición/tiempo
        # Zancadas
        calories_today += (met_values.get('Zancadas', 0) * weight_kg * (daily_stats['total_lunges'] / 100))
        # Flexiones
        calories_today += (met_values.get('Flexiones de brazos', 0) * weight_kg * (daily_stats['total_pushups'] / 100))
        # Elevación de Talones
        calories_today += (met_values.get('Elevación de talones', 0) * weight_kg * (daily_stats['total_calf_raises'] / 100))
        # Plancha (duración en segundos, convertir a horas)
        calories_today += (met_values.get('Plancha', 0) * weight_kg * (daily_stats['total_plank_duration'] / 3600))

        daily_stats['calories_burned_today'] = round(calories_today, 2)


    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar el dashboard: {e}', 'error')
        print(f"Database error in dashboard: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar el dashboard: {e}', 'error')
        print(f"Error in dashboard: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('index.html', latest_exercises=latest_exercises, daily_stats=daily_stats)
