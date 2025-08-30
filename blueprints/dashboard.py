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
        'calories_burned_today': 0.0
    }
    
    # Metas por defecto (si no se encuentran en la DB)
    DEFAULT_DASHBOARD_GOALS = {
        'goal_calories_burned': 300,
        'goal_total_squats': 50,
        'goal_total_lunges': 40,
        'goal_total_pushups': 30,
        'goal_total_calf_raises': 60,
        'goal_total_plank_duration': 120
    }
    daily_goals = DEFAULT_DASHBOARD_GOALS.copy() # Inicializar con valores por defecto

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # --- Obtener los últimos ejercicios registrados ---
        cur.execute("""
            (SELECT 'Sentadillas' as type, squats_count as count_or_duration, timestamp FROM squat_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Zancadas' as type, lunges_count as count_or_duration, timestamp FROM lunge_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Flexiones' as type, pushups_count as count_or_duration, timestamp FROM pushup_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Elevación de Talones' as type, calf_raises_count as count_or_duration, timestamp FROM calf_raise_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Plancha' as type, duration_seconds as count_or_duration, timestamp FROM plank_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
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

        # --- Cargar metas diarias del usuario ---
        cur.execute(
            "SELECT goal_calories_burned, goal_total_squats, goal_total_lunges, goal_total_pushups, goal_total_calf_raises, goal_total_plank_duration FROM user_goals WHERE user_id = %s",
            (user_id,)
        )
        user_goals_data = cur.fetchone()

        if user_goals_data:
            # Si el usuario tiene metas, usarlas con las claves correctas
            daily_goals = {
                'goal_calories_burned': user_goals_data[0],
                'goal_total_squats': user_goals_data[1],
                'goal_total_lunges': user_goals_data[2],
                'goal_total_pushups': user_goals_data[3],
                'goal_total_calf_raises': user_goals_data[4],
                'goal_total_plank_duration': user_goals_data[5]
            }
        # Si no hay user_goals_data, se usará el daily_goals inicializado con DEFAULT_DASHBOARD_GOALS.

        # --- Calcular estadísticas del día ---
        # Definir la zona horaria de Ecuador (UTC-5)
        ecuador_tz = timezone(timedelta(hours=-5))

        # Obtener la fecha y hora de inicio de hoy en la zona horaria de Ecuador
        today_local = datetime.now(ecuador_tz).date()
        start_of_day_utc = datetime.combine(today_local, datetime.min.time(), tzinfo=ecuador_tz).astimezone(timezone.utc)
        end_of_day_utc = datetime.combine(today_local, datetime.max.time(), tzinfo=ecuador_tz).astimezone(timezone.utc)
        
        # Sentadillas
        cur.execute("SELECT COALESCE(SUM(squats_count), 0), COALESCE(SUM(calories_burned), 0.0) FROM squat_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s", (user_id, start_of_day_utc, end_of_day_utc))
        squats_data = cur.fetchone()
        daily_stats['total_squats'] = squats_data[0]
        daily_stats['calories_burned_today'] += float(squats_data[1])

        # Zancadas
        cur.execute("SELECT COALESCE(SUM(lunges_count), 0), COALESCE(SUM(calories_burned), 0.0) FROM lunge_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s", (user_id, start_of_day_utc, end_of_day_utc))
        lunges_data = cur.fetchone()
        daily_stats['total_lunges'] = lunges_data[0]
        daily_stats['calories_burned_today'] += float(lunges_data[1])

        # Flexiones
        cur.execute("SELECT COALESCE(SUM(pushups_count), 0), COALESCE(SUM(calories_burned), 0.0) FROM pushup_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s", (user_id, start_of_day_utc, end_of_day_utc))
        pushups_data = cur.fetchone()
        daily_stats['total_pushups'] = pushups_data[0]
        daily_stats['calories_burned_today'] += float(pushups_data[1])

        # Elevación de Talones
        cur.execute("SELECT COALESCE(SUM(calf_raises_count), 0), COALESCE(SUM(calories_burned), 0.0) FROM calf_raise_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s", (user_id, start_of_day_utc, end_of_day_utc))
        calf_raises_data = cur.fetchone()
        daily_stats['total_calf_raises'] = calf_raises_data[0]
        daily_stats['calories_burned_today'] += float(calf_raises_data[1])

        # Plancha
        cur.execute("SELECT COALESCE(SUM(duration_seconds), 0), COALESCE(SUM(calories_burned), 0.0) FROM plank_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s", (user_id, start_of_day_utc, end_of_day_utc))
        plank_data = cur.fetchone()
        daily_stats['total_plank_duration'] = plank_data[0] # En segundos
        daily_stats['calories_burned_today'] += float(plank_data[1])
        
        # Redondear el total final de calorías
        daily_stats['calories_burned_today'] = round(daily_stats['calories_burned_today'], 2)

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar el dashboard: {e}', 'error')
        print(f"Database error in dashboard: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar el dashboard: {e}', 'error')
        print(f"Error in dashboard: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('index.html', latest_exercises=latest_exercises, daily_stats=daily_stats, daily_goals=daily_goals)
