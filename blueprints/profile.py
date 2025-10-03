from flask import Blueprint, render_template, redirect, url_for, request, flash, g
from blueprints.auth import login_required
from config import get_db_connection, hash_password, verify_password
import psycopg2
from datetime import datetime
# Importar la función de cálculo de calorías y factores de tiempo desde el blueprint de ejercicios
from blueprints.exercises import calculate_calories, EXERCISE_TIME_FACTORS 
from .calorie_calculations import calculate_bmr, calculate_age

profile_bp = Blueprint('profile', __name__, template_folder='../templates/profile')

# Definir metas diarias por defecto si el usuario no tiene ninguna configurada
DEFAULT_DAILY_GOALS = {
    'goal_calories_burned': 300, # Kcal
    'goal_total_squats': 50,
    'goal_total_lunges': 40,
    'goal_total_pushups': 30,
    'goal_total_calf_raises': 60,
    'goal_total_plank_duration': 120, # segundos (2 minutos)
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

@profile_bp.route('/settings', methods=('GET', 'POST'))
@login_required
def settings():
    user_id = g.user['id']
    conn = None
    cur = None
    user_data = None
    daily_goals = DEFAULT_DAILY_GOALS.copy()
    
    total_potential_calories_from_exercises = 0.0
    
    # Variables para calorías individuales por meta de ejercicio
    calories_squats_goal = 0.0
    calories_lunges_goal = 0.0
    calories_pushups_goal = 0.0
    calories_calf_raises_goal = 0.0
    calories_plank_goal = 0.0
    calories_bicep_curls_goal = 0.0
    calories_bent_over_rows_goal = 0.0
    calories_military_press_goal = 0.0
    calories_tricep_extensions_goal = 0.0
    calories_sit_ups_goal = 0.0
    calories_reverse_crunches_goal = 0.0
    calories_dumbbell_deadlifts_goal = 0.0

    met_values = {}
    user_weight_kg = float(g.user.get('weight_kg', 70)) if g.user and g.user.get('weight_kg') else 70.0

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # --- Cargar datos del perfil del usuario ---
        cur.execute(
            "SELECT username, gender, birth_date, height_cm, weight_kg, bmr FROM user_profiles WHERE id = %s",
            (user_id,)
        )
        user_profile_data = cur.fetchone()
        if user_profile_data:
            user_data = {
                'username': user_profile_data[0],
                'gender': user_profile_data[1],
                'birth_date': user_profile_data[2],
                'height_cm': user_profile_data[3],
                'weight_kg': user_profile_data[4],
                'bmr': user_profile_data[5] 
            }
            # Actualizar user_weight_kg si se carga del perfil
            if user_data['weight_kg'] is not None:
                user_weight_kg = float(user_data['weight_kg'])

            # Calcular edad si hay fecha de nacimiento
            if user_data and user_data['birth_date']:
                user_data['age'] = calculate_age(user_data['birth_date'])
        
        # --- Cargar metas diarias del usuario ---
        # Verificar qué columnas existen en user_goals
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name='user_goals' AND table_schema='public'
            ORDER BY column_name
        """)
        existing_columns = [row[0] for row in cur.fetchall()]
        
        # Construir la consulta dinámicamente
        select_columns = []
        expected_columns = [
            'goal_calories_burned', 'goal_total_squats', 'goal_total_lunges', 
            'goal_total_pushups', 'goal_total_calf_raises', 'goal_total_plank_duration',
            'goal_total_bicep_curls', 'goal_total_bent_over_rows', 'goal_total_military_press',
            'goal_total_tricep_extensions', 'goal_total_sit_ups', 'goal_total_reverse_crunches',
            'goal_total_dumbbell_deadlifts', 'goal_walking_calories', 'goal_cycling_calories','goal_calories_consumed'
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
        else:
            # Si el usuario no tiene metas, insertarlas con los valores por defecto
            insert_columns = ['user_id'] + [col for col in expected_columns if col in existing_columns]
            insert_placeholders = ['%s'] * len(insert_columns)
            insert_values = [user_id] + [daily_goals[col] for col in insert_columns if col != 'user_id']
            
            cur.execute(
                f"INSERT INTO user_goals ({', '.join(insert_columns)}) VALUES ({', '.join(insert_placeholders)})",
                tuple(insert_values)
            )
            conn.commit()
        
        # --- Obtener todos los valores MET de la base de datos para el cálculo ---
        cur.execute("SELECT exercise_name, met_value FROM exercise_met_values;")
        met_values_raw = cur.fetchall()
        met_values = {name: float(value) for name, value in met_values_raw}

        # --- Calcular calorías totales y individuales potenciales de las metas de EJERCICIOS ---
        # Solo calcular para ejercicios que usan MET (excluyendo walking y cycling)
        calories_squats_goal = calculate_calories('Sentadillas', daily_goals['goal_total_squats'], user_weight_kg, met_values)
        calories_lunges_goal = calculate_calories('Zancadas', daily_goals['goal_total_lunges'], user_weight_kg, met_values)
        calories_pushups_goal = calculate_calories('Flexiones de brazos', daily_goals['goal_total_pushups'], user_weight_kg, met_values)
        calories_calf_raises_goal = calculate_calories('Elevación de talones', daily_goals['goal_total_calf_raises'], user_weight_kg, met_values)
        calories_plank_goal = calculate_calories('Plancha', daily_goals['goal_total_plank_duration'], user_weight_kg, met_values)
        calories_bicep_curls_goal = calculate_calories('Curl de bíceps', daily_goals['goal_total_bicep_curls'], user_weight_kg, met_values)
        calories_bent_over_rows_goal = calculate_calories('Remo inclinado', daily_goals['goal_total_bent_over_rows'], user_weight_kg, met_values)
        calories_military_press_goal = calculate_calories('Press militar', daily_goals['goal_total_military_press'], user_weight_kg, met_values)
        calories_tricep_extensions_goal = calculate_calories('Extensión de codo', daily_goals['goal_total_tricep_extensions'], user_weight_kg, met_values)
        calories_sit_ups_goal = calculate_calories('Elevación de tronco', daily_goals['goal_total_sit_ups'], user_weight_kg, met_values)
        calories_reverse_crunches_goal = calculate_calories('Crunch invertido', daily_goals['goal_total_reverse_crunches'], user_weight_kg, met_values)
        calories_dumbbell_deadlifts_goal = calculate_calories('Peso muerto con mancuernas', daily_goals['goal_total_dumbbell_deadlifts'], user_weight_kg, met_values)
        
        total_potential_calories_from_exercises = round(
            calories_squats_goal + 
            calories_lunges_goal + 
            calories_pushups_goal + 
            calories_calf_raises_goal + 
            calories_plank_goal +
            calories_bicep_curls_goal +
            calories_bent_over_rows_goal +
            calories_military_press_goal +
            calories_tricep_extensions_goal +
            calories_sit_ups_goal +
            calories_reverse_crunches_goal +
            calories_dumbbell_deadlifts_goal, 2
        )

        if request.method == 'POST':
            username = request.form['username']
            gender = request.form.get('gender')
            birth_date_str = request.form.get('birth_date')
            height_cm_str = request.form.get('height_cm')
            weight_kg_str = request.form.get('weight_kg')
            new_password = request.form.get('new_password')

            error = None

            if not username:
                error = 'El nombre de usuario es requerido.'

            if error is None:
                try:
                    birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date() if birth_date_str else None
                    height_cm = int(height_cm_str) if height_cm_str else None
                    weight_kg = float(weight_kg_str) if weight_kg_str else None
                    
                    # CALCULAR NUEVO BMR SI CAMBIAN LOS DATOS RELEVANTES
                    bmr = None
                    if all([weight_kg, height_cm, birth_date, gender]):
                        age = calculate_age(birth_date)
                        bmr = calculate_bmr(weight_kg, height_cm, age, gender)

                    # Si el peso cambia, actualizamos user_weight_kg para los cálculos posteriores
                    if weight_kg is not None:
                        user_weight_kg = weight_kg

                    update_fields = ['username = %s', 'gender = %s', 'birth_date = %s', 'height_cm = %s', 'weight_kg = %s']
                    update_values = [username, gender, birth_date, height_cm, weight_kg]

                    # Agregar BMR a la actualización si se calculó
                    if bmr is not None:
                        update_fields.append('bmr = %s')
                        update_values.append(bmr)

                    if new_password:
                        hashed_pwd = hash_password(new_password)
                        update_fields.append('password_hash = %s')
                        update_values.append(hashed_pwd)
                    
                    update_query = f"UPDATE user_profiles SET {', '.join(update_fields)} WHERE id = %s"
                    update_values.append(user_id)

                    cur.execute(update_query, tuple(update_values))

                    # --- Actualizar metas diarias ---
                    for goal_key in daily_goals.keys():
                        if goal_key in request.form:
                            try:
                                daily_goals[goal_key] = int(request.form[goal_key])
                            except (ValueError, TypeError):
                                # Si falla la conversión, mantener el valor actual
                                pass

                    # Actualizar user_goals con todas las columnas disponibles
                    update_goal_columns = []
                    update_goal_values = []
                    
                    for col in expected_columns:
                        if col in existing_columns and col in daily_goals:
                            update_goal_columns.append(f"{col} = %s")
                            update_goal_values.append(daily_goals[col])
                    
                    if update_goal_columns:
                        update_goal_query = f"UPDATE user_goals SET {', '.join(update_goal_columns)} WHERE user_id = %s"
                        update_goal_values.append(user_id)
                        cur.execute(update_goal_query, tuple(update_goal_values))

                    conn.commit()
                    flash('Perfil y metas actualizados con éxito.', 'success')
                    return redirect(url_for('profile.settings'))

                except psycopg2.IntegrityError:
                    error = f"El nombre de usuario '{username}' ya está en uso."
                except ValueError:
                    error = "Algunos datos numéricos o de fecha son inválidos."
                except Exception as e:
                    error = f"Error al actualizar el perfil: {e}"
            
            if error:
                flash(error, 'error')
            
    except psycopg2.Error as e:
        flash(f'Error de base de datos al cargar el perfil: {e}', 'error')
        print(f"Database error in profile settings: {e}")
    except Exception as e:
        flash(f'Ocurrió un error inesperado: {e}', 'error')
        print(f"General error in profile settings: {e}")
    finally:
        if cur: cur.close()
        if conn: conn.close()
    
    return render_template('settings.html', 
                           user=user_data, 
                           daily_goals=daily_goals, 
                           total_potential_calories_from_exercises=total_potential_calories_from_exercises,
                           calories_squats_goal=calories_squats_goal,
                           calories_lunges_goal=calories_lunges_goal,
                           calories_pushups_goal=calories_pushups_goal,
                           calories_calf_raises_goal=calories_calf_raises_goal,
                           calories_plank_goal=calories_plank_goal,
                           calories_bicep_curls_goal=calories_bicep_curls_goal,
                           calories_bent_over_rows_goal=calories_bent_over_rows_goal,
                           calories_military_press_goal=calories_military_press_goal,
                           calories_tricep_extensions_goal=calories_tricep_extensions_goal,
                           calories_sit_ups_goal=calories_sit_ups_goal,
                           calories_reverse_crunches_goal=calories_reverse_crunches_goal,
                           calories_dumbbell_deadlifts_goal=calories_dumbbell_deadlifts_goal)