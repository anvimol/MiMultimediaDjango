#!/usr/bin/env bash
# ------------------------------------------------------------------
# MiMultimedia — detención de emergencia
#
# Úsalo si cerraste el terminal sin Ctrl+C y sospechas que el
# servidor sigue arrancado en segundo plano.
# ------------------------------------------------------------------

if pgrep -f "manage.py runserver" > /dev/null; then
    pkill -f "manage.py runserver"
    echo "Servidor de MiMultimedia detenido."
else
    echo "No hay ningún servidor de MiMultimedia en marcha."
fi
