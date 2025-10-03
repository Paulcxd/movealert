from flask import Blueprint, render_template, request, jsonify, g, flash, redirect, url_for
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta

nutrition_bp = Blueprint('nutrition', __name__, template_folder='../templates/nutrition')

@nutrition_bp.route('/nutrition')
@login_required
def calorie_tracker():
    """Página principal del tracker de calorías"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Obtener las últimas 20 comidas registradas
        cur.execute("""
            SELECT id, food_name, calories, start_eating, end_eating, created_at
            FROM calorie_entries 
            WHERE user_id = %s 
            ORDER BY start_eating DESC 
            LIMIT 20
        """, (g.user['id'],))
        
        meals = cur.fetchall()
        
        # Formatear las comidas para la template
        formatted_meals = []
        for meal in meals:
            formatted_meals.append({
                'id': meal[0],
                'food_name': meal[1],
                'calories': meal[2],
                'start_eating': meal[3].strftime('%Y-%m-%dT%H:%M') if meal[3] else '',
                'end_eating': meal[4].strftime('%Y-%m-%dT%H:%M') if meal[4] else '',
                'created_at': meal[5].strftime('%d/%m/%Y %H:%M')
            })
        
        # Obtener estadísticas del día actual
        today = datetime.now().date()
        cur.execute("""
            SELECT COALESCE(SUM(calories), 0) 
            FROM calorie_entries 
            WHERE user_id = %s AND DATE(start_eating) = %s
        """, (g.user['id'], today))
        
        today_calories = cur.fetchone()[0]
        
        return render_template('nutrition.html',
                             meals=formatted_meals,
                             today_calories=today_calories,
                             today=today.strftime('%Y-%m-%d'))
        
    except Exception as e:
        flash(f'Error al cargar los datos: {str(e)}', 'error')
        return render_template('nutrition.html', meals=[], today_calories=0, today=datetime.now().date().strftime('%Y-%m-%d'))
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/nutrition/add_meal', methods=['POST'])
@login_required
def add_meal():
    """Agregar una nueva comida"""
    try:
        data = request.get_json()
        food_name = data.get('food_name', '').strip()
        calories = int(data.get('calories', 0))
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        if calories <= 0:
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # Convertir fechas
        start_dt = datetime.fromisoformat(start_eating) if start_eating else datetime.now()
        end_dt = datetime.fromisoformat(end_eating) if end_eating else start_dt + timedelta(hours=1)
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            INSERT INTO calorie_entries (user_id, food_name, calories, start_eating, end_eating)
            VALUES (%s, %s, %s, %s, %s)
        """, (g.user['id'], food_name, calories, start_dt, end_dt))
        
        conn.commit()
        
        # Obtener el ID del nuevo registro
        cur.execute("SELECT LASTVAL()")
        meal_id = cur.fetchone()[0]
        
        return jsonify({
            'success': True, 
            'message': 'Comida registrada exitosamente',
            'meal': {
                'id': meal_id,
                'food_name': food_name,
                'calories': calories,
                'start_eating': start_dt.strftime('%Y-%m-%dT%H:%M'),
                'end_eating': end_dt.strftime('%Y-%m-%dT%H:%M'),
                'created_at': datetime.now().strftime('%d/%m/%Y %H:%M')
            }
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al registrar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/nutrition/update_meal/<int:meal_id>', methods=['POST'])
@login_required
def update_meal(meal_id):
    """Actualizar una comida existente"""
    conn = get_db_connection()
    try:
        data = request.get_json()
        food_name = data.get('food_name', '').strip()
        calories = int(data.get('calories', 0))
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        if calories <= 0:
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # Verificar que la comida pertenezca al usuario
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result or result[0] != g.user['id']:
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        # Convertir fechas
        start_dt = datetime.fromisoformat(start_eating) if start_eating else datetime.now()
        end_dt = datetime.fromisoformat(end_eating) if end_eating else start_dt + timedelta(hours=1)
        
        # Actualizar la comida
        cur.execute("""
            UPDATE calorie_entries 
            SET food_name = %s, calories = %s, start_eating = %s, end_eating = %s
            WHERE id = %s AND user_id = %s
        """, (food_name, calories, start_dt, end_dt, meal_id, g.user['id']))
        
        conn.commit()
        
        return jsonify({
            'success': True, 
            'message': 'Comida actualizada exitosamente',
            'meal': {
                'id': meal_id,
                'food_name': food_name,
                'calories': calories,
                'start_eating': start_dt.strftime('%Y-%m-%dT%H:%M'),
                'end_eating': end_dt.strftime('%Y-%m-%dT%H:%M')
            }
        })
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al actualizar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/nutrition/delete_meal/<int:meal_id>', methods=['POST'])
@login_required
def delete_meal(meal_id):
    """Eliminar una comida"""
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result or result[0] != g.user['id']:
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        # Eliminar la comida
        cur.execute("DELETE FROM calorie_entries WHERE id = %s AND user_id = %s", (meal_id, g.user['id']))
        conn.commit()
        
        return jsonify({'success': True, 'message': 'Comida eliminada exitosamente'})
        
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al eliminar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()