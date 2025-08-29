from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone

stats_bp = Blueprint('stats', __name__, template_folder='../templates/stats')

@stats_bp.route('/')
@login_required
def progress():
    user_id = g.user['id']
    conn = None
    cur = None
    weekly_summary = {}
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Ejemplo: Sumar sentadillas por semana (muy simplificado)
        # Necesitarías una lógica más compleja para promedios, comparaciones, etc.
        # Esto es solo un ejemplo de cómo podrías empezar a obtener datos.
        cur.execute("""
            SELECT
                EXTRACT(WEEK FROM timestamp) as week_num,
                EXTRACT(YEAR FROM timestamp) as year_num,
                SUM(squats_count) as total_squats
            FROM squat_entries
            WHERE user_id = %s
            GROUP BY year_num, week_num
            ORDER BY year_num DESC, week_num DESC
            LIMIT 5;
        """, (user_id,))
        weekly_squats_data = cur.fetchall()

        for row in weekly_squats_data:
            week_key = f"Semana {int(row[0])}, {int(row[1])}"
            weekly_summary[week_key] = {'squats': row[2]}

        # También podrías obtener datos de calorías quemadas totales, etc.
        # (Esto requerirá más consultas y una lógica más avanzada)

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar estadísticas: {e}', 'error')
        print(f"Database error in stats: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar estadísticas: {e}', 'error')
        print(f"Error in stats: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('progress.html', weekly_summary=weekly_summary)