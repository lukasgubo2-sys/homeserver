#!/bin/sh
# Startet/stoppt den Music-Assistant-Container (oder startet AirPlay neu) je nach Inhalt der Schalter-Datei,
# die Home Assistant schreibt (switch.music_assistant -> shell_command).
# Aufgerufen von der systemd-Benutzer-Einheit music-assistant-steuerung.path,
# sobald sich die Datei ändert. HA bekommt so keinen Zugriff auf Docker selbst.
DATEI="$HOME/homeserver/homeassistant/config/.music-assistant-schalter"
[ -f "$DATEI" ] || exit 0
case "$(tr -d '[:space:]' < "$DATEI")" in
  an)  docker start music-assistant ;;
  aus) docker stop music-assistant ;;
  # AirPlay-Empfänger neu starten (nach neuer Bluetooth-Verbindung bleibt shairport-sync sonst
  # stumm). Danach wieder "an" eintragen: Music Assistant läuft ja, sonst käme kein Auftrag.
  airplay-neustart)
    docker restart airplay
    echo an > "$DATEI" ;;
esac
