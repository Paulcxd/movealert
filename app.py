import os
from flask import Flask, render_template, request, redirect, url_for, flash
import psycopg2
from datetime import datetime, timezone

# Inicialización de la aplicación Flask
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'un_secreto_muy_seguro_y_largo_para_movealert')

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
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT
        )
        return conn
    except psycopg2.Error as e:
        print(f"Error al conectar a la base de datos: {e}")
        raise # Vuelve a lanzar la excepción

# Función auxiliar para formatear entradas de la base de datos
def format_entries(raw_entries):
    formatted = []
    for entry in raw_entries:
        entry_id, timestamp, count_or_duration = entry
        local_time = timestamp.astimezone(timezone.utc).astimezone(None)
        formatted.append({
            'id': entry_id,
            'date': local_time.strftime('%Y-%m-%d'),
            'time': local_time.strftime('%H:%M:%S'),
            'count_or_duration': count_or_duration
        })
    return formatted

# Ruta principal: muestra el historial de todos los ejercicios
@app.route('/', methods=('GET',))
def index():
    conn = None
    cur = None
    all_exercises_data = {}
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Obtener entradas para sentadillas
        cur.execute("SELECT id, timestamp, squats_count FROM squat_entries ORDER BY timestamp DESC")
        all_exercises_data['squats'] = format_entries(cur.fetchall())

        # Obtener entradas para zancadas
        cur.execute("SELECT id, timestamp, lunges_count FROM lunge_entries ORDER BY timestamp DESC")
        all_exercises_data['lunges'] = format_entries(cur.fetchall())

        # Obtener entradas para flexiones
        cur.execute("SELECT id, timestamp, pushups_count FROM pushup_entries ORDER BY timestamp DESC")
        all_exercises_data['pushups'] = format_entries(cur.fetchall())

        # Obtener entradas para elevación de talones
        cur.execute("SELECT id, timestamp, calf_raises_count FROM calf_raise_entries ORDER BY timestamp DESC")
        all_exercises_data['calf_raises'] = format_entries(cur.fetchall())

        # Obtener entradas para plancha
        cur.execute("SELECT id, timestamp, duration_seconds FROM plank_entries ORDER BY timestamp DESC")
        all_exercises_data['plank'] = format_entries(cur.fetchall())

        return render_template('index.html', exercises=all_exercises_data)

    except Exception as e:
        flash(f'Ocurrió un error al cargar la página: {e}', 'error')
        return render_template('index.html', exercises={}) # Retorna una página vacía en caso de error
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

# --- Rutas para agregar entradas ---

@app.route('/add_squats', methods=('POST',))
def add_squats():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        squats_input = request.form['squats_count']
        if not squats_input:
            flash('¡Debes ingresar la cantidad de sentadillas!', 'error')
        else:
            try:
                squats_count = int(squats_input)
                if squats_count <= 0:
                    flash('La cantidad de sentadillas debe ser un número positivo.', 'error')
                else:
                    cur.execute("INSERT INTO squat_entries (squats_count) VALUES (%s)", (squats_count,))
                    conn.commit()
                    flash(f'¡{squats_count} sentadillas registradas con éxito!', 'success')
            except ValueError:
                flash('Cantidad de sentadillas inválida. Por favor, ingresa un número.', 'error')
            except Exception as e:
                flash(f'Error al guardar sentadillas: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/add_lunges', methods=('POST',))
def add_lunges():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        lunges_input = request.form['lunges_count']
        if not lunges_input:
            flash('¡Debes ingresar la cantidad de zancadas!', 'error')
        else:
            try:
                lunges_count = int(lunges_input)
                if lunges_count <= 0:
                    flash('La cantidad de zancadas debe ser un número positivo.', 'error')
                else:
                    cur.execute("INSERT INTO lunge_entries (lunges_count) VALUES (%s)", (lunges_count,))
                    conn.commit()
                    flash(f'¡{lunges_count} zancadas registradas con éxito!', 'success')
            except ValueError:
                flash('Cantidad de zancadas inválida. Por favor, ingresa un número.', 'error')
            except Exception as e:
                flash(f'Error al guardar zancadas: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/add_pushups', methods=('POST',))
def add_pushups():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        pushups_input = request.form['pushups_count']
        if not pushups_input:
            flash('¡Debes ingresar la cantidad de flexiones!', 'error')
        else:
            try:
                pushups_count = int(pushups_input)
                if pushups_count <= 0:
                    flash('La cantidad de flexiones debe ser un número positivo.', 'error')
                else:
                    cur.execute("INSERT INTO pushup_entries (pushups_count) VALUES (%s)", (pushups_count,))
                    conn.commit()
                    flash(f'¡{pushups_count} flexiones registradas con éxito!', 'success')
            except ValueError:
                flash('Cantidad de flexiones inválida. Por favor, ingresa un número.', 'error')
            except Exception as e:
                flash(f'Error al guardar flexiones: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/add_calf_raises', methods=('POST',))
def add_calf_raises():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        calf_raises_input = request.form['calf_raises_count']
        if not calf_raises_input:
            flash('¡Debes ingresar la cantidad de elevaciones de talones!', 'error')
        else:
            try:
                calf_raises_count = int(calf_raises_input)
                if calf_raises_count <= 0:
                    flash('La cantidad de elevaciones de talones debe ser un número positivo.', 'error')
                else:
                    cur.execute("INSERT INTO calf_raise_entries (calf_raises_count) VALUES (%s)", (calf_raises_count,))
                    conn.commit()
                    flash(f'¡{calf_raises_count} elevaciones de talones registradas con éxito!', 'success')
            except ValueError:
                flash('Cantidad de elevaciones de talones inválida. Por favor, ingresa un número.', 'error')
            except Exception as e:
                flash(f'Error al guardar elevaciones de talones: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/add_plank', methods=('POST',))
def add_plank():
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        duration_input = request.form['duration_seconds']
        if not duration_input:
            flash('¡Debes ingresar la duración de la plancha en segundos!', 'error')
        else:
            try:
                duration_seconds = int(duration_input)
                if duration_seconds <= 0:
                    flash('La duración de la plancha debe ser un número positivo.', 'error')
                else:
                    cur.execute("INSERT INTO plank_entries (duration_seconds) VALUES (%s)", (duration_seconds,))
                    conn.commit()
                    flash(f'¡Plancha de {duration_seconds} segundos registrada con éxito!', 'success')
            except ValueError:
                flash('Duración de la plancha inválida. Por favor, ingresa un número en segundos.', 'error')
            except Exception as e:
                flash(f'Error al guardar plancha: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

# --- Rutas para eliminar entradas ---

@app.route('/delete_squats/<int:entry_id>', methods=('POST',))
def delete_squats(entry_id):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM squat_entries WHERE id = %s", (entry_id,))
        conn.commit()
        flash('Entrada de sentadillas eliminada correctamente.', 'success')
    except Exception as e:
        flash(f'Error al eliminar la entrada de sentadillas: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/delete_lunges/<int:entry_id>', methods=('POST',))
def delete_lunges(entry_id):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM lunge_entries WHERE id = %s", (entry_id,))
        conn.commit()
        flash('Entrada de zancadas eliminada correctamente.', 'success')
    except Exception as e:
        flash(f'Error al eliminar la entrada de zancadas: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/delete_pushups/<int:entry_id>', methods=('POST',))
def delete_pushups(entry_id):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM pushup_entries WHERE id = %s", (entry_id,))
        conn.commit()
        flash('Entrada de flexiones eliminada correctamente.', 'success')
    except Exception as e:
        flash(f'Error al eliminar la entrada de flexiones: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/delete_calf_raises/<int:entry_id>', methods=('POST',))
def delete_calf_raises(entry_id):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM calf_raise_entries WHERE id = %s", (entry_id,))
        conn.commit()
        flash('Entrada de elevación de talones eliminada correctamente.', 'success')
    except Exception as e:
        flash(f'Error al eliminar la entrada de elevación de talones: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

@app.route('/delete_plank/<int:entry_id>', methods=('POST',))
def delete_plank(entry_id):
    conn = None
    cur = None
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM plank_entries WHERE id = %s", (entry_id,))
        conn.commit()
        flash('Entrada de plancha eliminada correctamente.', 'success')
    except Exception as e:
        flash(f'Error al eliminar la entrada de plancha: {e}', 'error')
    finally:
        if cur: cur.close()
        if conn: conn.close()
    return redirect(url_for('index'))

# Punto de entrada para ejecutar la aplicación
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)