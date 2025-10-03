from flask import Blueprint, render_template, redirect, url_for, request, flash, g
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timezone
from blueprints.calorie_calculations import update_today_balance

exercises_bp = Blueprint('exercises', __name__, template_folder='../templates/exercises')

# --- Factores de tiempo por ejercicio para el cálculo de calorías ---
EXERCISE_TIME_FACTORS = {
    'Sentadillas': 4,               # 4 segundos por repetición (bajar y subir)
    'Zancadas': 5,                  # 5 segundos por repetición (ambas piernas)
    'Flexiones de brazos': 4,       # 4 segundos por repetición
    'Elevación de talones': 2,      # 2 segundos por repetición
    'Plancha': 1,                   # Para plancha, el valor ya está en segundos
    'Curl de bíceps': 3,            # 3 segundos por repetición
    'Remo inclinado abierto': 4,    # 4 segundos por repetición
    'Press militar': 4,             # 4 segundos por repetición
    'Extensión de codo de pie': 3,  # 3 segundos por repetición
    'Elevación de tronco': 3,       # 3 segundos por repetición
    'Crunch invertido': 3,          # 3 segundos por repetición
    'Peso muerto con mancuernas': 4 # 4 segundos por repetición
}

# Función para calcular calorías quemadas
# Formula: Calorías = MET * Peso (kg) * Duración (horas)
def calculate_calories(exercise_name, count_or_duration, user_weight_kg, met_values):
    met_value = float(met_values.get(exercise_name, 0)) 
    
    if met_value == 0 or user_weight_kg is None or user_weight_kg <= 0:
        return 0

    if exercise_name == 'Plancha':
        duration_seconds = count_or_duration
    else:
        time_per_unit = EXERCISE_TIME_FACTORS.get(exercise_name, 3)
        duration_seconds = count_or_duration * time_per_unit
    
    duration_hours = duration_seconds / 3600
    calories = met_value * user_weight_kg * duration_hours
    
    return round(max(calories, 0), 2)

# Función auxiliar para formatear entradas de la base de datos (sin cambios)
def format_entries(raw_entries):
    formatted = []
    for entry in raw_entries:
        entry_id, timestamp, value, calories_burned = entry
        local_time = timestamp.astimezone(timezone.utc).astimezone(None)
        formatted.append({
            'id': entry_id,
            'date': local_time.strftime('%Y-%m-%d'),
            'time': local_time.strftime('%H:%M:%S'),
            'value': value,
            'calories_burned': calories_burned if calories_burned is not None else 0
        })
    return formatted

@exercises_bp.route('/register', methods=('GET', 'POST'))
@login_required
def register_exercise():
    user_id = g.user['id']
    conn = None
    cur = None
    exercise_types = []
    
    # Mapeo bidireccional (nombre original ↔ nombre con emoji)
    emoji_map = {
        'Sentadillas': '🦵 Sentadillas',
        'Zancadas': '🦵 Zancadas', 
        'Flexiones de brazos': '🏋️ Flexiones de brazos',
        'Elevación de talones': '🦶 Elevación de talones',
        'Plancha': '⏱️ Plancha',
        'Curl de bíceps': '💪 Curl de bíceps',
        'Remo inclinado abierto': '🚣 Remo inclinado abierto',
        'Press militar': '⬆️ Press militar',
        'Extensión de codo de pie': '💪 Extensión de codo',
        'Elevación de tronco': '🔺 Elevación de tronco',
        'Crunch invertido': '🔄 Crunch invertido',
        'Peso muerto con mancuernas': '🏋️‍♂️ Peso muerto con mancuernas',
        'Caminata': '🚶‍♂️ Caminata',
        'Ciclismo': '🚴 Ciclismo'
    }
    
    # Mapeo inverso (nombre con emoji → nombre original)
    reverse_emoji_map = {v: k for k, v in emoji_map.items()}
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT exercise_name FROM exercise_met_values ORDER BY exercise_name")
        exercise_types_raw = [row[0] for row in cur.fetchall()]
        
        # Obtener valores MET para mostrar en la plantilla
        cur.execute("SELECT exercise_name, met_value FROM exercise_met_values")
        met_values_raw = cur.fetchall()
        met_values = {name: float(value) for name, value in met_values_raw}

        all_exercises = exercise_types_raw 
        
        # Aplicar emojis solo para visualización
        exercise_types = [emoji_map.get(exercise, exercise) for exercise in all_exercises]

    except Exception as e:
        flash(f'Error al cargar tipos de ejercicio: {e}', 'error')
        print(f"Error loading exercise types: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    if request.method == 'POST':
        exercise_type_with_emoji = request.form['exercise_type']
        
        # Convertir nombre con emoji a nombre original para procesamiento
        exercise_type = reverse_emoji_map.get(exercise_type_with_emoji, exercise_type_with_emoji)
        
        value_input = request.form['value']

        error = None
        conn = None
        cur = None

        if not exercise_type or not value_input:
            error = 'Tipo de ejercicio y valor son requeridos.'
        else:
            try:
                value = int(value_input)
                if value <= 0:
                    error = 'El valor debe ser un número positivo.'
            except ValueError:
                error = 'Valor inválido. Por favor, ingresa un número.'

        if error is None:
            try:
                conn = get_db_connection()
                cur = conn.cursor()

                user_weight_kg = float(g.user.get('weight_kg', 70)) if g.user and g.user.get('weight_kg') else 70.0
                calories = 0

                # Manejar diferentes tipos de ejercicios
                if exercise_type in ['Caminata', 'Ciclismo']:
                    # Ejercicios de cardio - calorías se ingresan directamente
                    calories = float(value)
                    
                    if exercise_type == 'Caminata':
                        duration_minutes = request.form.get('duration_minutes')
                        if duration_minutes:
                            cur.execute("INSERT INTO walking_entries (user_id, calories_burned, duration_minutes) VALUES (%s, %s, %s)", 
                                      (user_id, calories, int(duration_minutes)))
                        else:
                            cur.execute("INSERT INTO walking_entries (user_id, calories_burned) VALUES (%s, %s)", 
                                      (user_id, calories))
                            if update_today_balance(g.user['id']):
                                print("✅ Balance actualizado después de ejercicio")
                    
                    elif exercise_type == 'Ciclismo':
                        resistance_level = request.form.get('resistance_level', 1)
                        cur.execute("INSERT INTO cycling_entries (user_id, calories_burned, resistance_level) VALUES (%s, %s, %s)", 
                                  (user_id, calories, int(resistance_level)))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                else:
                    # Ejercicios con cálculo MET
                    cur.execute("SELECT exercise_name, met_value FROM exercise_met_values WHERE exercise_name = %s", (exercise_type,))
                    met_value_row = cur.fetchone()
                    
                    met_values_dict = {met_value_row[0]: float(met_value_row[1])} if met_value_row else {}
                    calories = calculate_calories(exercise_type, value, user_weight_kg, met_values_dict)

                    # Las comparaciones ahora usan el nombre original (sin emoji)
                    if exercise_type == 'Sentadillas':
                        cur.execute("INSERT INTO squat_entries (user_id, squats_count, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Zancadas':
                        cur.execute("INSERT INTO lunge_entries (user_id, lunges_count, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Flexiones de brazos':
                        cur.execute("INSERT INTO pushup_entries (user_id, pushups_count, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Elevación de talones':
                        cur.execute("INSERT INTO calf_raise_entries (user_id, calf_raises_count, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Plancha':
                        cur.execute("INSERT INTO plank_entries (user_id, duration_seconds, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Curl de bíceps':
                        cur.execute("INSERT INTO bicep_curl_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Remo inclinado abierto':
                        cur.execute("INSERT INTO bent_over_row_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Press militar':
                        cur.execute("INSERT INTO military_press_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Extensión de codo de pie':
                        cur.execute("INSERT INTO tricep_extension_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Elevación de tronco':
                        cur.execute("INSERT INTO sit_up_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Crunch invertido':
                        cur.execute("INSERT INTO reverse_crunch_entries (user_id, repetitions, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    elif exercise_type == 'Peso muerto con mancuernas':
                        cur.execute("INSERT INTO dumbbell_deadlift_entries (user_id, dumbbell_deadlifts_count, calories_burned) VALUES (%s, %s, %s)", (user_id, value, calories))
                        if update_today_balance(g.user['id']):
                            print("✅ Balance actualizado después de ejercicio")
                    else:
                        error = "Tipo de ejercicio desconocido."
                    
                if error is None:
                    conn.commit()
                    # Mostrar el nombre con emoji en el mensaje de éxito
                    flash(f'¡{exercise_type_with_emoji} registrado con éxito! Calorías quemadas: {calories} Kcal', 'success')
                    return redirect(url_for('dashboard.index'))

            except Exception as e:
                error = f"Error al registrar el ejercicio: {e}"
                print(f"Error detailed: {e}")
        
        if error:
            flash(error, 'error')

    return render_template('register_exercise.html', exercise_types=exercise_types, exercise_time_factors=EXERCISE_TIME_FACTORS, met_values=met_values)

# Rutas para eliminar entradas (actualizadas para usar los nuevos nombres de tablas y URLs)
@exercises_bp.route('/delete/<string:exercise_type>/<int:entry_id>', methods=('POST',))
@login_required
def delete_entry(exercise_type, entry_id):
    user_id = g.user['id']
    conn = None
    cur = None
    
    # Mapeo inverso para la función de eliminar también
    reverse_emoji_map = {
        '🦵 Sentadillas': 'Sentadillas',
        '🦵 Zancadas': 'Zancadas', 
        '🏋️ Flexiones de brazos': 'Flexiones de brazos',
        '🦶 Elevación de talones': 'Elevación de talones',
        '⏱️ Plancha': 'Plancha',
        '💪 Curl de bíceps': 'Curl de bíceps',
        '🚣 Remo inclinado abierto': 'Remo inclinado abierto',
        '⬆️ Press militar': 'Press militar',
        '💪 Extensión de codo': 'Extensión de codo de pie',
        '🔺 Elevación de tronco': 'Elevación de tronco',
        '🔄 Crunch invertido': 'Crunch invertido',
        '🏋️‍♂️ Peso muerto con mancuernas': 'Peso muerto con mancuernas',
        '🚶‍♂️ Caminata': 'Caminata',
        '🚴 Ciclismo': 'Ciclismo'
    }
    
    # Convertir nombre con emoji a nombre original
    exercise_type_original = reverse_emoji_map.get(exercise_type, exercise_type)
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        table_map = {
            'Sentadillas': 'squat_entries',
            'Zancadas': 'lunge_entries',
            'Flexiones de brazos': 'pushup_entries',
            'Elevación de talones': 'calf_raise_entries',
            'Plancha': 'plank_entries',
            'Curl de bíceps': 'bicep_curl_entries',
            'Remo inclinado abierto': 'bent_over_row_entries',
            'Press militar': 'military_press_entries',
            'Extensión de codo de pie': 'tricep_extension_entries',
            'Elevación de tronco': 'sit_up_entries',
            'Crunch invertido': 'reverse_crunch_entries',
            'Peso muerto con mancuernas': 'dumbbell_deadlift_entries',
            'Caminata': 'walking_entries',
            'Ciclismo': 'cycling_entries'
        }
        table_name = table_map.get(exercise_type_original)

        if table_name:
            cur.execute(f"DELETE FROM {table_name} WHERE id = %s AND user_id = %s", (entry_id, user_id))
            conn.commit()
            flash(f'Entrada de {exercise_type} eliminada correctamente.', 'success')
        else:
            flash('Tipo de ejercicio para eliminar desconocido.', 'error')

    except Exception as e:
        flash(f'Error al eliminar la entrada de {exercise_type}: {e}', 'error')
        print(f"Error deleting entry: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('exercises.history'))



#--------------------------------------------------------------------------------------------
@exercises_bp.route('/history', methods=('GET',))
@login_required
def history():
    user_id = g.user['id']
    conn = None
    cur = None
    all_entries = []
    
    # Filtros
    exercise_filter = request.args.get('exercise_type')
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Obtener valores MET para cálculo
        cur.execute("SELECT exercise_name, met_value FROM exercise_met_values;")
        met_values_raw = cur.fetchall()
        met_values = {name: value for name, value in met_values_raw}

        # Sub-queries para cada tipo de ejercicio
        queries = []
        params = []

        # Sentadillas
        query_squats = "SELECT id, 'Sentadillas' as type, squats_count as value, timestamp, calories_burned FROM squat_entries WHERE user_id = %s"
        params_squats = [user_id]
        if exercise_filter and exercise_filter == 'Sentadillas':
            if start_date: query_squats += " AND DATE(timestamp) >= %s"; params_squats.append(start_date)
            if end_date: query_squats += " AND DATE(timestamp) <= %s"; params_squats.append(end_date)
            queries.append(query_squats)
            params.extend(params_squats)
        elif not exercise_filter:
            if start_date: query_squats += " AND DATE(timestamp) >= %s"; params_squats.append(start_date)
            if end_date: query_squats += " AND DATE(timestamp) <= %s"; params_squats.append(end_date)
            queries.append(query_squats)
            params.extend(params_squats)

        # Zancadas
        query_lunges = "SELECT id, 'Zancadas' as type, lunges_count as value, timestamp, calories_burned FROM lunge_entries WHERE user_id = %s"
        params_lunges = [user_id]
        if exercise_filter and exercise_filter == 'Zancadas':
            if start_date: query_lunges += " AND DATE(timestamp) >= %s"; params_lunges.append(start_date)
            if end_date: query_lunges += " AND DATE(timestamp) <= %s"; params_lunges.append(end_date)
            queries.append(query_lunges)
            params.extend(params_lunges)
        elif not exercise_filter:
            if start_date: query_lunges += " AND DATE(timestamp) >= %s"; params_lunges.append(start_date)
            if end_date: query_lunges += " AND DATE(timestamp) <= %s"; params_lunges.append(end_date)
            queries.append(query_lunges)
            params.extend(params_lunges)

        # Flexiones
        query_pushups = "SELECT id, 'Flexiones de brazos' as type, pushups_count as value, timestamp, calories_burned FROM pushup_entries WHERE user_id = %s"
        params_pushups = [user_id]
        if exercise_filter and exercise_filter == 'Flexiones de brazos':
            if start_date: query_pushups += " AND DATE(timestamp) >= %s"; params_pushups.append(start_date)
            if end_date: query_pushups += " AND DATE(timestamp) <= %s"; params_pushups.append(end_date)
            queries.append(query_pushups)
            params.extend(params_pushups)
        elif not exercise_filter:
            if start_date: query_pushups += " AND DATE(timestamp) >= %s"; params_pushups.append(start_date)
            if end_date: query_pushups += " AND DATE(timestamp) <= %s"; params_pushups.append(end_date)
            queries.append(query_pushups)
            params.extend(params_pushups)

        # Elevación de Talones
        query_calf_raises = "SELECT id, 'Elevación de talones' as type, calf_raises_count as value, timestamp, calories_burned FROM calf_raise_entries WHERE user_id = %s"
        params_calf_raises = [user_id]
        if exercise_filter and exercise_filter == 'Elevación de talones':
            if start_date: query_calf_raises += " AND DATE(timestamp) >= %s"; params_calf_raises.append(start_date)
            if end_date: query_calf_raises += " AND DATE(timestamp) <= %s"; params_calf_raises.append(end_date)
            queries.append(query_calf_raises)
            params.extend(params_calf_raises)
        elif not exercise_filter:
            if start_date: query_calf_raises += " AND DATE(timestamp) >= %s"; params_calf_raises.append(start_date)
            if end_date: query_calf_raises += " AND DATE(timestamp) <= %s"; params_calf_raises.append(end_date)
            queries.append(query_calf_raises)
            params.extend(params_calf_raises)

        # Plancha
        query_plank = "SELECT id, 'Plancha' as type, duration_seconds as value, timestamp, calories_burned FROM plank_entries WHERE user_id = %s"
        params_plank = [user_id]
        if exercise_filter and exercise_filter == 'Plancha':
            if start_date: query_plank += " AND DATE(timestamp) >= %s"; params_plank.append(start_date)
            if end_date: query_plank += " AND DATE(timestamp) <= %s"; params_plank.append(end_date)
            queries.append(query_plank)
            params.extend(params_plank)
        elif not exercise_filter:
            if start_date: query_plank += " AND DATE(timestamp) >= %s"; params_plank.append(start_date)
            if end_date: query_plank += " AND DATE(timestamp) <= %s"; params_plank.append(end_date)
            queries.append(query_plank)
            params.extend(params_plank)

        # Curl de bíceps
        query_bicep_curl = "SELECT id, 'Curl de bíceps' as type, repetitions as value, timestamp, calories_burned FROM bicep_curl_entries WHERE user_id = %s"
        params_bicep_curl = [user_id]
        if exercise_filter and exercise_filter == 'Curl de bíceps':
            if start_date: query_bicep_curl += " AND DATE(timestamp) >= %s"; params_bicep_curl.append(start_date)
            if end_date: query_bicep_curl += " AND DATE(timestamp) <= %s"; params_bicep_curl.append(end_date)
            queries.append(query_bicep_curl)
            params.extend(params_bicep_curl)
        elif not exercise_filter:
            if start_date: query_bicep_curl += " AND DATE(timestamp) >= %s"; params_bicep_curl.append(start_date)
            if end_date: query_bicep_curl += " AND DATE(timestamp) <= %s"; params_bicep_curl.append(end_date)
            queries.append(query_bicep_curl)
            params.extend(params_bicep_curl)

        # Remo inclinado abierto
        query_bent_over_row = "SELECT id, 'Remo inclinado abierto' as type, repetitions as value, timestamp, calories_burned FROM bent_over_row_entries WHERE user_id = %s"
        params_bent_over_row = [user_id]
        if exercise_filter and exercise_filter == 'Remo inclinado abierto':
            if start_date: query_bent_over_row += " AND DATE(timestamp) >= %s"; params_bent_over_row.append(start_date)
            if end_date: query_bent_over_row += " AND DATE(timestamp) <= %s"; params_bent_over_row.append(end_date)
            queries.append(query_bent_over_row)
            params.extend(params_bent_over_row)
        elif not exercise_filter:
            if start_date: query_bent_over_row += " AND DATE(timestamp) >= %s"; params_bent_over_row.append(start_date)
            if end_date: query_bent_over_row += " AND DATE(timestamp) <= %s"; params_bent_over_row.append(end_date)
            queries.append(query_bent_over_row)
            params.extend(params_bent_over_row)

        # Press militar
        query_military_press = "SELECT id, 'Press militar' as type, repetitions as value, timestamp, calories_burned FROM military_press_entries WHERE user_id = %s"
        params_military_press = [user_id]
        if exercise_filter and exercise_filter == 'Press militar':
            if start_date: query_military_press += " AND DATE(timestamp) >= %s"; params_military_press.append(start_date)
            if end_date: query_military_press += " AND DATE(timestamp) <= %s"; params_military_press.append(end_date)
            queries.append(query_military_press)
            params.extend(params_military_press)
        elif not exercise_filter:
            if start_date: query_military_press += " AND DATE(timestamp) >= %s"; params_military_press.append(start_date)
            if end_date: query_military_press += " AND DATE(timestamp) <= %s"; params_military_press.append(end_date)
            queries.append(query_military_press)
            params.extend(params_military_press)

        # Extensión de codo de pie
        query_tricep_extension = "SELECT id, 'Extensión de codo de pie' as type, repetitions as value, timestamp, calories_burned FROM tricep_extension_entries WHERE user_id = %s"
        params_tricep_extension = [user_id]
        if exercise_filter and exercise_filter == 'Extensión de codo de pie':
            if start_date: query_tricep_extension += " AND DATE(timestamp) >= %s"; params_tricep_extension.append(start_date)
            if end_date: query_tricep_extension += " AND DATE(timestamp) <= %s"; params_tricep_extension.append(end_date)
            queries.append(query_tricep_extension)
            params.extend(params_tricep_extension)
        elif not exercise_filter:
            if start_date: query_tricep_extension += " AND DATE(timestamp) >= %s"; params_tricep_extension.append(start_date)
            if end_date: query_tricep_extension += " AND DATE(timestamp) <= %s"; params_tricep_extension.append(end_date)
            queries.append(query_tricep_extension)
            params.extend(params_tricep_extension)

        # Elevación de tronco
        query_sit_up = "SELECT id, 'Elevación de tronco' as type, repetitions as value, timestamp, calories_burned FROM sit_up_entries WHERE user_id = %s"
        params_sit_up = [user_id]
        if exercise_filter and exercise_filter == 'Elevación de tronco':
            if start_date: query_sit_up += " AND DATE(timestamp) >= %s"; params_sit_up.append(start_date)
            if end_date: query_sit_up += " AND DATE(timestamp) <= %s"; params_sit_up.append(end_date)
            queries.append(query_sit_up)
            params.extend(params_sit_up)
        elif not exercise_filter:
            if start_date: query_sit_up += " AND DATE(timestamp) >= %s"; params_sit_up.append(start_date)
            if end_date: query_sit_up += " AND DATE(timestamp) <= %s"; params_sit_up.append(end_date)
            queries.append(query_sit_up)
            params.extend(params_sit_up)

        # Crunch invertido
        query_reverse_crunch = "SELECT id, 'Crunch invertido' as type, repetitions as value, timestamp, calories_burned FROM reverse_crunch_entries WHERE user_id = %s"
        params_reverse_crunch = [user_id]
        if exercise_filter and exercise_filter == 'Crunch invertido':
            if start_date: query_reverse_crunch += " AND DATE(timestamp) >= %s"; params_reverse_crunch.append(start_date)
            if end_date: query_reverse_crunch += " AND DATE(timestamp) <= %s"; params_reverse_crunch.append(end_date)
            queries.append(query_reverse_crunch)
            params.extend(params_reverse_crunch)
        elif not exercise_filter:
            if start_date: query_reverse_crunch += " AND DATE(timestamp) >= %s"; params_reverse_crunch.append(start_date)
            if end_date: query_reverse_crunch += " AND DATE(timestamp) <= %s"; params_reverse_crunch.append(end_date)
            queries.append(query_reverse_crunch)
            params.extend(params_reverse_crunch)

        # Peso muerto con mancuernas
        query_dumbbell_deadlifts = "SELECT id, 'Peso muerto con mancuernas' as type, dumbbell_deadlifts_count as value, timestamp, calories_burned FROM dumbbell_deadlift_entries WHERE user_id = %s"
        params_dumbbell_deadlifts = [user_id]
        if exercise_filter and exercise_filter == 'Peso muerto con mancuernas':
            if start_date: query_dumbbell_deadlifts += " AND DATE(timestamp) >= %s"; params_dumbbell_deadlifts.append(start_date)
            if end_date: query_dumbbell_deadlifts += " AND DATE(timestamp) <= %s"; params_dumbbell_deadlifts.append(end_date)
            queries.append(query_dumbbell_deadlifts)
            params.extend(params_dumbbell_deadlifts)
        elif not exercise_filter:
            if start_date: query_dumbbell_deadlifts += " AND DATE(timestamp) >= %s"; params_dumbbell_deadlifts.append(start_date)
            if end_date: query_dumbbell_deadlifts += " AND DATE(timestamp) <= %s"; params_dumbbell_deadlifts.append(end_date)
            queries.append(query_dumbbell_deadlifts)
            params.extend(params_dumbbell_deadlifts)

        # Caminata
        query_walking = "SELECT id, 'Caminata' as type, calories_burned as value, timestamp, calories_burned FROM walking_entries WHERE user_id = %s"
        params_walking = [user_id]
        if exercise_filter and exercise_filter == 'Caminata':
            if start_date: query_walking += " AND DATE(timestamp) >= %s"; params_walking.append(start_date)
            if end_date: query_walking += " AND DATE(timestamp) <= %s"; params_walking.append(end_date)
            queries.append(query_walking)
            params.extend(params_walking)
        elif not exercise_filter:
            if start_date: query_walking += " AND DATE(timestamp) >= %s"; params_walking.append(start_date)
            if end_date: query_walking += " AND DATE(timestamp) <= %s"; params_walking.append(end_date)
            queries.append(query_walking)
            params.extend(params_walking)

        # Ciclismo
        query_cycling = "SELECT id, 'Ciclismo' as type, calories_burned as value, timestamp, calories_burned FROM cycling_entries WHERE user_id = %s"
        params_cycling = [user_id]
        if exercise_filter and exercise_filter == 'Ciclismo':
            if start_date: query_cycling += " AND DATE(timestamp) >= %s"; params_cycling.append(start_date)
            if end_date: query_cycling += " AND DATE(timestamp) <= %s"; params_cycling.append(end_date)
            queries.append(query_cycling)
            params.extend(params_cycling)
        elif not exercise_filter:
            if start_date: query_cycling += " AND DATE(timestamp) >= %s"; params_cycling.append(start_date)
            if end_date: query_cycling += " AND DATE(timestamp) <= %s"; params_cycling.append(end_date)
            queries.append(query_cycling)
            params.extend(params_cycling)

        if queries:
            full_query = " UNION ALL ".join(queries) + " ORDER BY timestamp DESC;"
            cur.execute(full_query, tuple(params))
            all_entries_raw = cur.fetchall()

            for entry in all_entries_raw:
                entry_id, exercise_type, value, timestamp, calories = entry
                local_time = timestamp.astimezone(timezone.utc).astimezone(None)
                all_entries.append({
                    'id': entry_id,
                    'type': exercise_type,
                    'date': local_time.strftime('%Y-%m-%d'),
                    'time': local_time.strftime('%H:%M:%S'),
                    'value': value,
                    'calories': calories if calories is not None else calculate_calories(exercise_type, value, g.user.get('weight_kg'), met_values)
                })

    except Exception as e:
        flash(f'Error al cargar el historial de ejercicios: {e}', 'error')
        print(f"Error loading exercise history: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()

    return render_template('history.html', entries=all_entries, exercise_filter=exercise_filter, start_date=start_date, end_date=end_date)