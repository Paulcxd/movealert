from flask import Blueprint, render_template, redirect, url_for, request, flash, g
from blueprints.auth import login_required
from config import get_db_connection, hash_password, verify_password
import psycopg2
from datetime import datetime
# Importar la función de cálculo de calorías y factores de tiempo desde el blueprint de ejercicios
from blueprints.exercises import calculate_calories, EXERCISE_TIME_FACTORS 
from .bmr_calculator import calculate_bmr, calculate_age

profile_bp = Blueprint('profile', __name__, template_folder='../templates/profile')

# Definir metas diarias por defecto si el usuario no tiene ninguna configurada
DEFAULT_DAILY_GOALS = {
    'goal_calories_burned': 300, # Kcal
    'goal_total_squats': 50,
    'goal_total_lunges': 40,
    'goal_total_pushups': 30,
    'goal_total_calf_raises': 60,
    'goal_total_plank_duration': 120 # segundos (2 minutos)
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
    
    # Nuevas variables para calorías individuales por meta de ejercicio
    calories_squats_goal = 0.0
    calories_lunges_goal = 0.0
    calories_pushups_goal = 0.0
    calories_calf_raises_goal = 0.0
    calories_plank_goal = 0.0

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
        
        # --- Cargar metas diarias del usuario ---
        cur.execute(
            "SELECT goal_calories_burned, goal_total_squats, goal_total_lunges, goal_total_pushups, goal_total_calf_raises, goal_total_plank_duration FROM user_goals WHERE user_id = %s",
            (user_id,)
        )
        user_goals_data = cur.fetchone()

        if user_goals_data:
            daily_goals = {
                'goal_calories_burned': user_goals_data[0],
                'goal_total_squats': user_goals_data[1],
                'goal_total_lunges': user_goals_data[2],
                'goal_total_pushups': user_goals_data[3],
                'goal_total_calf_raises': user_goals_data[4],
                'goal_total_plank_duration': user_goals_data[5]
            }
        else:
            # Si el usuario no tiene metas, insertarlas con los valores por defecto
            cur.execute(
                "INSERT INTO user_goals (user_id, goal_calories_burned, goal_total_squats, goal_total_lunges, goal_total_pushups, goal_total_calf_raises, goal_total_plank_duration) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (user_id, daily_goals['goal_calories_burned'], daily_goals['goal_total_squats'], daily_goals['goal_total_lunges'], daily_goals['goal_total_pushups'], daily_goals['goal_total_calf_raises'], daily_goals['goal_total_plank_duration'])
            )
            conn.commit()
        
        # --- Obtener todos los valores MET de la base de datos para el cálculo ---
        cur.execute("SELECT exercise_name, met_value FROM exercise_met_values;")
        met_values_raw = cur.fetchall()
        met_values = {name: float(value) for name, value in met_values_raw}

        # --- Calcular calorías totales y individuales potenciales de las metas de EJERCICIOS ---
        calories_squats_goal = calculate_calories('Sentadillas', daily_goals['goal_total_squats'], user_weight_kg, met_values)
        calories_lunges_goal = calculate_calories('Zancadas', daily_goals['goal_total_lunges'], user_weight_kg, met_values)
        calories_pushups_goal = calculate_calories('Flexiones de brazos', daily_goals['goal_total_pushups'], user_weight_kg, met_values)
        calories_calf_raises_goal = calculate_calories('Elevación de talones', daily_goals['goal_total_calf_raises'], user_weight_kg, met_values)
        calories_plank_goal = calculate_calories('Plancha', daily_goals['goal_total_plank_duration'], user_weight_kg, met_values)
        
        total_potential_calories_from_exercises = round(
            calories_squats_goal + 
            calories_lunges_goal + 
            calories_pushups_goal + 
            calories_calf_raises_goal + 
            calories_plank_goal, 2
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
                    daily_goals['goal_calories_burned'] = int(request.form.get('goal_calories_burned', DEFAULT_DAILY_GOALS['goal_calories_burned']))
                    daily_goals['goal_total_squats'] = int(request.form.get('goal_total_squats', DEFAULT_DAILY_GOALS['goal_total_squats']))
                    daily_goals['goal_total_lunges'] = int(request.form.get('goal_total_lunges', DEFAULT_DAILY_GOALS['goal_total_lunges']))
                    daily_goals['goal_total_pushups'] = int(request.form.get('goal_total_pushups', DEFAULT_DAILY_GOALS['goal_total_pushups']))
                    daily_goals['goal_total_calf_raises'] = int(request.form.get('goal_total_calf_raises', DEFAULT_DAILY_GOALS['goal_total_calf_raises']))
                    daily_goals['goal_total_plank_duration'] = int(request.form.get('goal_total_plank_duration', DEFAULT_DAILY_GOALS['goal_total_plank_duration']))

                    cur.execute(
                        "UPDATE user_goals SET goal_calories_burned = %s, goal_total_squats = %s, goal_total_lunges = %s, goal_total_pushups = %s, goal_total_calf_raises = %s, goal_total_plank_duration = %s WHERE user_id = %s",
                        (daily_goals['goal_calories_burned'], daily_goals['goal_total_squats'], daily_goals['goal_total_lunges'], daily_goals['goal_total_pushups'], daily_goals['goal_total_calf_raises'], daily_goals['goal_total_plank_duration'], user_id)
                    )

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
    
    # Asegurarse de que todas las variables se pasen a la plantilla
    return render_template('settings.html', 
                           user=user_data, 
                           daily_goals=daily_goals, 
                           total_potential_calories_from_exercises=total_potential_calories_from_exercises,
                           calories_squats_goal=calories_squats_goal,
                           calories_lunges_goal=calories_lunges_goal,
                           calories_pushups_goal=calories_pushups_goal,
                           calories_calf_raises_goal=calories_calf_raises_goal,
                           calories_plank_goal=calories_plank_goal)
