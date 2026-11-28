#!/bin/sh
# Kopiert die in der Oberflaeche bearbeiteten HA-Dashboards (.storage/lovelace*) nach dashboards/,
# damit sie im Git-Repo landen. Danach: git add -A && git commit -m "Dashboards gesichert"
cd "$(dirname "$0")/.." || exit 1
cp config/.storage/lovelace* dashboards/ && ls dashboards
