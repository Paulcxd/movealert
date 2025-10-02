#!/usr/bin/env python3
"""
Script para poblar la tabla daily_calorie_balance con datos históricos
"""

import psycopg2
import os
import sys
from datetime import datetime, timedelta
import logging

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('populate_daily_balances.log')
    ]
)
logger = logging.getLogger(__name__)

# Configuración de la base de datos
DB_CONFIG = {
    'dbname': os.environ.get('DB_NAME', 'movealert_db'),
    'user': os.environ.get('DB_USER', 'movealert_user'),
    'password': os.environ.get('DB_PASSWORD', 'movealert'),
    'host': os.environ.get('DB_HOST', 'localhost'),
    'port': os.environ.get('DB_PORT', '5432')
}

def get_db_connection():
    """Obtener conexión a la base de datos"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        logger.info("✅ Conexión a la base de datos establecida")
        return conn
    except Exception as e:
        logger.error(f"❌ Error conectando a la base de datos: {e}")
        sys.exit(1)

def get_first_exercise_date(user_id, cur):
    """Obtener la primera fecha con datos de ejercicios"""
    try:
        logger.info(f"🔍 Buscando primera fecha con datos para usuario {user_id}")
        
        cur.execute("""
            SELECT MIN(primera_fecha) as primera_fecha_total FROM (
                SELECT MIN(timestamp) as primera_fecha FROM squat_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM lunge_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM pushup_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM calf_raise_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM plank_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM bicep_curl_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM bent_over_row_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM military_press_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM tricep_extension_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM sit_up_entries WHERE user_id = %s
                UNION ALL SELECT MIN(timestamp) FROM reverse_crunch_entries WHERE user_id = %s
                UNION ALL SELECT MIN(created_at) FROM calorie_entries WHERE user_id = %s
            ) AS todas_fechas
        """, (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id))
        
        result = cur.fetchone()
        if result and result[0]:
            primera_fecha = result[0].date()
            logger.info(f"📅 Primera fecha encontrada: {primera_fecha}")
            return primera_fecha
        else:
            logger.warning("⚠️ No se encontraron datos históricos, usando fecha actual")
            return datetime.now().date()
            
    except Exception as e:
        logger.error(f"❌ Error obteniendo primera fecha: {e}")
        return datetime.now().date()

def get_user_bmr(user_id, cur):
    """Obtener el BMR del usuario"""
    try:
        cur.execute("SELECT bmr FROM user_profiles WHERE id = %s", (user_id,))
        result = cur.fetchone()
        if result and result[0]:
            bmr = float(result[0])
            logger.info(f"🔥 BMR del usuario: {bmr} kcal/día")
            return bmr
        else:
            logger.warning("⚠️ No se encontró BMR, usando valor por defecto 0")
            return 0.0
    except Exception as e:
        logger.error(f"❌ Error obteniendo BMR: {e}")
        return 0.0

def calculate_daily_balance(user_id, target_date, cur):
    """Calcular el balance calórico para un día específico"""
    try:
        # Calorías consumidas
        cur.execute("""
            SELECT COALESCE(SUM(calories), 0) 
            FROM calorie_entries 
            WHERE user_id = %s AND DATE(created_at) = %s
        """, (user_id, target_date))
        calories_consumed = cur.fetchone()[0]

        # Calorías de ejercicio
        cur.execute("""
            SELECT COALESCE(SUM(calories_burned), 0.0)
            FROM (
                SELECT calories_burned FROM squat_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM lunge_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM pushup_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM calf_raise_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM plank_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM bicep_curl_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM bent_over_row_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM military_press_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM tricep_extension_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM sit_up_entries WHERE user_id = %s AND DATE(timestamp) = %s
                UNION ALL SELECT calories_burned FROM reverse_crunch_entries WHERE user_id = %s AND DATE(timestamp) = %s
            ) AS all_exercises
        """, (user_id, target_date, user_id, target_date, user_id, target_date, user_id, target_date, 
              user_id, target_date, user_id, target_date, user_id, target_date, user_id, target_date,
              user_id, target_date, user_id, target_date, user_id, target_date))
        
        calories_exercise = float(cur.fetchone()[0])

        return calories_consumed, calories_exercise
        
    except Exception as e:
        logger.error(f"❌ Error calculando balance para {target_date}: {e}")
        return 0, 0.0

def populate_daily_calorie_balance(user_id):
    """Poblar la tabla daily_calorie_balance con datos históricos"""
    conn = get_db_connection()
    cur = None
    processed_days = 0
    errors = 0
    
    try:
        cur = conn.cursor()
        
        # Verificar si el usuario existe
        cur.execute("SELECT id FROM user_profiles WHERE id = %s", (user_id,))
        if not cur.fetchone():
            logger.error(f"❌ El usuario {user_id} no existe")
            return False

        # Obtener BMR del usuario
        user_bmr = get_user_bmr(user_id, cur)
        
        # Obtener primera fecha con datos
        primera_fecha = get_first_exercise_date(user_id, cur)
        hoy = datetime.now().date()
        
        logger.info(f"🚀 Iniciando proceso desde {primera_fecha} hasta {hoy}")
        
        # Procesar cada día
        current_date = primera_fecha
        total_days = (hoy - primera_fecha).days + 1
        
        logger.info(f"📊 Total de días a procesar: {total_days}")
        
        while current_date <= hoy:
            try:
                # Verificar si ya existe registro para esta fecha
                cur.execute("SELECT id FROM daily_calorie_balance WHERE user_id = %s AND date = %s", 
                           (user_id, current_date))
                existe = cur.fetchone()
                
                if not existe:
                    # Calcular balance para este día
                    calories_consumed, calories_exercise = calculate_daily_balance(user_id, current_date, cur)
                    
                    # Calcular totales
                    total_calories_out = round(calories_exercise + user_bmr, 2)
                    net_calories = round(calories_consumed - total_calories_out, 2)
                    
                    # Insertar en la base de datos
                    cur.execute("""
                        INSERT INTO daily_calorie_balance 
                        (user_id, date, calories_consumed, calories_exercise, bmr_daily, total_calories_out, net_calories)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (user_id, current_date, calories_consumed, calories_exercise, 
                          user_bmr, total_calories_out, net_calories))
                    
                    processed_days += 1
                    
                    # Log cada 10 días procesados
                    if processed_days % 10 == 0:
                        logger.info(f"📈 Procesados {processed_days} días...")
                
                current_date += timedelta(days=1)
                
            except Exception as e:
                errors += 1
                logger.error(f"❌ Error procesando día {current_date}: {e}")
                current_date += timedelta(days=1)  # Continuar con el siguiente día
        
        # Confirmar cambios
        conn.commit()
        
        # Verificar resultados
        cur.execute("SELECT COUNT(*) FROM daily_calorie_balance WHERE user_id = %s", (user_id,))
        total_registros = cur.fetchone()[0]
        
        logger.info(f"✅ Proceso completado:")
        logger.info(f"   - Días procesados: {processed_days}")
        logger.info(f"   - Errores: {errors}")
        logger.info(f"   - Total registros en tabla: {total_registros}")
        
        # Mostrar últimos 5 registros
        if total_registros > 0:
            cur.execute("""
                SELECT date, calories_consumed, calories_exercise, bmr_daily, total_calories_out, net_calories 
                FROM daily_calorie_balance WHERE user_id = %s 
                ORDER BY date DESC LIMIT 5
            """, (user_id,))
            
            logger.info("📋 Últimos 5 registros:")
            for row in cur.fetchall():
                logger.info(f"   {row[0]}: Consumidas={row[1]}, Ejercicio={row[2]}, BMR={row[3]}, Total={row[4]}, Neto={row[5]}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error general en el proceso: {e}")
        if conn:
            conn.rollback()
        return False
        
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
        logger.info("🔚 Conexión a la base de datos cerrada")

def main():
    """Función principal"""
    logger.info("🎯 INICIANDO SCRIPT DE POBLACIÓN DE BALANCES DIARIOS")
    
    # Obtener user_id desde argumentos o usar 1 por defecto
    if len(sys.argv) > 1:
        try:
            user_id = int(sys.argv[1])
        except ValueError:
            logger.error("❌ El user_id debe ser un número entero")
            sys.exit(1)
    else:
        user_id = 1
        logger.info(f"ℹ️  No se especificó user_id, usando {user_id} por defecto")
    
    logger.info(f"👤 Procesando usuario: {user_id}")
    
    # Ejecutar el proceso
    success = populate_daily_calorie_balance(user_id)
    
    if success:
        logger.info("🎉 Script ejecutado exitosamente")
        sys.exit(0)
    else:
        logger.error("💥 Script terminó con errores")
        sys.exit(1)

if __name__ == "__main__":
    main()