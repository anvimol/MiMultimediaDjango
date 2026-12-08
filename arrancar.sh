#!/usr/bin/env bash
# ------------------------------------------------------------------
# MiMultimedia — arranque en un solo paso
#
# Uso:
#   ./arrancar.sh              -> http://127.0.0.1:8000
#   ./arrancar.sh 8080         -> arranca en otro puerto
#   ./arrancar.sh lan          -> accesible desde tu red local (0.0.0.0)
#   ./arrancar.sh lan 8080     -> red local y puerto concreto
#
# Detener: Ctrl+C
# ------------------------------------------------------------------

set -e

# Colocarse en la carpeta del proyecto (funcione desde donde se llame).
cd "$(dirname "$(readlink -f "$0")")"

if [ ! -f .venv/bin/activate ]; then
    echo "ERROR: no encuentro el entorno virtual (.venv/)."
    echo "Créalo con:  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    exit 1
fi

# Entrar en el entorno virtual
source .venv/bin/activate

DIRECCION="127.0.0.1"
PUERTO="8000"

if [ "${1:-}" = "lan" ]; then
    DIRECCION="0.0.0.0"
    if [ -n "${2:-}" ]; then
        PUERTO="$2"
    fi
elif [ -n "${1:-}" ]; then
    PUERTO="$1"
fi

if [ "$DIRECCION" = "0.0.0.0" ]; then
    IP=$(hostname -I 2>/dev/null | awk '{print $1}')
    echo "Arrancando MiMultimedia… accesible en tu red local:"
    echo "    http://${IP:-<tu-ip>}:$PUERTO"
else
    echo "Arrancando MiMultimedia…"
    echo "    http://127.0.0.1:$PUERTO"
fi

exec python manage.py runserver "$DIRECCION:$PUERTO"
