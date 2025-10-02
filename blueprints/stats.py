from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone

dashboard_bp = Blueprint('dashboard', __name__, template_folder='../templates/dashboard')

# Agregar filtro personalizado para clamp
@dashboard_bp.app_template_filter('clamp')
def clamp_filter(value, min_val=0, max_val=100):
    """Limita un valor entre un mínimo y máximo"""
    try:
        value = float(value)
        return max(float(min_val), min(value, float(max_val)))
    except (ValueError, TypeError):
        return min_val

@dashboard_bp.route('/')
@login_required
def index():
    user_id = g.user['id']
    conn = None
    cur = None
    latest_exercises = []
    latest_meals = []
    daily_stats = {
        'total_squats': 0, 'total_lunges': 0, 'total_pushups': 0,
        'total_calf_raises': 0, 'total_plank_duration': 0,
        'total_bicep_curls': 0, 'total_bent_over_rows': 0, 'total_military_press': 0,
        'total_tricep_extensions': 0, 'total_sit_ups': 0, 'total_reverse_crunches': 0,
        'total_dumbbell_deadlifts': 0, 'total_walking_calories': 0.0, 'total_cycling_calories': 0.0,
        'calories_burned_today': 0.0, 'calories_consumed_today': 0,
        'bmr_today': 0.0, 'total_calories_out': 0.0, 'net_calories': 0.0
    }
    
    # Metas por defecto (si no se encuentran en la DB)
    DEFAULT_DASHBOARD_GOALS = {
        'goal_calories_burned': 300,
        'goal_total_squats': 50,
        'goal_total_lunges': 40,
        'goal_total_pushups': 30,
        'goal_total_calf_raises': 60,
        'goal_total_plank_duration': 120,
        'goal_total_bicep_curls': 40,
        'goal_total_bent_over_rows': 35,
        'goal_total_military_press': 30,
        'goal_total_tricep_extensions': 40,
        'goal_total_sit_ups': 50,
        'goal_total_reverse_crunches': 45,
        'goal_total_dumbbell_deadlifts': 40,
        'goal_walking_calories': 100,
        'goal_cycling_calories': 150,        
        'goal_calories_consumed': 2000
    }
    daily_goals = DEFAULT_DASHBOARD_GOALS.copy()

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # --- Obtener BMR del usuario ---
        cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
        bmr_result = cur.fetchone()
        user_bmr = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0
        
        # Calcular BMR proporcional para hoy (dividir entre 24 para calorías por hora)
        bmr_today = round(user_bmr / 24, 2) if user_bmr > 0 else 0.0
        daily_stats['bmr_today'] = bmr_today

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
            UNION ALL
            (SELECT 'Curl de Bíceps' as type, repetitions as count_or_duration, timestamp FROM bicep_curl_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Remo Inclinado' as type, repetitions as count_or_duration, timestamp FROM bent_over_row_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Press Militar' as type, repetitions as count_or_duration, timestamp FROM military_press_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Extensión de Codo' as type, repetitions as count_or_duration, timestamp FROM tricep_extension_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Elevación de Tronco' as type, repetitions as count_or_duration, timestamp FROM sit_up_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Crunch Invertido' as type, repetitions as count_or_duration, timestamp FROM reverse_crunch_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Peso Muerto Mancuernas' as type, dumbbell_deadlifts_count as count_or_duration, timestamp FROM dumbbell_deadlift_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Caminata' as type, calories_burned as count_or_duration, timestamp FROM walking_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            UNION ALL
            (SELECT 'Bicicleta' as type, calories_burned as count_or_duration, timestamp FROM cycling_entries WHERE user_id = %s ORDER BY timestamp DESC LIMIT 3)
            ORDER BY timestamp DESC
            LIMIT 15;
        """, (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id))
        latest_exercises_raw = cur.fetchall()

        for exercise in latest_exercises_raw:
            local_time = exercise[2].astimezone(timezone.utc).astimezone(None)
            latest_exercises.append({
                'type': exercise[0],
                'value': exercise[1],
                'timestamp': local_time.strftime('%Y-%m-%d %H:%M')
            })

        # --- Obtener las últimas comidas registradas ---
        cur.execute("""
            SELECT food_name, calories, start_eating, end_eating, created_at 
            FROM calorie_entries 
            WHERE user_id = %s 
            ORDER BY created_at DESC 
            LIMIT 5
        """, (user_id,))
        latest_meals_raw = cur.fetchall()

        for meal in latest_meals_raw:
            local_time = meal[4].astimezone(timezone.utc).astimezone(None) if meal[4].tzinfo else meal[4]
            latest_meals.append({
                'food_name': meal[0] or 'Comida',
                'calories': meal[1],
                'start_eating': meal[2].strftime('%H:%M') if meal[2] else '--:--',
                'end_eating': meal[3].strftime('%H:%M') if meal[3] else '--:--',
                'timestamp': local_time.strftime('%Y-%m-%d %H:%M')
            })

        # --- Cargar metas diarias del usuario ---
        # Verificar qué columnas existen
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='user_goals' AND table_schema='public'
            ORDER BY column_name
        """)
        existing_columns = [row[0] for row in cur.fetchall()]
        
        # Construir la consulta dinámicamente con todas las columnas que necesitamos
        select_columns = []
        expected_columns = [
            'goal_calories_burned', 'goal_total_squats', 'goal_total_lunges', 
            'goal_total_pushups', 'goal_total_calf_raises', 'goal_total_plank_duration',
            'goal_total_bicep_curls', 'goal_total_bent_over_rows', 'goal_total_military_press',
            'goal_total_tricep_extensions', 'goal_total_sit_ups', 'goal_total_reverse_crunches',
            'goal_total_dumbbell_deadlifts', 'goal_calories_consumed',
            'goal_walking_calories', 'goal_cycling_calories'
        ]
        
        for col in expected_columns:
            if col in existing_columns:
                select_columns.append(col)

        if select_columns:
            query = f"SELECT {', '.join(select_columns)} FROM user_goals WHERE user_id = %s"
            cur.execute(query, (user_id,))
            user_goals_data = cur.fetchone()
            
            if user_goals_data:
                # Mapear los datos a las claves correspondientes
                for i, col in enumerate(select_columns):
                    daily_goals[col] = user_goals_data[i]

        # --- Calcular estadísticas del día ---
        ecuador_tz = timezone(timedelta(hours=-5))
        today_local = datetime.now(ecuador_tz).date()
        start_of_day_utc = datetime.combine(today_local, datetime.min.time(), tzinfo=ecuador_tz).astimezone(timezone.utc)
        end_of_day_utc = datetime.combine(today_local, datetime.max.time(), tzinfo=ecuador_tz).astimezone(timezone.utc)
        
        # Función auxiliar para consultar estadísticas
        def get_daily_stats(table_name, count_column, stats_key):
            cur.execute(f"""
                SELECT COALESCE(SUM({count_column}), 0), COALESCE(SUM(calories_burned), 0.0) 
                FROM {table_name} 
                WHERE user_id = %s AND timestamp BETWEEN %s AND %s
            """, (user_id, start_of_day_utc, end_of_day_utc))
            data = cur.fetchone()
            daily_stats[stats_key] = data[0]
            # Redondear cada suma individualmente
            daily_stats['calories_burned_today'] += round(float(data[1]), 1)

        # Ejercicios con repeticiones
        get_daily_stats('squat_entries', 'squats_count', 'total_squats')
        get_daily_stats('lunge_entries', 'lunges_count', 'total_lunges')
        get_daily_stats('pushup_entries', 'pushups_count', 'total_pushups')
        get_daily_stats('calf_raise_entries', 'calf_raises_count', 'total_calf_raises')
        get_daily_stats('plank_entries', 'duration_seconds', 'total_plank_duration')
        get_daily_stats('bicep_curl_entries', 'repetitions', 'total_bicep_curls')
        get_daily_stats('bent_over_row_entries', 'repetitions', 'total_bent_over_rows')
        get_daily_stats('military_press_entries', 'repetitions', 'total_military_press')
        get_daily_stats('tricep_extension_entries', 'repetitions', 'total_tricep_extensions')
        get_daily_stats('sit_up_entries', 'repetitions', 'total_sit_ups')
        get_daily_stats('reverse_crunch_entries', 'repetitions', 'total_reverse_crunches')
        get_daily_stats('dumbbell_deadlift_entries', 'dumbbell_deadlifts_count', 'total_dumbbell_deadlifts')
        
        # Ejercicios de cardio (solo calorías)
        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0) 
            FROM walking_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, start_of_day_utc, end_of_day_utc))
        walking_data = cur.fetchone()
        daily_stats['total_walking_calories'] = round(float(walking_data[0]), 1)
        daily_stats['calories_burned_today'] += round(float(walking_data[0]), 1)

        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0) 
            FROM cycling_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, start_of_day_utc, end_of_day_utc))
        cycling_data = cur.fetchone()
        daily_stats['total_cycling_calories'] = round(float(cycling_data[0]), 1)
        daily_stats['calories_burned_today'] += round(float(cycling_data[0]), 1)
        
        # Calorías consumidas hoy
        cur.execute("""
            SELECT COALESCE(SUM(calories), 0) 
            FROM calorie_entries 
            WHERE user_id = %s AND DATE(created_at) = %s
        """, (user_id, today_local))
        calories_data = cur.fetchone()
        daily_stats['calories_consumed_today'] = calories_data[0]
        
        # --- Calcular totales finales ---
        # Total calorías quemadas (ejercicio + BMR)
        daily_stats['total_calories_out'] = round(daily_stats['calories_burned_today'] + bmr_today, 1)
        
        # Balance neto (consumidas - quemadas - BMR)
        daily_stats['net_calories'] = round(daily_stats['calories_consumed_today'] - daily_stats['total_calories_out'], 1)

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar el dashboard: {e}', 'error')
        print(f"Database error in dashboard: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar el dashboard: {e}', 'error')
        print(f"Error in dashboard: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('index.html', 
                         latest_exercises=latest_exercises, 
                         latest_meals=latest_meals,
                         daily_stats=daily_stats, 
                         daily_goals=daily_goals)