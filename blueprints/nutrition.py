from flask import Blueprint, render_template, request, jsonify, g, flash, redirect, url_for
from blueprints.auth import login_required
from config import get_db_connection
import psycopg2
from datetime import datetime, timedelta
from blueprints.calorie_calculations import update_today_balance

nutrition_bp = Blueprint('nutrition', __name__, template_folder='../templates/nutrition')

@nutrition_bp.route('/nutrition')
@login_required
def calorie_tracker():
    """Página principal del tracker de calorías"""
    print("🍽️ Cargando página de nutrición...")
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
        print(f"📊 Comidas encontradas: {len(meals)}")
        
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
        print(f"🔥 Calorías de hoy: {today_calories}")
        
        return render_template('nutrition.html',
                             meals=formatted_meals,
                             today_calories=today_calories,
                             today=today.strftime('%Y-%m-%d'))
        
    except Exception as e:
        print(f"❌ ERROR al cargar datos: {str(e)}")
        flash(f'Error al cargar los datos: {str(e)}', 'error')
        return render_template('nutrition.html', meals=[], today_calories=0, today=datetime.now().date().strftime('%Y-%m-%d'))
    finally:
        if conn:
            conn.close()

@nutrition_bp.route('/nutrition/add_meal', methods=['POST'])
@login_required
def add_meal():
    """Agregar una nueva comida"""
    print("➕ Iniciando agregar comida...")
    conn = None
    try:
        data = request.get_json()
        print(f"📨 Datos recibidos: {data}")
        
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            print("❌ Nombre de comida vacío")
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
        except (ValueError, TypeError):
            print(f"❌ Calorías inválidas: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        if calories <= 0:
            print(f"❌ Calorías <= 0: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # Manejar fechas - Si no vienen, usar valores por defecto
        now = datetime.now()
        one_hour_later = now + timedelta(hours=1)
        
        if start_eating:
            try:
                start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
                print(f"📅 Start eating proporcionado: {start_dt}")
            except ValueError as e:
                print(f"❌ Error parseando start_eating: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de inicio inválido'})
        else:
            start_dt = now
            print(f"📅 Start eating por defecto: {start_dt}")
        
        if end_eating:
            try:
                end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
                print(f"📅 End eating proporcionado: {end_dt}")
            except ValueError as e:
                print(f"❌ Error parseando end_eating: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de fin inválido'})
        else:
            end_dt = one_hour_later
            print(f"📅 End eating por defecto: {end_dt}")
        
        # Verificar que end_eating sea después de start_eating
        if end_dt <= start_dt:
            print(f"⚠️ End eating ({end_dt}) no es después de start eating ({start_dt})")
            end_dt = start_dt + timedelta(hours=1)
            print(f"📅 End eating ajustado: {end_dt}")
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        print(f"💾 Insertando en BD: {food_name}, {calories}, {start_dt}, {end_dt}")
        
        # CORRECCIÓN: Usar RETURNING id en el mismo INSERT
        cur.execute("""
            INSERT INTO calorie_entries (user_id, food_name, calories, start_eating, end_eating)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
        """, (g.user['id'], food_name, calories, start_dt, end_dt))
        
        # Obtener el ID inmediatamente después del INSERT
        meal_id = cur.fetchone()[0]
        
        # Hacer commit
        conn.commit()
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            print("✅ Balance actualizado después de agregar comida")
        
        print(f"✅ Comida registrada exitosamente - ID: {meal_id}")
        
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
        print(f"❌ ERROR en add_meal: {str(e)}")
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
    print(f"✏️ Iniciando actualización de comida ID: {meal_id}")
    conn = None
    try:
        data = request.get_json()
        print(f"📨 Datos recibidos para actualizar: {data}")
        
        food_name = data.get('food_name', '').strip()
        calories = data.get('calories', '0')
        start_eating = data.get('start_eating')
        end_eating = data.get('end_eating')
        
        # Validaciones
        if not food_name:
            print("❌ Nombre de comida vacío en actualización")
            return jsonify({'success': False, 'message': 'El nombre de la comida es requerido'})
        
        try:
            calories = int(calories)
        except (ValueError, TypeError):
            print(f"❌ Calorías inválidas en actualización: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser un número válido'})
        
        if calories <= 0:
            print(f"❌ Calorías <= 0 en actualización: {calories}")
            return jsonify({'success': False, 'message': 'Las calorías deben ser mayores a 0'})
        
        # Manejar fechas
        if start_eating:
            try:
                start_dt = datetime.fromisoformat(start_eating.replace('Z', '+00:00'))
                print(f"📅 Start eating (update): {start_dt}")
            except ValueError as e:
                print(f"❌ Error parseando start_eating en update: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de inicio inválido'})
        else:
            start_dt = datetime.now()
            print(f"📅 Start eating por defecto (update): {start_dt}")
        
        if end_eating:
            try:
                end_dt = datetime.fromisoformat(end_eating.replace('Z', '+00:00'))
                print(f"📅 End eating (update): {end_dt}")
            except ValueError as e:
                print(f"❌ Error parseando end_eating en update: {e}")
                return jsonify({'success': False, 'message': 'Formato de fecha de fin inválido'})
        else:
            end_dt = start_dt + timedelta(hours=1)
            print(f"📅 End eating por defecto (update): {end_dt}")
        
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result:
            print(f"❌ Comida no encontrada: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        if result[0] != g.user['id']:
            print(f"❌ Comida no pertenece al usuario: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        print(f"💾 Actualizando comida: {food_name}, {calories}, {start_dt}, {end_dt}")
        
        # Actualizar la comida
        cur.execute("""
            UPDATE calorie_entries 
            SET food_name = %s, calories = %s, start_eating = %s, end_eating = %s
            WHERE id = %s AND user_id = %s
        """, (food_name, calories, start_dt, end_dt, meal_id, g.user['id']))
        
        conn.commit()
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            print("✅ Balance actualizado después de actualizar comida")
        
        print(f"✅ Comida actualizada exitosamente - ID: {meal_id}")
        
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
        print(f"❌ ERROR en update_meal: {str(e)}")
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
    print(f"🗑️ Iniciando eliminación de comida ID: {meal_id}")
    conn = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Verificar que la comida pertenezca al usuario
        cur.execute("SELECT user_id FROM calorie_entries WHERE id = %s", (meal_id,))
        result = cur.fetchone()
        
        if not result:
            print(f"❌ Comida no encontrada para eliminar: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        if result[0] != g.user['id']:
            print(f"❌ Comida no pertenece al usuario para eliminar: {meal_id}")
            return jsonify({'success': False, 'message': 'Comida no encontrada'})
        
        print(f"💾 Eliminando comida ID: {meal_id}")
        
        # Eliminar la comida
        cur.execute("DELETE FROM calorie_entries WHERE id = %s AND user_id = %s", (meal_id, g.user['id']))
        conn.commit()
        
        # Actualizar balance de calorías del día
        if update_today_balance(g.user['id']):
            print("✅ Balance actualizado después de eliminar comida")
        
        print(f"✅ Comida eliminada exitosamente - ID: {meal_id}")
        
        return jsonify({'success': True, 'message': 'Comida eliminada exitosamente'})
        
    except Exception as e:
        print(f"❌ ERROR en delete_meal: {str(e)}")
        if conn:
            conn.rollback()
        return jsonify({'success': False, 'message': f'Error al eliminar la comida: {str(e)}'})
    finally:
        if conn:
            conn.close()