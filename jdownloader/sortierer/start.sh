#!/bin/sh
# Virensignaturen beim Start holen, dann freshclam als Dienst (4x täglich) und den Sortierer starten.
freshclam --quiet || echo "freshclam: erster Abruf fehlgeschlagen, neuer Versuch im Hintergrund"
freshclam -d --checks=4
exec python -u /app/sortieren.py
