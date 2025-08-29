import os
import psycopg2
from werkzeug.security import generate_password_hash, check_password_hash

class Config:
    # Clave secreta para proteger sesiones de Flask y mensajes flash
    # ¡IMPORTANTE! Cambia esto por una clave secreta fuerte y única
    SECRET_KEY = os.environ.get('FLASK_SECRET_KEY', 'un_super_secreto_para_movealert_cambia_esto_ya')

    # Configuración de la base de datos PostgreSQL
    DB_NAME = os.environ.get('DB_NAME', 'movealert_db')
    DB_USER = os.environ.get('DB_USER', 'movealert_user')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'movealert') 
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')

# Función para establecer la conexión a la base de datos PostgreSQL
def get_db_connection():
    try:
        conn = psycopg2.connect(
            dbname=Config.DB_NAME,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            host=Config.DB_HOST,
            port=Config.DB_PORT
        )
        return conn
    except psycopg2.Error as e:
        print(f"Error al conectar a la base de datos: {e}")
        raise # Vuelve a lanzar la excepción para que la aplicación la capture

# Funciones de utilidad para la autenticación
def hash_password(password):
    return generate_password_hash(password)

def check_password_hash(hashed_password, password): 
    return check_password_hash(hashed_password, password)
