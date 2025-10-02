from flask import Blueprint, render_template, g, flash
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
from collections import defaultdict

stats_bp = Blueprint('stats', __name__, template_folder='../templates/stats')

# Configurar zona horaria de Quito (GMT-5)
QUITO_TZ = timezone(timedelta(hours=-5))

def get_quito_time():
    """Obtiene la fecha y hora actual en zona horaria de Quito"""
    return datetime.now(QUITO_TZ)

def get_date_range_utc(date_quito):
    """Convierte una fecha de Quito a rango UTC para consultas SQL"""
    inicio_quito = datetime.combine(date_quito, datetime.min.time(), tzinfo=QUITO_TZ)
    fin_quito = datetime.combine(date_quito, datetime.max.time(), tzinfo=QUITO_TZ)
    return inicio_quito.astimezone(timezone.utc), fin_quito.astimezone(timezone.utc)

def empty_stats():
    return {
        'total_calories': 0,
        'total_squats': 0,
        'total_lunges': 0,
        'total_pushups': 0,
        'total_calf_raises': 0,
        'total_plank_duration': 0,
        'total_bicep_curls': 0,
        'total_bent_over_rows': 0,
        'total_military_press': 0,
        'total_tricep_extensions': 0,
        'total_sit_ups': 0,
        'total_reverse_crunches': 0,
        'calories_consumed': 0,
        'bmr': 0.0,
        'total_calories_out': 0.0,
        'net_calories': 0.0
    }

def get_first_exercise_date(user_id):
    """Obtiene la fecha del primer ejercicio registrado"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        cur.execute("""
            SELECT MIN(timestamp) FROM (
                SELECT timestamp FROM squat_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM lunge_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM pushup_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM calf_raise_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM plank_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM bicep_curl_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM bent_over_row_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM military_press_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM tricep_extension_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM sit_up_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM reverse_crunch_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM dumbbell_deadlift_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM walking_entries WHERE user_id = %s
                UNION ALL SELECT timestamp FROM cycling_entries WHERE user_id = %s
                UNION ALL SELECT created_at FROM calorie_entries WHERE user_id = %s
            ) AS all_dates
        """, (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, 
              user_id, user_id, user_id, user_id, user_id, user_id, user_id))
        
        result = cur.fetchone()
        if result and result[0]:
            # Convertir a fecha Quito
            return result[0].astimezone(QUITO_TZ).date()
        return get_quito_time().date()  # Si no hay datos, usar hoy
        
    except Exception as e:
        print(f"Error getting first exercise date: {e}")
        return get_quito_time().date()
    finally:
        if conn:
            conn.close()

def get_last_balance_date(user_id, cur):
    """Obtiene la última fecha con balance en la tabla"""
    try:
        cur.execute("SELECT MAX(date) FROM daily_calorie_balance WHERE user_id = %s", (user_id,))
        result = cur.fetchone()
        if result and result[0]:
            return result[0]
        return None
    except Exception as e:
        print(f"Error getting last balance date: {e}")
        return None

def update_missing_balances(user_id, conn, cur):
    """Actualiza balances faltantes desde la última fecha hasta hoy"""
    try:
        hoy_quito = get_quito_time().date()
        ultima_fecha = get_last_balance_date(user_id, cur)
        
        if not ultima_fecha:
            # Si no hay balances, usar primera fecha con ejercicios
            ultima_fecha = get_first_exercise_date(user_id)
            print(f"📅 No hay balances existentes, comenzando desde: {ultima_fecha}")
        else:
            # Empezar desde el día siguiente al último balance
            ultima_fecha = ultima_fecha + timedelta(days=1)
            print(f"🔄 Actualizando balances desde: {ultima_fecha} hasta: {hoy_quito}")
        
        dias_procesados = 0
        current_date = ultima_fecha
        
        while current_date <= hoy_quito:
            # Actualizar balance para este día
            update_daily_calorie_balance(user_id, current_date, conn, cur)
            dias_procesados += 1
            current_date += timedelta(days=1)
        
        if dias_procesados > 0:
            print(f"✅ Se actualizaron {dias_procesados} días de balances")
        else:
            print("ℹ️  Todos los balances están actualizados")
            
    except Exception as e:
        print(f"❌ Error actualizando balances faltantes: {e}")

# Función auxiliar para obtener datos agregados para un día específico
def get_daily_exercise_summary(user_id, target_date_quito, conn, cur):
    """Obtiene resumen diario usando fecha de Quito"""
    daily_summary = empty_stats()

    # Convertir fecha Quito a rango UTC para consulta
    inicio_utc, fin_utc = get_date_range_utc(target_date_quito)

    # Helper para obtener sumas de un ejercicio y sus calorías para un día
    def fetch_sums(table_name, count_col, user_id, inicio_utc, fin_utc):
        try:
            cur.execute(f"""
                SELECT COALESCE(SUM({count_col}), 0), COALESCE(SUM(calories_burned), 0.0) 
                FROM {table_name} 
                WHERE user_id = %s AND timestamp BETWEEN %s AND %s
            """, (user_id, inicio_utc, fin_utc))
            # Después de obtener walking y cycling, añade estos prints:
            print(f"🚶 Walking: {walking_result} para fecha {target_date_quito}")
            print(f"🚴 Cycling: {cycling_result} para fecha {target_date_quito}")
            return cur.fetchone()
        except Exception as e:
            print(f"Error en tabla {table_name} columna {count_col}: {e}")
            return (0, 0.0)

    # Ejercicios de fuerza
    squats_result = fetch_sums('squat_entries', 'squats_count', user_id, inicio_utc, fin_utc)
    daily_summary['total_squats'] = squats_result[0]
    daily_summary['total_calories'] += float(squats_result[1])

    lunges_result = fetch_sums('lunge_entries', 'lunges_count', user_id, inicio_utc, fin_utc)
    daily_summary['total_lunges'] = lunges_result[0]
    daily_summary['total_calories'] += float(lunges_result[1])

    pushups_result = fetch_sums('pushup_entries', 'pushups_count', user_id, inicio_utc, fin_utc)
    daily_summary['total_pushups'] = pushups_result[0]
    daily_summary['total_calories'] += float(pushups_result[1])

    calf_raises_result = fetch_sums('calf_raise_entries', 'calf_raises_count', user_id, inicio_utc, fin_utc)
    daily_summary['total_calf_raises'] = calf_raises_result[0]
    daily_summary['total_calories'] += float(calf_raises_result[1])

    plank_result = fetch_sums('plank_entries', 'duration_seconds', user_id, inicio_utc, fin_utc)
    daily_summary['total_plank_duration'] = plank_result[0]
    daily_summary['total_calories'] += float(plank_result[1])

    bicep_curls_result = fetch_sums('bicep_curl_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_bicep_curls'] = bicep_curls_result[0]
    daily_summary['total_calories'] += float(bicep_curls_result[1])

    bent_over_rows_result = fetch_sums('bent_over_row_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_bent_over_rows'] = bent_over_rows_result[0]
    daily_summary['total_calories'] += float(bent_over_rows_result[1])

    military_press_result = fetch_sums('military_press_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_military_press'] = military_press_result[0]
    daily_summary['total_calories'] += float(military_press_result[1])

    tricep_extensions_result = fetch_sums('tricep_extension_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_tricep_extensions'] = tricep_extensions_result[0]
    daily_summary['total_calories'] += float(tricep_extensions_result[1])

    sit_ups_result = fetch_sums('sit_up_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_sit_ups'] = sit_ups_result[0]
    daily_summary['total_calories'] += float(sit_ups_result[1])

    reverse_crunches_result = fetch_sums('reverse_crunch_entries', 'repetitions', user_id, inicio_utc, fin_utc)
    daily_summary['total_reverse_crunches'] = reverse_crunches_result[0]
    daily_summary['total_calories'] += float(reverse_crunches_result[1])

    dumbbell_deadlift_result = fetch_sums('dumbbell_deadlift_entries', 'dumbbell_deadlifts_count', user_id, inicio_utc, fin_utc)
    daily_summary['total_calories'] += float(dumbbell_deadlift_result[1])

    # Caminata - usar duration_minutes
    try:
        cur.execute("""
            SELECT COALESCE(SUM(duration_minutes), 0), COALESCE(SUM(calories_burned), 0.0) 
            FROM walking_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, inicio_utc, fin_utc))
        walking_result = cur.fetchone()
        daily_summary['total_calories'] += float(walking_result[1])
    except Exception as e:
        print(f"Error en walking_entries: {e}")

    # Ciclismo
    try:
        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0) 
            FROM cycling_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, inicio_utc, fin_utc))
        cycling_result = cur.fetchone()
        daily_summary['total_calories'] += float(cycling_result[0])
    except Exception as e:
        print(f"Error en cycling_entries: {e}")

    # --- OBTENER CALORÍAS CONSUMIDAS Y BMR PARA EL DÍA ---
    # Calorías consumidas
    cur.execute("""
        SELECT COALESCE(SUM(calories), 0) 
        FROM calorie_entries 
        WHERE user_id = %s AND DATE(created_at) = %s
    """, (user_id, target_date_quito))
    calories_consumed_result = cur.fetchone()
    daily_summary['calories_consumed'] = calories_consumed_result[0]

    # Obtener BMR del usuario
    cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
    bmr_result = cur.fetchone()
    user_bmr = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0
    
    # Calcular BMR DIARIO completo (no dividir entre 24)
    daily_summary['bmr'] = round(user_bmr, 2) if user_bmr > 0 else 0.0
    
    # Calcular totales finales
    daily_summary['total_calories_out'] = round(daily_summary['total_calories'] + daily_summary['bmr'], 2)
    daily_summary['net_calories'] = round(daily_summary['calories_consumed'] - daily_summary['total_calories_out'], 2)
    daily_summary['total_calories'] = round(daily_summary['total_calories'], 2)

    return daily_summary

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

def update_daily_calorie_balance(user_id, target_date_quito, conn, cur):
    """Actualiza o crea el balance calórico diario"""
    daily_summary = get_daily_exercise_summary(user_id, target_date_quito, conn, cur)
    
    # Usar BMR DIARIO completo, no dividido
    cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
    bmr_result = cur.fetchone()
    user_bmr_daily = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0
    
    total_calories_out = round(daily_summary['total_calories'] + user_bmr_daily, 2)
    net_calories = round(daily_summary['calories_consumed'] - total_calories_out, 2)
    
    # Insertar o actualizar el balance diario
    cur.execute("""
        INSERT INTO daily_calorie_balance 
        (user_id, date, calories_consumed, calories_exercise, bmr_daily, total_calories_out, net_calories)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (user_id, date) 
        DO UPDATE SET
            calories_consumed = EXCLUDED.calories_consumed,
            calories_exercise = EXCLUDED.calories_exercise,
            bmr_daily = EXCLUDED.bmr_daily,
            total_calories_out = EXCLUDED.total_calories_out,
            net_calories = EXCLUDED.net_calories,
            updated_at = CURRENT_TIMESTAMP
    """, (user_id, target_date_quito, daily_summary['calories_consumed'], 
          daily_summary['total_calories'], user_bmr_daily, total_calories_out, net_calories))
    print(f"💾 Guardando balance para {target_date_quito}:")
    print(f"   - Ejercicio: {daily_summary['total_calories']} Kcal")
    print(f"   - Consumidas: {daily_summary['calories_consumed']} Kcal")

def get_daily_balance_history(user_id, days=30):
    """Obtiene el historial de balance calórico"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        hoy_quito = get_quito_time().date()
        fecha_inicio = hoy_quito - timedelta(days=days-1)
        
        cur.execute("""
            SELECT date, calories_consumed, calories_exercise, bmr_daily, 
                   total_calories_out, net_calories
            FROM daily_calorie_balance 
            WHERE user_id = %s AND date BETWEEN %s AND %s
            ORDER BY date
        """, (user_id, fecha_inicio, hoy_quito))
        
        balances = cur.fetchall()
        
        # Llenar días faltantes con ceros
        balance_dict = {row[0]: {
            'calories_consumed': row[1],
            'calories_exercise': float(row[2]),
            'bmr_daily': float(row[3]),
            'total_calories_out': float(row[4]),
            'net_calories': float(row[5])
        } for row in balances}
        
        history = []
        for i in range(days):
            fecha = fecha_inicio + timedelta(days=i)
            if fecha in balance_dict:
                history.append(balance_dict[fecha])
            else:
                history.append({
                    'calories_consumed': 0,
                    'calories_exercise': 0.0,
                    'bmr_daily': 0.0,
                    'total_calories_out': 0.0,
                    'net_calories': 0.0
                })
        
        return history
        
    except Exception as e:
        print(f"Error getting daily balance history: {e}")
        return []
    finally:
        if conn:
            conn.close()

def get_calories_summary_from_balances(user_id):
    """Obtiene resumen de calorías por semana y mes desde la tabla de balances"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Obtener todos los balances ordenados por fecha
        cur.execute("""
            SELECT date, calories_exercise, calories_consumed 
            FROM daily_calorie_balance 
            WHERE user_id = %s 
            ORDER BY date
        """, (user_id,))
        
        balances = cur.fetchall()
        
        weekly_summary_calories = defaultdict(float)
        monthly_summary_calories = defaultdict(float)
        weekly_summary_consumed = defaultdict(float)
        monthly_summary_consumed = defaultdict(float)
        
        for date, calories_exercise, calories_consumed in balances:
            # Convertir a Quito para agrupaciones
            fecha_quito = date
            
            # Resumen semanal (considerando Lunes como inicio)
            week_start_date = fecha_quito - timedelta(days=fecha_quito.weekday())
            week_key = week_start_date.strftime('%Y-%m-%d')
            weekly_summary_calories[week_key] += float(calories_exercise)
            weekly_summary_consumed[week_key] += calories_consumed

            # Resumen mensual
            month_key = fecha_quito.strftime('%Y-%m')
            monthly_summary_calories[month_key] += float(calories_exercise)
            monthly_summary_consumed[month_key] += calories_consumed

        # Redondear y ordenar
        weekly_summary_calories = {k: round(v, 2) for k, v in sorted(weekly_summary_calories.items(), reverse=True)}
        monthly_summary_calories = {k: round(v, 2) for k, v in sorted(monthly_summary_calories.items(), reverse=True)}
        weekly_summary_consumed = {k: v for k, v in sorted(weekly_summary_consumed.items(), reverse=True)}
        monthly_summary_consumed = {k: v for k, v in sorted(monthly_summary_consumed.items(), reverse=True)}
        
        return weekly_summary_calories, monthly_summary_calories, weekly_summary_consumed, monthly_summary_consumed
        
    except Exception as e:
        print(f"Error getting calories summary from balances: {e}")
        return defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
    finally:
        if conn:
            conn.close()

@stats_bp.route('/')
@login_required
def progress():
    user_id = g.user['id']
    conn = None
    cur = None
    
    # Obtener tiempo actual en Quito
    ahora_quito = get_quito_time()
    hoy_quito = ahora_quito.date()
    ayer_quito = hoy_quito - timedelta(days=1)
    
    # Calcular rangos de fechas en Quito
    hoy_inicio_utc, hoy_fin_utc = get_date_range_utc(hoy_quito)
    ayer_inicio_utc, ayer_fin_utc = get_date_range_utc(ayer_quito)
    
    # Calcular semana actual (Lunes a Domingo)
    inicio_semana_actual_quito = hoy_quito - timedelta(days=hoy_quito.weekday())
    fin_semana_actual_quito = inicio_semana_actual_quito + timedelta(days=6)
    semana_actual_inicio_utc, _ = get_date_range_utc(inicio_semana_actual_quito)
    _, semana_actual_fin_utc = get_date_range_utc(fin_semana_actual_quito)
    
    # Calcular semana pasada
    inicio_semana_pasada_quito = inicio_semana_actual_quito - timedelta(weeks=1)
    fin_semana_pasada_quito = inicio_semana_pasada_quito + timedelta(days=6)
    semana_pasada_inicio_utc, _ = get_date_range_utc(inicio_semana_pasada_quito)
    _, semana_pasada_fin_utc = get_date_range_utc(fin_semana_pasada_quito)
    
    # Inicializar variables
    weekly_summary_calories = defaultdict(float)
    monthly_summary_calories = defaultdict(float)
    weekly_summary_consumed = defaultdict(float)
    monthly_summary_consumed = defaultdict(float)
    lifetime_totals = empty_stats()
    daily_stats_today = empty_stats()
    daily_stats_yesterday = empty_stats()
    current_week_stats = empty_stats()
    last_week_stats = empty_stats()
    
    # Datos para gráficos
    chart_labels = []
    chart_data_calories_burned = []
    chart_data_calories_consumed = []
    chart_data_net_calories = []
    chart_data_bmr = []
    chart_data_exercise = []

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # --- Obtener BMR del usuario para cálculos ---
        cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
        bmr_result = cur.fetchone()
        user_bmr = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0

        # --- ACTUALIZAR BALANCES FALTANTES ---
        print("🔄 Actualizando balances faltantes...")
        update_missing_balances(user_id, conn, cur)

        # --- OBTENER RESUMENES SEMANALES Y MENSUALES DESDE BALANCES ---
        print("📊 Obteniendo resúmenes semanales y mensuales...")
        weekly_summary_calories, monthly_summary_calories, weekly_summary_consumed, monthly_summary_consumed = get_calories_summary_from_balances(user_id)

        # --- OBTENER DATOS PARA GRÁFICO DE ÚLTIMOS 30 DÍAS ---
        print("📈 Obteniendo datos para gráficos...")
        daily_balances = get_daily_balance_history(user_id, 30)

        # Limpiar arrays antes de llenar
        chart_labels.clear()
        chart_data_calories_consumed.clear()
        chart_data_exercise.clear()
        chart_data_bmr.clear()
        chart_data_calories_burned.clear()
        chart_data_net_calories.clear()

        for i, balance in enumerate(daily_balances):
            fecha_quito = hoy_quito - timedelta(days=29-i)  # Orden correcto (más antiguo primero)
            chart_labels.append(fecha_quito.strftime('%d/%m'))
            
            chart_data_calories_consumed.append(balance['calories_consumed'])
            chart_data_exercise.append(balance['calories_exercise'])
            chart_data_bmr.append(balance['bmr_daily'])
            chart_data_calories_burned.append(balance['total_calories_out'])
            chart_data_net_calories.append(balance['net_calories'])

        print(f"✅ Datos de gráfico preparados: {len(chart_labels)} días")

        # --- Obtener totales de por vida ---
        print("🏆 Calculando totales de por vida...")
        # Lista de todas las tablas de ejercicios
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
        
        # Calorías consumidas de por vida
        cur.execute("SELECT COALESCE(SUM(calories), 0) FROM calorie_entries WHERE user_id = %s", (user_id,))
        lifetime_totals['calories_consumed'] = cur.fetchone()[0]
        
        lifetime_totals['total_calories'] = round(lifetime_totals['total_calories'], 2)

        # Sumar repeticiones/duraciones de por vida para ejercicios específicos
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

        print(f"✅ Totales de por vida calculados")

        # --- Obtener estadísticas actuales ---
        print("📋 Obteniendo estadísticas actuales...")
        daily_stats_today = get_daily_exercise_summary(user_id, hoy_quito, conn, cur)
        daily_stats_yesterday = get_daily_exercise_summary(user_id, ayer_quito, conn, cur)
        current_week_stats = get_weekly_stats(user_id, semana_actual_inicio_utc, semana_actual_fin_utc)
        last_week_stats = get_weekly_stats(user_id, semana_pasada_inicio_utc, semana_pasada_fin_utc)

        print("🎯 Todas las estadísticas cargadas correctamente")

    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar estadísticas: {e}', 'error')
        print(f"Database error in stats: {e}")
    except Exception as e:
        flash(f'Ocurrió un error al cargar estadísticas: {e}', 'error')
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
                           # Pasar fechas de Quito para debug
                           hoy_quito=hoy_quito,
                           ayer_quito=ayer_quito,
                           inicio_semana_actual_quito=inicio_semana_actual_quito,
                           fin_semana_actual_quito=fin_semana_actual_quito)