from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
from collections import defaultdict

stats_bp = Blueprint('stats', __name__, template_folder='../templates/stats')

# Función auxiliar para obtener datos agregados para un día específico
def get_daily_exercise_summary(user_id, target_date, conn, cur):
    daily_summary = {
        'total_calories': 0.0,
        'total_squats': 0,
        'total_lunges': 0,
        'total_pushups': 0,
        'total_calf_raises': 0,
        'total_plank_duration': 0
    }

    # Helper para obtener sumas de un ejercicio y sus calorías para un día
    def fetch_sums(table_name, count_col, date, user_id):
        cur.execute(f"SELECT COALESCE(SUM({count_col}), 0), COALESCE(SUM(calories_burned), 0.0) FROM {table_name} WHERE user_id = %s AND DATE(timestamp) = %s", (user_id, date))
        return cur.fetchone()

    daily_summary['total_squats'], calories = fetch_sums('squat_entries', 'squats_count', target_date, user_id)
    daily_summary['total_calories'] += float(calories)

    daily_summary['total_lunges'], calories = fetch_sums('lunge_entries', 'lunges_count', target_date, user_id)
    daily_summary['total_calories'] += float(calories)

    daily_summary['total_pushups'], calories = fetch_sums('pushup_entries', 'pushups_count', target_date, user_id)
    daily_summary['total_calories'] += float(calories)

    daily_summary['total_calf_raises'], calories = fetch_sums('calf_raise_entries', 'calf_raises_count', target_date, user_id)
    daily_summary['total_calories'] += float(calories)

    daily_summary['total_plank_duration'], calories = fetch_sums('plank_entries', 'duration_seconds', target_date, user_id)
    daily_summary['total_calories'] += float(calories)

    daily_summary['total_calories'] = round(daily_summary['total_calories'], 2)
    return daily_summary


@stats_bp.route('/')
@login_required
def progress():
    user_id = g.user['id']
    conn = None
    cur = None
    
    # Datos para el resumen semanal/mensual de calorías
    weekly_summary_calories = defaultdict(float)
    monthly_summary_calories = defaultdict(float)
    
    # Datos para totales de por vida (lifetime totals)
    lifetime_totals = {
        'total_calories': 0.0,
        'total_squats': 0,
        'total_lunges': 0,
        'total_pushups': 0,
        'total_calf_raises': 0,
        'total_plank_duration': 0 # en segundos
    }

    # Datos para comparaciones
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    
    # Para la semana anterior, necesitamos un rango. Asumimos semana de Lunes a Domingo.
    # Obtener el lunes de la semana actual
    start_of_this_week = today - timedelta(days=today.weekday())
    # Lunes de la semana anterior
    start_of_last_week = start_of_this_week - timedelta(weeks=1)
    # Domingo de la semana anterior
    end_of_last_week = start_of_last_week + timedelta(days=6)


    daily_stats_today = {}
    daily_stats_yesterday = {}
    last_week_stats = defaultdict(lambda: {'total_calories': 0.0, 'total_squats': 0, 'total_lunges': 0, 'total_pushups': 0, 'total_calf_raises': 0, 'total_plank_duration': 0})
    
    # Datos para gráficos (calorías diarias en un rango, ej. últimos 30 días)
    daily_calories_last_30_days = defaultdict(float)

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # --- Obtener totales de por vida ---
        # Sumar calorías quemadas de todas las entradas
        cur.execute("SELECT COALESCE(SUM(calories_burned), 0.0) FROM squat_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calories'] += float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(calories_burned), 0.0) FROM lunge_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calories'] += float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(calories_burned), 0.0) FROM pushup_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calories'] += float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(calories_burned), 0.0) FROM calf_raise_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calories'] += float(cur.fetchone()[0])
        cur.execute("SELECT COALESCE(SUM(calories_burned), 0.0) FROM plank_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calories'] += float(cur.fetchone()[0])

        lifetime_totals['total_calories'] = round(lifetime_totals['total_calories'], 2)

        # Sumar repeticiones/duraciones de por vida
        cur.execute("SELECT COALESCE(SUM(squats_count), 0) FROM squat_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_squats'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(lunges_count), 0) FROM lunge_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_lunges'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(pushups_count), 0) FROM pushup_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_pushups'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(calf_raises_count), 0) FROM calf_raise_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_calf_raises'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(duration_seconds), 0) FROM plank_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_plank_duration'] = cur.fetchone()[0]

        # --- Obtener calorías quemadas por semana/mes y para gráficos ---
        # Combina todas las entradas de calorías en una sola consulta para agrupar y gráficos
        cur.execute("""
            SELECT timestamp, calories_burned FROM squat_entries WHERE user_id = %s
            UNION ALL
            SELECT timestamp, calories_burned FROM lunge_entries WHERE user_id = %s
            UNION ALL
            SELECT timestamp, calories_burned FROM pushup_entries WHERE user_id = %s
            UNION ALL
            SELECT timestamp, calories_burned FROM calf_raise_entries WHERE user_id = %s
            UNION ALL
            SELECT timestamp, calories_burned FROM plank_entries WHERE user_id = %s
            ORDER BY timestamp;
        """, (user_id, user_id, user_id, user_id, user_id))
        all_calorie_entries = cur.fetchall()

        for timestamp, calories in all_calorie_entries:
            if calories is not None:
                cal_value = float(calories)

                # Resumen semanal
                # Consideramos el inicio de la semana como Lunes
                week_start_date = timestamp - timedelta(days=timestamp.weekday())
                week_key = week_start_date.strftime('%Y-%m-%d')
                weekly_summary_calories[week_key] += cal_value

                # Resumen mensual
                month_key = timestamp.strftime('%Y-%m')
                monthly_summary_calories[month_key] += cal_value
                
                # Datos para gráfico de calorías diarias (últimos 30 días)
                if timestamp.date() >= (today - timedelta(days=29)): # Considerar últimos 30 días
                    daily_calories_last_30_days[timestamp.strftime('%Y-%m-%d')] += cal_value
        
        # Redondear valores de los diccionarios
        weekly_summary_calories = {k: round(v, 2) for k, v in weekly_summary_calories.items()}
        monthly_summary_calories = {k: round(v, 2) for k, v in monthly_summary_calories.items()}
        daily_calories_last_30_days = {k: round(v, 2) for k, v in daily_calories_last_30_days.items()}

        # Ordenar por fecha (descendente)
        weekly_summary_calories = dict(sorted(weekly_summary_calories.items(), reverse=True))
        monthly_summary_calories = dict(sorted(monthly_summary_calories.items(), reverse=True))
        
        # Asegurarse de tener 30 días en el dict, con 0 si no hay datos
        dates_range = [(today - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(29, -1, -1)]
        calories_data_for_chart = [daily_calories_last_30_days.get(d, 0.0) for d in dates_range]
        
        # --- Obtener datos para comparaciones ---
        daily_stats_today = get_daily_exercise_summary(user_id, today, conn, cur)
        daily_stats_yesterday = get_daily_exercise_summary(user_id, yesterday, conn, cur)

        # Sumar estadísticas de la semana anterior (Lunes a Domingo)
        cur.execute("""
            SELECT
                COALESCE(SUM(squats_count), 0), COALESCE(SUM(lunge_entries.lunges_count), 0),
                COALESCE(SUM(pushup_entries.pushups_count), 0), COALESCE(SUM(calf_raise_entries.calf_raises_count), 0),
                COALESCE(SUM(plank_entries.duration_seconds), 0), COALESCE(SUM(all_calories.calories_burned), 0.0)
            FROM
                (
                    SELECT timestamp, squats_count as count_val, calories_burned FROM squat_entries WHERE user_id = %s
                    UNION ALL
                    SELECT timestamp, lunges_count as count_val, calories_burned FROM lunge_entries WHERE user_id = %s
                    UNION ALL
                    SELECT timestamp, pushups_count as count_val, calories_burned FROM pushup_entries WHERE user_id = %s
                    UNION ALL
                    SELECT timestamp, calf_raises_count as count_val, calories_burned FROM calf_raise_entries WHERE user_id = %s
                    UNION ALL
                    SELECT timestamp, duration_seconds as count_val, calories_burned FROM plank_entries WHERE user_id = %s
                ) AS all_exercises
            LEFT JOIN squat_entries ON all_exercises.timestamp = squat_entries.timestamp AND squat_entries.user_id = %s
            LEFT JOIN lunge_entries ON all_exercises.timestamp = lunge_entries.timestamp AND lunge_entries.user_id = %s
            LEFT JOIN pushup_entries ON all_exercises.timestamp = pushup_entries.timestamp AND pushup_entries.user_id = %s
            LEFT JOIN calf_raise_entries ON all_exercises.timestamp = calf_raise_entries.timestamp AND calf_raise_entries.user_id = %s
            LEFT JOIN plank_entries ON all_exercises.timestamp = plank_entries.timestamp AND plank_entries.user_id = %s
            LEFT JOIN (SELECT timestamp, SUM(calories_burned) as calories_burned FROM (
                SELECT timestamp, calories_burned FROM squat_entries WHERE user_id = %s
                UNION ALL SELECT timestamp, calories_burned FROM lunge_entries WHERE user_id = %s
                UNION ALL SELECT timestamp, calories_burned FROM pushup_entries WHERE user_id = %s
                UNION ALL SELECT timestamp, calories_burned FROM calf_raise_entries WHERE user_id = %s
                UNION ALL SELECT timestamp, calories_burned FROM plank_entries WHERE user_id = %s
            ) AS all_cal GROUP BY timestamp) AS all_calories ON all_exercises.timestamp = all_calories.timestamp
            WHERE all_exercises.timestamp::date BETWEEN %s AND %s;
        """, (user_id, user_id, user_id, user_id, user_id, # UNION ALL params
              user_id, user_id, user_id, user_id, user_id, # LEFT JOIN params
              user_id, user_id, user_id, user_id, user_id, # Subquery for all_calories
              start_of_last_week, end_of_last_week))
        last_week_raw = cur.fetchone()
        
        last_week_stats = {
            'total_squats': last_week_raw[0],
            'total_lunges': last_week_raw[1],
            'total_pushups': last_week_raw[2],
            'total_calf_raises': last_week_raw[3],
            'total_plank_duration': last_week_raw[4],
            'total_calories': round(float(last_week_raw[5]), 2)
        }

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar estadísticas: {e}', 'error')
        print(f"Database error in stats: {e}")
        # Asegurarse de que las variables estén inicializadas en caso de error
        daily_stats_today = get_daily_exercise_summary(user_id, today, conn, cur) # Intento de re-obtener si falla globalmente
        daily_stats_yesterday = {}
        last_week_stats = {}
    except Exception as e:
        flash(f'Ocurrió un error al cargar estadísticas: {e}', 'error')
        print(f"Error in stats: {e}")
        daily_stats_today = {}
        daily_stats_yesterday = {}
        last_week_stats = {}
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('progress.html', 
                           lifetime_totals=lifetime_totals,
                           weekly_summary_calories=weekly_summary_calories,
                           monthly_summary_calories=monthly_summary_calories,
                           daily_stats_today=daily_stats_today,
                           daily_stats_yesterday=daily_stats_yesterday,
                           last_week_stats=last_week_stats,
                           chart_labels=dates_range,
                           chart_data=calories_data_for_chart)
