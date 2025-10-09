from flask import Blueprint, render_template, g, flash, request, jsonify
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
from collections import defaultdict
from blueprints.calorie_calculations import (
    get_quito_time, get_date_range_utc, empty_stats,
    update_missing_balances, get_daily_balance_history, 
    get_calories_summary_from_balances, get_daily_exercise_summary,
    update_today_balance
)

stats_bp = Blueprint('stats', __name__, template_folder='../templates/stats')

def get_weekly_stats(user_id, inicio_semana_utc, fin_semana_utc):
    """Obtiene estadísticas semanales para un rango UTC específico"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        cur.execute("""
            SELECT 
                COALESCE(SUM(calories_burned), 0) as total_calories,
                COALESCE(SUM(squats_count), 0) as total_squats,
                COALESCE(SUM(lunges_count), 0) as total_lunges,
                COALESCE(SUM(pushups_count), 0) as total_pushups,
                COALESCE(SUM(calf_raises_count), 0) as total_calf_raises,
                COALESCE(SUM(plank_duration), 0) as total_plank_duration,
                COALESCE(SUM(bicep_curls), 0) as total_bicep_curls,
                COALESCE(SUM(bent_over_rows), 0) as total_bent_over_rows,
                COALESCE(SUM(military_press), 0) as total_military_press,
                COALESCE(SUM(tricep_extensions), 0) as total_tricep_extensions,
                COALESCE(SUM(sit_ups), 0) as total_sit_ups,
                COALESCE(SUM(reverse_crunches), 0) as total_reverse_crunches
            FROM (
                SELECT calories_burned, squats_count, 0 as lunges_count, 0 as pushups_count, 
                       0 as calf_raises_count, 0 as plank_duration, 0 as bicep_curls,
                       0 as bent_over_rows, 0 as military_press, 0 as tricep_extensions,
                       0 as sit_ups, 0 as reverse_crunches
                FROM squat_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, lunges_count, 0, 0, 0, 0, 0, 0, 0, 0, 0
                FROM lunge_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, pushups_count, 0, 0, 0, 0, 0, 0, 0, 0
                FROM pushup_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, calf_raises_count, 0, 0, 0, 0, 0, 0, 0
                FROM calf_raise_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, duration_seconds, 0, 0, 0, 0, 0, 0
                FROM plank_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, repetitions, 0, 0, 0, 0, 0
                FROM bicep_curl_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, repetitions, 0, 0, 0, 0
                FROM bent_over_row_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, repetitions, 0, 0, 0
                FROM military_press_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, repetitions, 0, 0
                FROM tricep_extension_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, 0, repetitions, 0
                FROM sit_up_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, repetitions
                FROM reverse_crunch_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                FROM dumbbell_deadlift_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                FROM walking_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
                UNION ALL
                SELECT calories_burned, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
                FROM cycling_entries WHERE user_id = %s AND timestamp BETWEEN %s AND %s
            ) as combined
        """, (user_id, inicio_semana_utc, fin_semana_utc) * 14)
        
        result = cur.fetchone()
        return {
            'total_calories': float(result[0]) if result[0] else 0,
            'total_squats': result[1] or 0,
            'total_lunges': result[2] or 0,
            'total_pushups': result[3] or 0,
            'total_calf_raises': result[4] or 0,
            'total_plank_duration': result[5] or 0,
            'total_bicep_curls': result[6] or 0,
            'total_bent_over_rows': result[7] or 0,
            'total_military_press': result[8] or 0,
            'total_tricep_extensions': result[9] or 0,
            'total_sit_ups': result[10] or 0,
            'total_reverse_crunches': result[11] or 0
        }
        
    except Exception as e:
        print(f"Error getting weekly stats: {e}")
        return empty_stats()
    finally:
        if conn:
            conn.close()

def get_calorie_balance_by_period(user_id, period_type, limit=10, page=1):
    """Obtiene el balance calórico por día, semana o mes con paginación"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        offset = (page - 1) * limit
        
        if period_type == 'day':
            # Contar total
            cur.execute("""
                SELECT COUNT(*) FROM daily_calorie_balance 
                WHERE user_id = %s
            """, (user_id,))
            total_count = cur.fetchone()[0]
            
            # Obtener datos paginados
            cur.execute("""
                SELECT date, calories_consumed, calories_exercise, bmr_daily, 
                       total_calories_out, net_calories
                FROM daily_calorie_balance 
                WHERE user_id = %s 
                ORDER BY date DESC 
                LIMIT %s OFFSET %s
            """, (user_id, limit, offset))
            
        elif period_type == 'week':
            # Contar semanas
            cur.execute("""
                SELECT COUNT(DISTINCT DATE_TRUNC('week', date)) 
                FROM daily_calorie_balance 
                WHERE user_id = %s
            """, (user_id,))
            total_count = cur.fetchone()[0]
            
            # Obtener datos semanales paginados
            cur.execute("""
                SELECT 
                    DATE_TRUNC('week', date) as week_start,
                    SUM(calories_consumed) as calories_consumed,
                    SUM(calories_exercise) as calories_exercise,
                    AVG(bmr_daily) as bmr_daily,
                    SUM(total_calories_out) as total_calories_out,
                    SUM(net_calories) as net_calories
                FROM daily_calorie_balance 
                WHERE user_id = %s 
                GROUP BY week_start
                ORDER BY week_start DESC 
                LIMIT %s OFFSET %s
            """, (user_id, limit, offset))
            
        elif period_type == 'month':
            # Contar meses
            cur.execute("""
                SELECT COUNT(DISTINCT DATE_TRUNC('month', date)) 
                FROM daily_calorie_balance 
                WHERE user_id = %s
            """, (user_id,))
            total_count = cur.fetchone()[0]
            
            # Obtener datos mensuales paginados
            cur.execute("""
                SELECT 
                    DATE_TRUNC('month', date) as month_start,
                    SUM(calories_consumed) as calories_consumed,
                    SUM(calories_exercise) as calories_exercise,
                    AVG(bmr_daily) as bmr_daily,
                    SUM(total_calories_out) as total_calories_out,
                    SUM(net_calories) as net_calories
                FROM daily_calorie_balance 
                WHERE user_id = %s 
                GROUP BY month_start
                ORDER BY month_start DESC 
                LIMIT %s OFFSET %s
            """, (user_id, limit, offset))
        
        results = cur.fetchall()
        balance_data = []
        
        for row in results:
            if period_type == 'day':
                balance_data.append({
                    'period': row[0].strftime('%d/%m/%Y'),
                    'calories_consumed': row[1],
                    'calories_exercise': float(row[2]) if row[2] else 0,
                    'bmr_daily': float(row[3]) if row[3] else 0,
                    'total_calories_out': float(row[4]) if row[4] else 0,
                    'net_calories': float(row[5]) if row[5] else 0
                })
            elif period_type == 'week':
                week_start = row[0]
                week_end = week_start + timedelta(days=6)
                balance_data.append({
                    'period': f"{week_start.strftime('%d/%m')} - {week_end.strftime('%d/%m/%Y')}",
                    'calories_consumed': row[1],
                    'calories_exercise': float(row[2]) if row[2] else 0,
                    'bmr_daily': float(row[3]) if row[3] else 0,
                    'total_calories_out': float(row[4]) if row[4] else 0,
                    'net_calories': float(row[5]) if row[5] else 0
                })
            else:  # month
                month_start = row[0]
                balance_data.append({
                    'period': month_start.strftime('%B %Y').title(),
                    'calories_consumed': row[1],
                    'calories_exercise': float(row[2]) if row[2] else 0,
                    'bmr_daily': float(row[3]) if row[3] else 0,
                    'total_calories_out': float(row[4]) if row[4] else 0,
                    'net_calories': float(row[5]) if row[5] else 0
                })
        
        return {
            'data': balance_data,
            'total_pages': (total_count + limit - 1) // limit,
            'current_page': page,
            'total_count': total_count
        }
        
    except Exception as e:
        print(f"Error getting calorie balance by period: {e}")
        return {'data': [], 'total_pages': 0, 'current_page': 1, 'total_count': 0}
    finally:
        if conn:
            conn.close()

def get_calorie_change_between_dates(user_id, start_date, end_date):
    """Calcula el cambio de calorías entre dos fechas y lo convierte a kg de grasa"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        cur.execute("""
            SELECT 
                SUM(net_calories) as total_net_calories
            FROM daily_calorie_balance 
            WHERE user_id = %s AND date BETWEEN %s AND %s
        """, (user_id, start_date, end_date))
        
        result = cur.fetchone()
        total_net_calories = float(result[0]) if result[0] else 0
        
        # Convertir a kg de grasa (7700 calorías = 1 kg de grasa)
        kg_fat = total_net_calories / 7700
        
        return {
            'total_net_calories': total_net_calories,
            'kg_fat': kg_fat,
            'start_date': start_date.strftime('%d/%m/%Y'),
            'end_date': end_date.strftime('%d/%m/%Y')
        }
        
    except Exception as e:
        print(f"Error calculating calorie change: {e}")
        return {'total_net_calories': 0, 'kg_fat': 0, 'start_date': '', 'end_date': ''}
    finally:
        if conn:
            conn.close()

@stats_bp.route('/api/balance/<period_type>')
@login_required
def api_balance_period(period_type):
    """API para obtener datos de balance por período"""
    user_id = g.user['id']
    page = request.args.get('page', 1, type=int)
    
    if period_type not in ['day', 'week', 'month']:
        return jsonify({'error': 'Tipo de período no válido'}), 400
    
    balance_data = get_calorie_balance_by_period(user_id, period_type, limit=10, page=page)
    return jsonify(balance_data)

@stats_bp.route('/api/weight-change')
@login_required
def api_weight_change():
    """API para calcular cambio de peso entre fechas"""
    user_id = g.user['id']
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Formato de fecha inválido'}), 400
    
    result = get_calorie_change_between_dates(user_id, start_date, end_date)
    return jsonify(result)

@stats_bp.route('/')
@login_required
def progress():
    user_id = g.user['id']
    conn = None
    cur = None
    
    ahora_quito = get_quito_time()
    hoy_quito = ahora_quito.date()
    ayer_quito = hoy_quito - timedelta(days=1)
    
    hoy_inicio_utc, hoy_fin_utc = get_date_range_utc(hoy_quito)
    ayer_inicio_utc, ayer_fin_utc = get_date_range_utc(ayer_quito)
    
    inicio_semana_actual_quito = hoy_quito - timedelta(days=hoy_quito.weekday())
    fin_semana_actual_quito = inicio_semana_actual_quito + timedelta(days=6)
    semana_actual_inicio_utc, _ = get_date_range_utc(inicio_semana_actual_quito)
    _, semana_actual_fin_utc = get_date_range_utc(fin_semana_actual_quito)
    
    inicio_semana_pasada_quito = inicio_semana_actual_quito - timedelta(weeks=1)
    fin_semana_pasada_quito = inicio_semana_pasada_quito + timedelta(days=6)
    semana_pasada_inicio_utc, _ = get_date_range_utc(inicio_semana_pasada_quito)
    _, semana_pasada_fin_utc = get_date_range_utc(fin_semana_pasada_quito)
    
    weekly_summary_calories = defaultdict(float)
    monthly_summary_calories = defaultdict(float)
    weekly_summary_consumed = defaultdict(float)
    monthly_summary_consumed = defaultdict(float)
    lifetime_totals = empty_stats()
    daily_stats_today = empty_stats()
    daily_stats_yesterday = empty_stats()
    current_week_stats = empty_stats()
    last_week_stats = empty_stats()
    
    chart_labels = []
    chart_data_calories_burned = []
    chart_data_calories_consumed = []
    chart_data_net_calories = []
    chart_data_bmr = []
    chart_data_exercise = []

    # Obtener datos iniciales para la tabla (días, página 1)
    daily_balance_result = get_calorie_balance_by_period(user_id, 'day', limit=10, page=1)
    daily_balance_data = daily_balance_result['data']

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
        bmr_result = cur.fetchone()
        user_bmr = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0

        print("Actualizando balances faltantes...")
        dias_actualizados = update_missing_balances(user_id)
        if dias_actualizados > 0:
            print(f"Se actualizaron {dias_actualizados} días de balances")

        print("Obteniendo resumenes semanales y mensuales...")
        weekly_summary_calories, monthly_summary_calories, weekly_summary_consumed, monthly_summary_consumed = get_calories_summary_from_balances(user_id)

        print("Obteniendo datos para graficos...")
        daily_balances = get_daily_balance_history(user_id, 30)

        for i, balance in enumerate(daily_balances):
            fecha_quito = hoy_quito - timedelta(days=29-i)
            chart_labels.append(fecha_quito.strftime('%d/%m'))
            
            chart_data_calories_consumed.append(balance['calories_consumed'])
            chart_data_exercise.append(balance['calories_exercise'])
            chart_data_bmr.append(balance['bmr_daily'])
            chart_data_calories_burned.append(balance['total_calories_out'])
            chart_data_net_calories.append(balance['net_calories'])

        print(f"Datos de grafico preparados: {len(chart_labels)} dias")

        print("Calculando totales de por vida...")
        exercise_tables = [
            'squat_entries', 'lunge_entries', 'pushup_entries', 'calf_raise_entries',
            'plank_entries', 'bicep_curl_entries', 'bent_over_row_entries', 
            'military_press_entries', 'tricep_extension_entries', 'sit_up_entries',
            'reverse_crunch_entries', 'dumbbell_deadlift_entries', 'walking_entries', 
            'cycling_entries'
        ]
        
        for table in exercise_tables:
            cur.execute(f"SELECT COALESCE(SUM(calories_burned), 0.0) FROM {table} WHERE user_id = %s", (user_id,))
            lifetime_totals['total_calories'] += float(cur.fetchone()[0])
        
        cur.execute("SELECT COALESCE(SUM(calories), 0) FROM calorie_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['calories_consumed'] = cur.fetchone()[0]
        
        lifetime_totals['total_calories'] = round(lifetime_totals['total_calories'], 2)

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
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM bicep_curl_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_bicep_curls'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM bent_over_row_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_bent_over_rows'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM military_press_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_military_press'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM tricep_extension_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_tricep_extensions'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM sit_up_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_sit_ups'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(repetitions), 0) FROM reverse_crunch_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_reverse_crunches'] = cur.fetchone()[0]
        cur.execute("SELECT COALESCE(SUM(dumbbell_deadlifts_count), 0) FROM dumbbell_deadlift_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['total_dumbbell_deadlifts'] = cur.fetchone()[0]

        print("Totales de por vida calculados")

        print("Obteniendo estadisticas actuales...")
        daily_stats_today = get_daily_exercise_summary(user_id, hoy_quito, conn, cur)
        daily_stats_yesterday = get_daily_exercise_summary(user_id, ayer_quito, conn, cur)
        current_week_stats = get_weekly_stats(user_id, semana_actual_inicio_utc, semana_actual_fin_utc)
        last_week_stats = get_weekly_stats(user_id, semana_pasada_inicio_utc, semana_pasada_fin_utc)

        print("Todas las estadisticas cargadas correctamente")

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar estadisticas: {e}', 'error')
        print(f"Database error in stats: {e}")
    except Exception as e:
        flash(f'Ocurrio un error al cargar estadisticas: {e}', 'error')
        print(f"Error in stats: {e}")
    finally:
        if cur: 
            cur.close()
        if conn: 
            conn.close()

    return render_template('progress.html', 
                           lifetime_totals=lifetime_totals,
                           weekly_summary_calories=weekly_summary_calories,
                           monthly_summary_calories=monthly_summary_calories,
                           weekly_summary_consumed=weekly_summary_consumed,
                           monthly_summary_consumed=monthly_summary_consumed,
                           daily_stats_today=daily_stats_today,
                           daily_stats_yesterday=daily_stats_yesterday,
                           current_week_stats=current_week_stats,
                           last_week_stats=last_week_stats,
                           chart_labels=chart_labels,
                           chart_data_calories_burned=chart_data_calories_burned,
                           chart_data_calories_consumed=chart_data_calories_consumed,
                           chart_data_net_calories=chart_data_net_calories,
                           chart_data_bmr=chart_data_bmr,
                           chart_data_exercise=chart_data_exercise,
                           user_bmr=user_bmr,
                           hoy_quito=hoy_quito,
                           ayer_quito=ayer_quito,
                           inicio_semana_actual_quito=inicio_semana_actual_quito,
                           fin_semana_actual_quito=fin_semana_actual_quito,
                           daily_balance_data=daily_balance_data,
                           balance_pagination=daily_balance_result)