# blueprints/calorie_calculations.py
from datetime import datetime, timedelta, timezone
from config import get_db_connection
from collections import defaultdict

# Configuración de zona horaria
QUITO_TZ = timezone(timedelta(hours=-5))

# ==================== CÁLCULOS BMR ====================

def calculate_bmr(weight_kg, height_cm, age, gender):
    """
    Calcula la Tasa Metabólica Basal usando la ecuación de Harris-Benedict
    
    Args:
        weight_kg: Peso en kilogramos
        height_cm: Altura en centímetros
        age: Edad en años
        gender: 'male' o 'female' (case insensitive)
    
    Returns:
        BMR en calorías por día
    """
    gender_lower = gender.lower() if gender else 'male'
    
    if gender_lower == 'male':
        bmr = 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)
    else:  # female
        bmr = 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)
    
    return round(bmr, 2)

def calculate_age(birth_date):
    """Calcula la edad a partir de la fecha de nacimiento"""
    today = datetime.now().date()
    age = today.year - birth_date.year
    
    # Ajustar si aún no ha pasado el cumpleaños este año
    if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
        age -= 1
    
    return age

# ==================== GESTIÓN DE BALANCE CALÓRICO ====================

def get_quito_time():
    """Obtiene la fecha y hora actual en zona horaria de Quito"""
    return datetime.now(QUITO_TZ)

def get_date_range_utc(date_quito):
    """Convierte una fecha de Quito a rango UTC para consultas SQL"""
    inicio_quito = datetime.combine(date_quito, datetime.min.time(), tzinfo=QUITO_TZ)
    fin_quito = datetime.combine(date_quito, datetime.max.time(), tzinfo=QUITO_TZ)
    
    inicio_utc = inicio_quito.astimezone(timezone.utc)
    fin_utc = fin_quito.astimezone(timezone.utc)
    
    return inicio_utc, fin_utc

def empty_stats():
    """Retorna un diccionario vacío para estadísticas"""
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
                UNION ALL SELECT end_eating FROM calorie_entries WHERE user_id = %s
            ) AS all_dates
        """, (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, 
              user_id, user_id, user_id, user_id, user_id, user_id, user_id))
        
        result = cur.fetchone()
        if result and result[0]:
            return result[0].astimezone(QUITO_TZ).date()
        return get_quito_time().date()
        
    except Exception as e:
        print(f"Error getting first exercise date: {e}")
        return get_quito_time().date()
    finally:
        if conn:
            conn.close()

def get_daily_exercise_summary(user_id, target_date_quito, conn, cur):
    """Obtiene resumen diario usando fecha de Quito"""
    daily_summary = empty_stats()
    inicio_utc, fin_utc = get_date_range_utc(target_date_quito)

    def fetch_sums(table_name, count_col):
        try:
            cur.execute(f"""
                SELECT COALESCE(SUM({count_col}), 0), COALESCE(SUM(calories_burned), 0.0) 
                FROM {table_name} 
                WHERE user_id = %s AND timestamp BETWEEN %s AND %s
            """, (user_id, inicio_utc, fin_utc))
            return cur.fetchone()
        except Exception as e:
            print(f"Error en tabla {table_name} columna {count_col}: {e}")
            return (0, 0.0)

    # Ejercicios de fuerza (tu código actual)
    squats_result = fetch_sums('squat_entries', 'squats_count')
    daily_summary['total_squats'] = squats_result[0]
    daily_summary['total_calories'] += float(squats_result[1])

    lunges_result = fetch_sums('lunge_entries', 'lunges_count')
    daily_summary['total_lunges'] = lunges_result[0]
    daily_summary['total_calories'] += float(lunges_result[1])

    pushups_result = fetch_sums('pushup_entries', 'pushups_count')
    daily_summary['total_pushups'] = pushups_result[0]
    daily_summary['total_calories'] += float(pushups_result[1])

    calf_raises_result = fetch_sums('calf_raise_entries', 'calf_raises_count')
    daily_summary['total_calf_raises'] = calf_raises_result[0]
    daily_summary['total_calories'] += float(calf_raises_result[1])

    plank_result = fetch_sums('plank_entries', 'duration_seconds')
    daily_summary['total_plank_duration'] = plank_result[0]
    daily_summary['total_calories'] += float(plank_result[1])

    bicep_curls_result = fetch_sums('bicep_curl_entries', 'repetitions')
    daily_summary['total_bicep_curls'] = bicep_curls_result[0]
    daily_summary['total_calories'] += float(bicep_curls_result[1])

    bent_over_rows_result = fetch_sums('bent_over_row_entries', 'repetitions')
    daily_summary['total_bent_over_rows'] = bent_over_rows_result[0]
    daily_summary['total_calories'] += float(bent_over_rows_result[1])

    military_press_result = fetch_sums('military_press_entries', 'repetitions')
    daily_summary['total_military_press'] = military_press_result[0]
    daily_summary['total_calories'] += float(military_press_result[1])

    tricep_extensions_result = fetch_sums('tricep_extension_entries', 'repetitions')
    daily_summary['total_tricep_extensions'] = tricep_extensions_result[0]
    daily_summary['total_calories'] += float(tricep_extensions_result[1])

    sit_ups_result = fetch_sums('sit_up_entries', 'repetitions')
    daily_summary['total_sit_ups'] = sit_ups_result[0]
    daily_summary['total_calories'] += float(sit_ups_result[1])

    reverse_crunches_result = fetch_sums('reverse_crunch_entries', 'repetitions')
    daily_summary['total_reverse_crunches'] = reverse_crunches_result[0]
    daily_summary['total_calories'] += float(reverse_crunches_result[1])

    dumbbell_deadlift_result = fetch_sums('dumbbell_deadlift_entries', 'dumbbell_deadlifts_count')
    daily_summary['total_calories'] += float(dumbbell_deadlift_result[1])

    # Caminata
    try:
        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0)
            FROM walking_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, inicio_utc, fin_utc))
        walking_result = cur.fetchone()
        daily_summary['total_calories'] += float(walking_result[0] or 0.0)
    except Exception as e:
        print(f"❌ Error en walking_entries: {e}")

    # Ciclismo
    try:
        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0)
            FROM cycling_entries 
            WHERE user_id = %s AND timestamp BETWEEN %s AND %s
        """, (user_id, inicio_utc, fin_utc))
        cycling_result = cur.fetchone()
        daily_summary['total_calories'] += float(cycling_result[0] or 0.0)
    except Exception as e:
        print(f"❌ Error en cycling_entries: {e}")

    # Calorías consumidas
    cur.execute("""
        SELECT COALESCE(SUM(calories), 0) 
        FROM calorie_entries 
        WHERE user_id = %s AND DATE(end_eating) = %s
    """, (user_id, target_date_quito))
    calories_consumed_result = cur.fetchone()
    daily_summary['calories_consumed'] = calories_consumed_result[0]

    # Obtener BMR del usuario
    cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
    bmr_result = cur.fetchone()
    user_bmr = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0
    
    daily_summary['bmr'] = round(user_bmr, 2) if user_bmr > 0 else 0.0
    daily_summary['total_calories_out'] = round(daily_summary['total_calories'] + daily_summary['bmr'], 2)
    daily_summary['net_calories'] = round(daily_summary['calories_consumed'] - daily_summary['total_calories_out'], 2)
    daily_summary['total_calories'] = round(daily_summary['total_calories'], 2)

    return daily_summary

def update_daily_calorie_balance(user_id, target_date_quito, conn=None, cur=None):
    """Actualiza o crea el balance calórico diario"""
    should_close = False
    if conn is None:
        conn = get_db_connection()
        cur = conn.cursor()
        should_close = True
    
    try:
        daily_summary = get_daily_exercise_summary(user_id, target_date_quito, conn, cur)
        
        # Obtener BMR
        cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
        bmr_result = cur.fetchone()
        user_bmr_daily = float(bmr_result[0]) if bmr_result and bmr_result[0] else 0.0
        
        # Calcular totales
        total_calories_out = round(daily_summary['total_calories'] + user_bmr_daily, 2)
        net_calories = round(daily_summary['calories_consumed'] - total_calories_out, 2)
        
        # Insertar o actualizar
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
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"Error updating daily balance: {e}")
        conn.rollback()
        return False
    finally:
        if should_close and conn:
            conn.close()

def update_today_balance(user_id):
    """Actualiza SOLO el balance de hoy"""
    hoy_quito = get_quito_time().date()
    return update_daily_calorie_balance(user_id, hoy_quito)

def update_missing_balances(user_id):
    """Actualiza balances faltantes (para estadísticas)"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        hoy_quito = get_quito_time().date()
        
        # Obtener última fecha con balance
        cur.execute("SELECT MAX(date) FROM daily_calorie_balance WHERE user_id = %s", (user_id,))
        result = cur.fetchone()
        ultima_fecha = result[0] if result and result[0] else get_first_exercise_date(user_id)
        
        if not ultima_fecha:
            ultima_fecha = hoy_quito
        
        # Actualizar desde última fecha hasta hoy
        current_date = ultima_fecha
        dias_actualizados = 0
        
        while current_date <= hoy_quito:
            if update_daily_calorie_balance(user_id, current_date, conn, cur):
                dias_actualizados += 1
            current_date += timedelta(days=1)
        
        conn.commit()
        return dias_actualizados
        
    except Exception as e:
        print(f"Error updating missing balances: {e}")
        conn.rollback()
        return 0
    finally:
        if conn:
            conn.close()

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
            fecha_quito = date
            
            week_start_date = fecha_quito - timedelta(days=fecha_quito.weekday())
            week_key = week_start_date.strftime('%Y-%m-%d')
            weekly_summary_calories[week_key] += float(calories_exercise)
            weekly_summary_consumed[week_key] += calories_consumed

            month_key = fecha_quito.strftime('%Y-%m')
            monthly_summary_calories[month_key] += float(calories_exercise)
            monthly_summary_consumed[month_key] += calories_consumed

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