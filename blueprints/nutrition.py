from flask import Blueprint, render_template, request, jsonify, g, flash, redirect, url_for
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
import pytz
from blueprints.calorie_calculations import update_today_balance
import logging

# Configurar logging - Solo nivel INFO para evitar logs excesivos
logger = logging.getLogger(__name__)

# Blueprint para rutas de nutrición
nutrition_bp = Blueprint('nutrition', __name__, template_folder='../templates/nutrition')

# Zona horaria de Ecuador (UTC-5)
ECUADOR_TIMEZONE = pytz.timezone('America/Guayaquil')

@nutrition_bp.route('/')
@login_required
def calorie_tracker():
    """
    Página principal del tracker de calorías
    Muestra las comidas recientes y las calorías del día actual
    """
    logger.info("Cargando página de nutrición para usuario %s", g.user['id'])
    conn = get_db_connection()
    try:
        cur = conn.cursor()
        
        # Obtener las últimas 20 comidas del usuario
        cur.execute("""
            SELECT id, food_name, calories, start_eating, end_eating, created_at
            FROM calorie_entries 
            WHERE user_id = %s 
            ORDER BY start_eating DESC 
            LIMIT 20
        """, (g.user['id'],))
        
        meals = cur.fetchall()
        logger.info("Encontradas %d comidas para el usuario", len(meals))
        
        # Formatear comidas para la template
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
        
        # Calcular calorías consumidas hoy
        today = datetime.now().date()
        cur.execute("""
            SELECT COALESCE(SUM(calories), 0) 
            FROM calorie_entries 
            WHERE user_id = %s AND DATE(start_eating) = %s
        """, (g.user['id'], today))
        
        today_calories = cur.fetchone()[0]
        logger.info("Calorías de hoy: %d", today_calories)
        
        return render_template('nutrition.html',
                             meals=formatted_meals,
                             today_calories=today_calories,
                             today=today.strftime('%Y-%m-%d'))
        
    except Exception as e:
        logger.error("Error al cargar datos de nutrición: %s", str(e))
        flash('Error al cargar los datos de nutrición', 'error')
        return render_template('nutrition.html', meals=[], today_calories=0, 
                             today=datetime.now().date().strftime('%Y-%m-%d'))
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/add_meal', methods=['POST'])
@login_required
def add_meal():
    """
    Agregar una nueva comida a la base de datos
    Maneja validaciones, conversión de timezone y inserción en BD
    """
    logger.info("Agregando nueva comida para usuario %s", g.user['id'])
    conn = None
    try:
        data = request.get_json()
        
        # Extraer y validar datos
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones básicas
        if not food_name:
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
            if calories <= 0:
                return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        # Procesar fechas con timezone de Ecuador
        now_ecuador = datetime.now(ECUADOR_TIMEZONE)
        
        # Convertir start_eating a timezone Ecuador
        if start_eating:
            start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
            start_dt = start_dt.astimezone(ECUADOR_TIMEZONE)
        else:
            start_dt = now_ecuador
        
        # Convertir end_eating a timezone Ecuador
        if end_eating:
            end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
            end_dt = end_dt.astimezone(ECUADOR_TIMEZONE)
        else:
            end_dt = start_dt + timedelta(hours=1)
        
        # Validar que end_eating sea después de start_eating
        if end_dt <= start_dt:
            end_dt = start_dt + timedelta(hours=1)
        
        # Insertar en base de datos
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            INSERT INTO calorie_entries (user_id, food_name, calories, start_eating, end_eating)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, created_at
        """, (g.user['id'], food_name, calories, start_dt, end_dt))
        
        result = cur.fetchone()
        meal_id = result[0]
        created_at = result[1]
        
        conn.commit()
        logger.info("Comida agregada exitosamente - ID: %d", meal_id)
        
        # Actualizar balance de calorías del día
        update_today_balance(g.user['id'])
        
        return jsonify({
            'success': True, 
            'message': 'Comida registrada exitosamente',
            'meal': {
                'id': meal_id,
                'food_name': food_name,
                'calories': calories,
                'start_eating': start_dt.strftime('%Y-%m-%dT%H:%M'),
                'end_eating': end_dt.strftime('%Y-%m-%dT%H:%M'),
                'created_at': created_at.strftime('%d/%m/%Y %H:%M')
            }
        })
        
    except psycopg2.Error as e:
        logger.error("Error de PostgreSQL al agregar comida: %s", str(e))
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': 'Error de base de datos al registrar la comida'})
    except Exception as e:
        logger.error("Error general al agregar comida: %s", str(e))
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': 'Error al registrar la comida'})
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/update_meal/<int:meal_id>', methods=['POST'])
@login_required
def update_meal(meal_id):
    """
    Actualizar una comida existente
    Valida permisos y actualiza los datos en BD
    """
    logger.info("Actualizando comida ID %d para usuario %s", meal_id, g.user['id'])
    conn = None
    try:
        data = request.get_json()
        
        # Extraer y validar datos
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        if not food_name:
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
            if calories <= 0:
                return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        # Procesar fechas con timezone de Ecuador
        if start_eating:
            start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
            start_dt = start_dt.astimezone(ECUADOR_TIMEZONE)
        else:
            start_dt = datetime.now(ECUADOR_TIMEZONE)
        
        if end_eating:
            end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
            end_dt = end_dt.astimezone(ECUADOR_TIMEZONE)
        else:
            end_dt = start_dt + timedelta(hours=1)
        
        # Verificar permisos y existencia de la comida
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result or result[0] != g.user['id']:
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        # Actualizar la comida
        cur.execute("""
            UPDATE calorie_entries 
            SET food_name = %s, calories = %s, start_eating = %s, end_eating = %s
            WHERE id = %s AND user_id = %s
        """, (food_name, calories, start_dt, end_dt, meal_id, g.user['id']))
        
        conn.commit()
        logger.info("Comida actualizada exitosamente - ID: %d", meal_id)
        
        # Actualizar balance de calorías
        update_today_balance(g.user['id'])
        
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
        logger.error("Error al actualizar comida ID %d: %s", meal_id, str(e))
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': 'Error al actualizar la comida'})
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/delete_meal/<int:meal_id>', methods=['POST'])
@login_required
def delete_meal(meal_id):
    """
    Eliminar una comida específica
    Valida permisos antes de eliminar
    """
    logger.info("Eliminando comida ID %d para usuario %s", meal_id, g.user['id'])
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result or result[0] != g.user['id']:
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        # Eliminar la comida
        cur.execute("DELETE FROM calorie_entries WHERE id = %s AND user_id = %s", 
                   (meal_id, g.user['id']))
        conn.commit()
        
        logger.info("Comida eliminada exitosamente - ID: %d", meal_id)
        
        # Actualizar balance de calorías
        update_today_balance(g.user['id'])
        
        return jsonify({'success': True, 'message': 'Comida eliminada exitosamente'})
        
    except Exception as e:
        logger.error("Error al eliminar comida ID %d: %s", meal_id, str(e))
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': 'Error al eliminar la comida'})
    finally:
        if conn:
            conn.close()