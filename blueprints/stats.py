from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
from collections import defaultdict # Para agrupar datos fácilmente

stats_bp = Blueprint('stats', __name__, template_folder='../templates/stats')

@stats_bp.route('/')
@login_required
def progress():
    user_id = g.user['id']
    conn = None
    cur = None
    
    # Datos para el resumen semanal/mensual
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

        # --- Obtener calorías quemadas por semana/mes ---
        # Combina todas las entradas de calorías en una sola consulta para agrupar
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
                # Resumen semanal
                week_start = timestamp - timedelta(days=timestamp.weekday()) # Lunes como inicio de semana
                week_key = week_start.strftime('%Y-%m-%d')
                weekly_summary_calories[week_key] += float(calories)

                # Resumen mensual
                month_key = timestamp.strftime('%Y-%m')
                monthly_summary_calories[month_key] += float(calories)
        
        # Redondear valores de los diccionarios
        weekly_summary_calories = {k: round(v, 2) for k, v in weekly_summary_calories.items()}
        monthly_summary_calories = {k: round(v, 2) for k, v in monthly_summary_calories.items()}

        # Ordenar por fecha (descendente)
        weekly_summary_calories = dict(sorted(weekly_summary_calories.items(), reverse=True))
        monthly_summary_calories = dict(sorted(monthly_summary_calories.items(), reverse=True))


    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar estadísticas: {e}', 'error')
        print(f"Database error in stats: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar estadísticas: {e}', 'error')
        print(f"Error in stats: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('progress.html', 
                           lifetime_totals=lifetime_totals,
                           weekly_summary_calories=weekly_summary_calories,
                           monthly_summary_calories=monthly_summary_calories)
