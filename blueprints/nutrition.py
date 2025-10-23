from flask import Blueprint, render_template, request, jsonify, g, flash, redirect, url_for
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta, timezone
import pytz
from blueprints.calorie_calculations import update_today_balance
import logging

# Configurar logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

nutrition_bp = Blueprint('nutrition', __name__, template_folder='../templates/nutrition')

# Definir la zona horaria de Ecuador
ECUADOR_TIMEZONE = pytz.timezone('America/Guayaquil') 

@nutrition_bp.route('/')
@login_required
def calorie_tracker():
    """Página principal del tracker de calorías"""
    logger.info("🍽️ Cargando página de nutrición...")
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
        logger.info(f"📊 Comidas encontradas: {len(meals)}")
        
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
        logger.info(f"🔥 Calorías de hoy: {today_calories}")
        
        return render_template('nutrition.html',
                             meals=formatted_meals,
                             today_calories=today_calories,
                             today=today.strftime('%Y-%m-%d'))
        
    except Exception as e:
        logger.error(f"❌ ERROR al cargar datos: {str(e)}")
        flash(f'Error al cargar los datos: {str(e)}', 'error')
        return render_template('nutrition.html', meals=[], today_calories=0, today=datetime.now().date().strftime('%Y-%m-%d'))
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/add_meal', methods=['POST'])
@login_required
def add_meal():
    """Agregar una nueva comida"""
    logger.info("➕ Iniciando agregar comida...")
    conn = None
    try:
        data = request.get_json()
        logger.info(f"📨 Datos recibidos: {data}")
        
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            logger.error("❌ Nombre de comida vacío")
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
        except (ValueError, TypeError):
            logger.error(f"❌ Calorías inválidas: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        if calories <= 0:
            logger.error(f"❌ Calorías <= 0: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # CORRECCIÓN: Usar hora de Ecuador en lugar de UTC
        now_ecuador = datetime.now(ECUADOR_TIMEZONE)
        one_hour_later = now_ecuador + timedelta(hours=1)
        
        if start_eating:
            try:
                # CORRECCIÓN: Convertir a zona horaria de Ecuador
                start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
                start_dt = start_dt.astimezone(ECUADOR_TIMEZONE)
                logger.info(f"📅 Start eating (Ecuador): {start_dt}")
            except ValueError as e:
                logger.error(f"❌ Error parseando start_eating: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de inicio inválido'})
        else:
            start_dt = now_ecuador
            logger.info(f"📅 Start eating por defecto (Ecuador): {start_dt}")
        
        if end_eating:
            try:
                # CORRECCIÓN: Convertir a zona horaria de Ecuador
                end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
                end_dt = end_dt.astimezone(ECUADOR_TIMEZONE)
                logger.info(f"📅 End eating (Ecuador): {end_dt}")
            except ValueError as e:
                logger.error(f"❌ Error parseando end_eating: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de fin inválido'})
        else:
            end_dt = one_hour_later
            logger.info(f"📅 End eating por defecto (Ecuador): {end_dt}")
        
        # Verificar que end_eating sea después de start_eating
        if end_dt <= start_dt:
            logger.warning(f"⚠️ End eating ({end_dt}) no es después de start eating ({start_dt})")
            end_dt = start_dt + timedelta(hours=1)
            logger.info(f"📅 End eating ajustado: {end_dt}")
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        logger.info(f"💾 Insertando en BD: user_id={g.user['id']}, food_name={food_name}, calories={calories}, start_eating={start_dt}, end_eating={end_dt}")
        
        # CORRECCIÓN: Las fechas ya están en hora de Ecuador, se guardan correctamente
        cur.execute("""
            INSERT INTO calorie_entries (user_id, food_name, calories, start_eating, end_eating)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, created_at
        """, (g.user['id'], food_name, calories, start_dt, end_dt))
        
        # Obtener el ID y created_at inmediatamente después del INSERT
        result = cur.fetchone()
        meal_id = result[0]
        created_at = result[1]
        
        # Hacer commit EXPLÍCITO
        conn.commit()
        logger.info(f"✅ Commit realizado exitosamente - Comida ID: {meal_id}")
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            logger.info("✅ Balance actualizado después de agregar comida")
        
        logger.info(f"✅ Comida registrada exitosamente - ID: {meal_id}")
        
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
        logger.error(f"❌ ERROR de PostgreSQL en add_meal: {str(e)}")
        logger.error(f"❌ Código de error: {e.pgcode}, Mensaje: {e.pgerror}")
        if conn:
            conn.rollback()
            logger.info("🔄 Rollback realizado debido a error")
        return jsonify({'success': False, 'message': f'Error de base de datos al registrar la comida: {str(e)}'})
    except Exception as e:
        logger.error(f"❌ ERROR general en add_meal: {str(e)}")
        logger.error(f"❌ Tipo de error: {type(e).__name__}")
        if conn:
            conn.rollback()
            logger.info("🔄 Rollback realizado debido a error")
        return jsonify({'success': False, 'message': f'Error al registrar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()
            logger.info("🔒 Conexión a BD cerrada")

@nutrition_bp.route('/update_meal/<int:meal_id>', methods=['POST'])
@login_required
def update_meal(meal_id):
    """Actualizar una comida existente"""
    logger.info(f"✏️ Iniciando actualización de comida ID: {meal_id}")
    conn = None
    try:
        data = request.get_json()
        logger.info(f"📨 Datos recibidos para actualizar: {data}")
        
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            logger.error("❌ Nombre de comida vacío en actualización")
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
        except (ValueError, TypeError):
            logger.error(f"❌ Calorías inválidas en actualización: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        if calories <= 0:
            logger.error(f"❌ Calorías <= 0 en actualización: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # CORRECCIÓN: Usar hora de Ecuador
        if start_eating:
            try:
                start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
                start_dt = start_dt.astimezone(ECUADOR_TIMEZONE)
                logger.info(f"📅 Start eating (Ecuador - update): {start_dt}")
            except ValueError as e:
                logger.error(f"❌ Error parseando start_eating en update: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de inicio inválido'})
        else:
            start_dt = datetime.now(ECUADOR_TIMEZONE)
            logger.info(f"📅 Start eating por defecto (Ecuador - update): {start_dt}")
        
        if end_eating:
            try:
                end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
                end_dt = end_dt.astimezone(ECUADOR_TIMEZONE)
                logger.info(f"📅 End eating (Ecuador - update): {end_dt}")
            except ValueError as e:
                logger.error(f"❌ Error parseando end_eating en update: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de fin inválido'})
        else:
            end_dt = start_dt + timedelta(hours=1)
            logger.info(f"📅 End eating por defecto (Ecuador - update): {end_dt}")
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result:
            logger.error(f"❌ Comida no encontrada: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        if result[0] != g.user['id']:
            logger.error(f"❌ Comida no pertenece al usuario: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        logger.info(f"💾 Actualizando comida: {food_name}, {calories}, {start_dt}, {end_dt}")
        
        # Actualizar la comida
        cur.execute("""
            UPDATE calorie_entries 
            SET food_name = %s, calories = %s, start_eating = %s, end_eating = %s
            WHERE id = %s AND user_id = %s
        """, (food_name, calories, start_dt, end_dt, meal_id, g.user['id']))
        
        conn.commit()
        logger.info("✅ Commit de actualización realizado")
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            logger.info("✅ Balance actualizado después de actualizar comida")
        
        logger.info(f"✅ Comida actualizada exitosamente - ID: {meal_id}")
        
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
        logger.error(f"❌ ERROR en update_meal: {str(e)}")
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al actualizar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/delete_meal/<int:meal_id>', methods=['POST'])
@login_required
def delete_meal(meal_id):
    """Eliminar una comida"""
    logger.info(f"🗑️ Iniciando eliminación de comida ID: {meal_id}")
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result:
            logger.error(f"❌ Comida no encontrada para eliminar: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        if result[0] != g.user['id']:
            logger.error(f"❌ Comida no pertenece al usuario para eliminar: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        logger.info(f"💾 Eliminando comida ID: {meal_id}")
        
        # Eliminar la comida
        cur.execute("DELETE FROM calorie_entries WHERE id = %s AND user_id = %s", (meal_id, g.user['id']))
        conn.commit()
        logger.info("✅ Commit de eliminación realizado")
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            logger.info("✅ Balance actualizado después de eliminar comida")
        
        logger.info(f"✅ Comida eliminada exitosamente - ID: {meal_id}")
        
        return jsonify({'success': True, 'message': 'Comida eliminada exitosamente'})
        
    except Exception as e:
        logger.error(f"❌ ERROR en delete_meal: {str(e)}")
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al eliminar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()