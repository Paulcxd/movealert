#!/bin/bash
NAME="MoveAlert"                              # Nombre de la aplicacion
DIR=/home/paul/moveAlert                      # Directorio de tu proyecto
FLASKDIR=/home/paul/moveAlert                 # Directorio donde esta app.py
USER=paul                                     # Tu usuario de Raspberry Pi
GROUP=paul                                    # Tu grupo de usuario de Raspberry Pi
WORKERS=3                                     # Numero de workers (ajusta seg�n la RAM de tu Pi)
# PUERTO=5001                                 # Puerto para Gunicorn (opcional si usas socket)
# SOCKET=/tmp/gunicorn_movealert.sock         # Ruta al archivo socket (si usas Nginx/Apache)
LOG_LEVEL=info                                # Nivel de log

cd $FLASKDIR
source venv/bin/activate

# Eliminar socket viejo si existe (solo si usas Nginx/Apache)
# rm -f $SOCKET

# Ejecutar Gunicorn
exec gunicorn app:app \
    --name $NAME \
    --workers $WORKERS \
    --user=$USER --group=$GROUP \
    --bind 0.0.0.0:5001 \
    --log-level=$LOG_LEVEL \
    --log-file=-
    # Si usas socket con Nginx/Apache, usa --bind unix:$SOCKET