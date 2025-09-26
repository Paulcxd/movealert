#!/bin/bash

# Configuración
NAME="MoveAlert"
BASE_DIR="/home/paul/moveAlert"
VENV_PATH="$BASE_DIR/venv"
USER="paul"
GROUP="www-data"
WORKERS=3
LOG_LEVEL="info"

echo "Iniciando $NAME..."
echo "Directorio: $BASE_DIR"

# Cambiar al directorio
cd "$BASE_DIR" || { echo "Error: No se pudo acceder a $BASE_DIR"; exit 1; }

# Activar entorno virtual
echo "Activando entorno virtual..."
source "$VENV_PATH/bin/activate" || { echo "Error: No se pudo activar el entorno virtual"; exit 1; }

# Verificar que gunicorn está disponible
which gunicorn || { echo "Error: gunicorn no encontrado"; exit 1; }

echo "Ejecutando gunicorn..."
exec gunicorn app:app \
    --name "$NAME" \
    --workers "$WORKERS" \
    --user="$USER" \
    --group="$GROUP" \
    --bind "0.0.0.0:5001" \
    --log-level="$LOG_LEVEL" \
    --log-file=-
