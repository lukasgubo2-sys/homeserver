# Homeserver

Konfiguration des Homeservers zu Hause: ein MacBook mit Fedora Asahi Remix, auf dem alle Dienste als Docker-Container laufen.
Jeder Ordner ist ein eigenes Docker-Compose-Projekt.

| Ordner | Dienst | Adresse im Heimnetz |
|---|---|---|
| [homeassistant/](homeassistant/) | Home Assistant (Zigbee-Stick, Stromzähler, Klima, Wetter) | http://192.168.178.140:8123 |
| [messdaten/](messdaten/) | InfluxDB (Messdaten-Speicher) + Grafana (Diagramme) | http://192.168.178.140:3000 |
| [esphome/](esphome/) | ESPHome: Firmware für das Wohnzimmer-Display (Waveshare ESP32-S3 7") | http://192.168.178.140:6052 |
| [jellyfin/](jellyfin/) | Jellyfin Mediaserver (Filme, Serien, Musik aus `~/medien`) | http://192.168.178.140:8096 |
| [tailscale/](tailscale/) | Tailscale: VPN für Zugriff von unterwegs (Gerätename `homeserver`) | – |
| [uptime-kuma/](uptime-kuma/) | Uptime Kuma: prüft alle Dienste, meldet Ausfälle aufs iPhone | http://192.168.178.140:3001 |
| [adguard/](adguard/) | AdGuard Home: Werbeblocker per DNS fürs Heimnetz | http://192.168.178.140:3002 |
| [homepage/](homepage/) | Homepage: Startseite mit Links und Status aller Dienste | http://192.168.178.140:3003 |
| [airplay/](airplay/) | AirPlay-Empfänger „Musikanlage“ → Bluetooth-Adapter an der Musikanlage | – |
| [music-assistant/](music-assistant/) | Music Assistant: Musik (Spotify, Radio, eigene Musik) auf Lautsprecher/Fernseher, in HA ein- und ausschaltbar | http://192.168.178.140:8095 |
| [jdownloader/](jdownloader/) | JDownloader 2 mit Weboberfläche im Browser; Filme/Serien/Anime werden automatisch in die Jellyfin-Ordner sortiert | http://192.168.178.140:5800 |

Auf dem Server liegen die Projekte unter `~/homeserver/`. Die alten Pfade (`~/homeassistant`, `~/esphome`, …) sind Verknüpfungen dorthin.

## Was nicht im Repo ist

Die `.gitignore` nimmt nur Konfiguration auf. **Nicht** im Repo sind:

- **Passwörter und Schlüssel:** `*/.env`, `secrets.yaml`, `homeassistant/.ha-token`. Vorlagen dafür liegen als `.env.example` bzw. `secrets.example.yaml` daneben.
- **Daten:** die Home-Assistant-Datenbank, `.storage` (Integrationen, Geräte, Zugangsdaten), Zigbee-Datenbank, InfluxDB- und Grafana-Daten, Jellyfin-Bibliothek, Medien, Fotos.
- **Caches und Build-Dateien:** z. B. `esphome/cache` (2 GB Compiler-Werkzeuge), `esphome/config/.esphome`.

Für die Daten gibt es die automatischen Home-Assistant-Backups (`homeassistant/config/backups/`, täglich). Die liegen aber auf derselben Platte und sollten zusätzlich woanders hin kopiert werden.

## Starten / Stoppen

```sh
cd ~/homeserver/homeassistant && docker compose up -d     # starten bzw. nach Änderungen neu erstellen
cd ~/homeserver/homeassistant && docker compose down      # stoppen
docker compose pull && docker compose up -d               # Image aktualisieren
```

Alle Container laufen mit `restart: unless-stopped` und starten nach einem Neustart von selbst. Docker-Logs sind auf 3 × 10 MB pro Container begrenzt.

## Wohnzimmer-Display

- Konfiguration: [esphome/config/wohnzimmer-display.yaml](esphome/config/wohnzimmer-display.yaml), Zeichenfunktionen für die Graphen in [display_helpers.h](esphome/config/display_helpers.h).
- Die YAML wird mit [esphome/tools/gen_display_yaml.py](esphome/tools/gen_display_yaml.py) erzeugt (viele gleichartige Kacheln). Änderungen am besten dort machen und dann neu erzeugen.
- Bauen und per WLAN aufspielen:
  ```sh
  docker exec esphome esphome compile /config/wohnzimmer-display.yaml
  docker exec esphome esphome upload /config/wohnzimmer-display.yaml --device 192.168.178.147
  ```
  oder im ESPHome-Dashboard: **Install → Wirelessly**.
- `esphome/config/.git` ist absichtlich nur ein Platzhalter. Er schaltet den eingebauten Versionsverlauf des ESPHome-Dashboards ab, der sonst ein eigenes Git-Repo in `config/` anlegen würde. Ein solches Repo im Repo würde dieses Haupt-Repo stören. Die Versionsgeschichte steckt stattdessen hier in Git. Bitte nicht löschen.
- Notfall (Display kommt nicht mehr ins WLAN): USB-C an Buchse „UART1“ (Schalter auf UART1), BOOT halten, RESET drücken, BOOT loslassen, dann über https://web.esphome.io die Factory-Firmware aufspielen.
- Energie-Seite: Netz | **Balkonkraftwerk** (jetzt + `sensor.balkonkraftwerk_heute`) | Bezug heute. Energie-Detailseiten (Karten antippen): „Strom & Solar“ (Bezug, Einspeisung, Balkonkraftwerk-Erzeugung; Solar-Daten: Attribut `solar` in `sensor.display_verlauf_netz` / `sensor.display_woche_energie`) und „Phasen“, jeweils 24 Stunden / 7 Tage. Die 7-Tage-Werte sind stündliche Mittel aus den kWh-Zählern (`sensor.display_woche_energie`), die Phasen-24-h-Werte 10-Minuten-Mittel (`sensor.display_verlauf_phasen`).
- Die Daten für Verläufe und Wetter bereitet Home Assistant auf: [homeassistant/config/display.yaml](homeassistant/config/display.yaml). Die Skripte in [homeassistant/tools/](homeassistant/tools/) füllen die Verläufe nach einer Neueinrichtung aus der HA-Datenbank nach.
- **Seiten** (Leiste unten): Energie, Klima, Kalender, Start, Musik, Wetter, Optionen. Start zeigt Wohnzimmer, Außen, die Wärmepumpen-Kachel (wie auf der Klima-Seite, antippen → Seite Heizung) und die Kacheln Müll / Geburtstag / Spritpreise (günstigste der 5 Tankstellen je Sorte, geöffnete bevorzugt) (Termine stehen auf der Kalender-Seite). Nach 2 min ohne Berührung geht es zurück zur Startseite (außer auf Musik/Songtext, solange Musik läuft).
- **Musik** ([homeassistant/config/display_musik.yaml](homeassistant/config/display_musik.yaml), `sensor.display_musik`): steuert den Music-Assistant-Player aus `input_text.display_musik_player`. Ausgabe wählen über `script.display_musik_ausgabe` (läuft Musik, wird sie mitgenommen: `music_assistant.transfer_queue`). Cover lädt das Display selbst (`image: online_image`); Spotify-Cover werden auf 300 px und http umgeschrieben (Makro `cover_url`). Die Playlist-Schnellwahl (max. 8) steht im Attribut `playlists` als `Name;library://playlist/<id>` – IDs aus der Music-Assistant-Bibliothek.
- **Songtext**: Automation `display_songtext_laden` holt bei jedem Titelwechsel den Text von [LRCLIB](https://lrclib.net) (`rest_command.display_songtext_*`, erst exakte Suche, dann freie Suche) → `sensor.display_songtext`. Synchrone Texte zeigt das Display Zeile für Zeile im Takt (Position = jetzt − Attribut `start`), sonst den ganzen Text zum Scrollen.
- **Radio** (Taste mit Radio-Symbol oben auf der Musik-Seite): bis zu 8 Sender aus dem Attribut `radios` von `sensor.display_musik` (`Name;library://radio/<id>`), abgespielt über `script.display_musik_radio_spielen`. Die Sender kommen aus der Music-Assistant-Erweiterung **Radio Browser** und sind in der MA-Bibliothek als Favoriten gespeichert: RADIO BOB! (1), ROCK ANTENNE (2), Gong FM Regensburg (3), Bayern 3 (4), Antenne Bayern (5), Bayern 1 Niederbayern/Oberpfalz (6), absolut HOT (7). Neuer Sender: in MA suchen, zur Bibliothek hinzufügen, ID in `radios` eintragen.
- **Playlists → Lieder**: Playlist antippen öffnet die Liederliste (`script.display_musik_playlist_oeffnen` → `media_player.browse_media`, max. 150 Lieder → `sensor.display_playlist`). Lied antippen startet die Playlist ab diesem Lied (`script.display_musik_titel_spielen`, `start_item`). Die Zeilen erzeugt das Display zur Laufzeit (Skript `playlist_liste`).
- **Diashow** ([homeassistant/config/display_diashow.yaml](homeassistant/config/display_diashow.yaml)): Fotos in `~/fotos/Bilderrahmen` legen (Netzlaufwerk **Fotos** → Ordner **Bilderrahmen**; JPG/PNG, kein HEIC/RAW). [diashow/umwandeln.py](homeassistant/config/diashow/umwandeln.py) rechnet sie alle 5 min im HA-Container auf 800×480 um (Hochformat mit unscharfem Rand) → `config/www/diashow/` → `/local/diashow/…`. Der Ordner ist im HA-Container unter `/media/bilderrahmen` eingehängt (docker-compose). Dauer pro Foto: `input_number.diashow_sekunden` (auch in der Leiste wählbar). Start über Optionen → Diashow oder automatisch nach 5 min auf der Startseite (Schalter „Diashow als Bildschirmschoner“). Antippen blendet unten eine Leiste ein (Beenden, vorheriges Foto, Pause, nächstes Foto, 30 s / 1 / 2 / 5 min), nach 8 s verschwindet sie wieder. Reihenfolge gemischt, jedes Foto einmal pro Runde.
- **Gast-WLAN** (Optionen → Gast-WLAN, Haus-Seite): Schalter `switch.fritzbox_wlan_gast` und QR-Code aus `image.fritzbox_gastzugang` (132 px, auf dem Display genau 2× vergrößert).
- **Haus** ([homeassistant/config/display_haus.yaml](homeassistant/config/display_haus.yaml), `sensor.display_haus`; erreichbar über die Kachel „Hinweise“ auf der Startseite): Saugroboter (seit 21.11.2026 statt Internet), Toner, Server, wer ist zuhause (Personen in HA, Handys über FRITZ!-Tracker zugeordnet), Wohnzimmer-Licht, Waschmaschine, Gast-WLAN. Die Kachel „Hinweise“ zeigt Probleme (Saugroboter-Fehler, Wasser leer/voll, Toner ≤ 15 %, Server-RAM ≥ 92 %, Internet weg, Gast-WLAN an, FRITZ!OS-Update, DWD-Warnung). Bei einer DWD-Warnung zeigt die Wetter-Kachel den Warntext in der Farbe der Warnstufe.
- **Sprit** (Kachel „Spritpreise“ auf der Startseite antippen; Daten aus [homeassistant/config/sprit.yaml](homeassistant/config/sprit.yaml), `sensor.display_sprit` und `sensor.display_sprit_verlauf`): Avia Diesenbach groß (Diesel, Super E5, E10), 24-h-Spanne und Uhrzeit des Tiefs, Verlauf 24 h (alle 10 min ein Wert), Liste der Tankstellen in der Nähe (günstigste geöffnete je Sorte grün, geschlossene grau). Preisfarbe: grün = im unteren Viertel der 24-h-Spanne (gerade günstig), orange = im oberen Viertel.
- **Graphen und Watchdog**: Die Zeichenfunktionen in `display_helpers.h` lassen LVGL nach je 32 Befehlen zeichnen (`paket()`) und füttern den Watchdog. Vorher arbeitete LVGL ~850 Befehle pro Graph mit quadratischem Aufwand ab; bei vielen gleichzeitigen Updates (volle Stunde, HA-Reload) dauerte das > 5 s → „task watchdog“-Neustart (13.11.2026).
- **Nie die ganze Ebene ein-/ausblenden**: `lv_obj_remove_flag(lv_layer_top(), HIDDEN)` lässt LVGL abstürzen (Ebene hat kein Eltern-Objekt → Nullzeiger in `lv_obj_mark_layout_as_dirty`, „LoadProhibited“). So stürzte das Display beim Beenden der Diashow ab; jetzt werden die Navigationstasten einzeln aus-/eingeblendet (13.11.2026).
- **Detailgraphen nur sichtbar zeichnen**: Raum-, Netz- und Phasen-Detail zeichnen nur, wenn die Seite offen ist (`id(seite)` 10/11/12), sonst beim Öffnen – vorher wurden bei jedem Daten-Update bis zu 18 große Graphen im Hintergrund neu gezeichnet.
- **Absturz analysieren**: Nach einem „exception/panic“ `esphome logs` verbinden – das Display meldet „CRASH DETECTED ON PREVIOUS BOOT“ mit Backtrace. Adressen mit `xtensa-esp32s3-elf-addr2line -pfiaC -e firmware.elf …` im esphome-Container auflösen (braucht die ELF genau der Firmware, die abgestürzt ist; notfalls den Commit in einem eigenen `build_path` neu bauen).
- **Diagnose**: `sensor.wohnzimmer_display_laufzeit`, `…_neustart_grund`, dazu `…_freier_speicher_intern`, `…_grosster_freier_block`, `…_freier_psram`, `…_langste_schleife` (alle 2 min). Nach jedem Update steht dort „other watchdogs“ (normal beim Neustart dieses Displays); taucht das ohne Update auf, ist das Display abgestürzt.
- Hinweis zu `esphome logs`: Das Display erlaubt nur 5 API-Verbindungen. Mit `timeout` abgebrochene `esphome logs` laufen im Container weiter und belegen Plätze. Besser in HA bei der ESPHome-Integration kurz „Geräte-Logs abonnieren“ einschalten.
- **Kalender** ([homeassistant/config/display_kalender.yaml](homeassistant/config/display_kalender.yaml), `sensor.display_kalender`, alle 10 min): nächste 7 Termine, Punkte für die Monatsansicht, Kacheln der Startseite. F1-Trainings und MotoGP-Q1 werden ausgeblendet, F1-Titel gekürzt (Makros in [custom_templates/display.jinja](homeassistant/config/custom_templates/display.jinja)). Farben/Symbole je Kalender in `display_helpers.h` (`kat_farbe`, `kat_icon`).

## Klimaanlage (Bosch Climate 3000i, CL3000iU W 35 E, Lukas' Zimmer)

- Community-Integration **Bosch HomeCom** ([serbanb11/bosch-homecom-hass](https://github.com/serbanb11/bosch-homecom-hass), v1.6.2) in `homeassistant/config/custom_components/bosch_homecom/` – **nicht im Repo** (Ordner ist ignoriert). Nach einer Neueinrichtung: Release herunterladen, `custom_components/bosch_homecom` dorthin kopieren, HA neu starten.
- Gerät „Klimaanlage Lukas“ ist die Midea-/Matter-Variante (`bacon_rac`). Entitäten: `climate.klimaanlage_lukas`, `sensor.klimaanlage_lukas_raumtemperatur`, `binary_sensor.klimaanlage_lukas_verbindung`, `switch.klimaanlage_lukas_{eco,boost,schlafmodus,ionisator,windvermeidung,8_grad_heizen}`.
- Display: Kachel unten rechts auf der Klima-Seite → Seite „klimaanlage“ (Ein/Aus, Solltemperatur ±, Modus, Lüfter, Eco/Boost/Schlaf/Lamellen). Daten aus [display_klimaanlage.yaml](homeassistant/config/display_klimaanlage.yaml) (`sensor.display_klimaanlage`, `script.klimaanlage_ein_aus`). Dashboard „Zuhause“ → Klima.
- Cloud über die HomeCom-Easy-Anmeldung (SingleKey ID, Code aus dem Browser, siehe Anleitung der Integration). Bei Matter-Geräten (`bacon_rac`) braucht HA ein eigenes SingleKey-Konto, sonst melden sich App und HA gegenseitig ab.

## Saugroboter (Roborock Saros 20)

- Core-Integration **Roborock** (Anmeldung mit dem Roborock-App-Konto, Code per E-Mail). Entitäten heißen `*.wohnzimmer_saros_20_*` (Gerät im Bereich Wohnzimmer), Sauger `vacuum.wohnzimmer_saros_20`.
- **Etagen = Karten im Roboter:** Map 0 = Erdgeschoss (Esszimmer 8, Wohnzimmer 1, Küche 2, Bad 3, Bad 1 6, Flur 5, Arbeitszimmer 4 – Stand 21.11.2026), Map 1 = 1. Stock (Flur 1, Schlafzimmer 1 2, Schlafzimmer 2 3, unbenannt 4 und 5). HA aktualisiert die Räume einer Karte nur, solange sie geladen ist: nach Änderungen in der App die Karte einmal laden (Display/Dashboard „Etage“), dann `roborock.get_maps` prüfen und Liste `RAEUME` in saugroboter.jinja + `input_boolean`s anpassen. Map 2/3 sind alte Einzelraum-Karten. Umschalten über `select.wohnzimmer_saros_20_ausgewahlte_karte` (`script.saugroboter_bereich`, nur wenn er nicht reinigt).
- [saugroboter.yaml](homeassistant/config/saugroboter.yaml): Raumauswahl `input_boolean.saugroboter_{eg,og}_<Segment>` (Nummer = Segment-ID aus `roborock.get_maps`; Namen wie in der App – nach Umbenennen in der App hier nachziehen), `script.saugroboter_start_pause` (reinigt → Pause, pausiert → weiter, sonst ausgewählte Räume per `app_segment_clean` bzw. ganze Etage), `script.saugroboter_raum` (Platz 0–8 der aktuellen Etage umschalten; Display hat 9 Raumtasten), `script.saugroboter_raeume_leeren`, `sensor.display_saugroboter` (Attribute `daten`, `raeume`, `wartung`, `station`, `probleme`, `statistik`). Deutsche Texte, Fehler und Wartung in [custom_templates/saugroboter.jinja](homeassistant/config/custom_templates/saugroboter.jinja).
- Modus Saugen / Wischen / Saugen + Wischen = `select.wohnzimmer_saros_20_reinigungsmodus` (vacuum / mop / vac_and_mop), gilt für den nächsten Start. Steht er auf „unknown“, ist in der App der Modus „Individuell“ je Raum aktiv.
- **Display:** Seite Haus, Kachel oben links → Seite „saugroboter“ (Status, Akku, Was, Etage, Räume, Start/Pause, Station, Stopp) → Taste mit Schraubenschlüssel → „saugroboter_mehr“ (Saugstärke, Wischstärke, Station: Absaugen / Mopp waschen / Trocknen, Roboter suchen, Nicht stören, Tanks, Wartung, Statistik).
- **Dashboard „Zuhause“ → Saugroboter** (ausführlicher): Steuerung, Raumauswahl je Etage, App-Routinen, alle Einstellungen (Saug-/Wischstärke, Wischmodus, Absaugmodus, Nicht stören mit Zeiten, Lautstärke, Kindersicherung), Station und Wartung, Karten beider Etagen, Verlauf Status/Akku, Reinigungen pro Tag. Übersicht → Haus: Kachel Saugroboter.

## Das Haus (Aufbau, Heizung, Energie)

- **Etagen:** Keller (Unterverteilung mit Shelly EM3, Wechselrichter der großen PV, Wärmepumpen-Regelung + Warmwasserspeicher, Waschmaschine) · **Erdgeschoss** Wohnzimmer, Esszimmer, Küche (+ Kammer mit Drucker, Flur, Bad, Arbeitszimmer laut Saugroboter-Karte) · **1. Stock** Zimmer Tobias (Homeserver + Router), Zimmer Jonas, Elternschlafzimmer, Bad · **Dachboden** = Lukas' Zimmer (Südwest: Couch/TV/Sim-Rig/Klimaanlage, Mitte Treppe, Nordost: Schreibtisch, Bett). Garten: Gartenhütte, Hochbeet.
- **Wer heizt was** (Wärmepumpe seit Nov. 2026, vorher Gas):
  - Heizkreis 2 **Fußbodenheizung** (`climate.fussbodenheizung`) = nur **Erdgeschoss**: Wohnzimmer, Esszimmer, Küche. Raumfühler: `sensor.wohnzimmer_temperatur`.
  - Heizkreis 1 **Heizkörper** (`climate.heizkoerper`) = nur **1. Stock**: Tobias, Jonas, Eltern, Bad. Raumfühler: `sensor.bad_temperatur` (Bad ist der kälteste Raum).
  - **Dachboden** hängt nicht an der Wärmepumpe, heizt/kühlt nur mit der Klimaanlage (siehe unten).
  - Die Wärmepumpe macht das Wasser so warm, wie der Heizkörper-Kreis braucht (Pufferspeicher = Heizkörper-Vorlauf); die Fußbodenheizung mischt herunter. → Die **Heizkörper-Heizkurve bestimmt die Effizienz** der ganzen Anlage.
- **Alter Gasverbrauch:** 19.000–20.000 kWh/Jahr (Heizung + Warmwasser).
- **Strompreis:** ca. 26–27 ct/kWh (Angabe Papa, Nov. 2026; Wärmepumpe läuft über den Hauptzähler, kein eigener WP-Tarif bekannt). Offen: prüfen, ob die WP beim Netzbetreiber als steuerbare Verbrauchseinrichtung (§14a EnWG) angemeldet ist → Netzentgelt-Ermäßigung.
- **Ausgangslage Wärmepumpe (Analyse 25.11.2026, Daten 15.–25.11.):** Strom ≈ 33,8 − 2,19 × Tagesmittel außen kWh/Tag (0 °C → ~34 kWh, −1 °C → 38,5 kWh gemessen); hochgerechnet 5.500–6.000 kWh/Jahr ≈ Arbeitszahl ~3 gegenüber dem alten Gasverbrauch. Wärmepumpe = 65–75 % des Hausstroms an kalten Tagen, restliches Haus 10–15 kWh/Tag, nachts ~200 W Grundlast. Wohnzimmer 22–22,5 °C (Soll 20), Bad 19,5–20 °C. Kompressor taktet nicht (bei Kälte Dauerlauf, mild 6–14 Starts/Tag), Heizstab 0 h. Einstellungen damals: Heizkörper Neigung 0,8 / Niveau +5, normal 20 / reduziert 16 / Komfort 20 °C; Fußboden Neigung 0,3 / Niveau +2, 20 / 18 / 22 °C; Warmwasser 48 °C, Hysterese 8 K, Betriebsart „efficient“. Erste Änderung 25.11.2026 21:04/21:08 (in der ViCare-App): Heizkörper Niveau 5 → 4, reduziert 16 → 17.

## Wärmepumpe (Viessmann Vitocal, ViCare)

- Integration **Viessmann ViCare** (Oberfläche). Client-ID vom Entwicklerportal https://app.developer.viessmann-climatesolutions.com (Redirect-URI `https://my.home-assistant.io/redirect/oauth`, reCAPTCHA aus; Client-Secret beliebig, wird wegen PKCE nicht genutzt). Cloud, kostenloser Zugang: höchstens 1450 Abfragen pro Tag (HA fragt alle 60 s ab); die ViCare-App zählt mit.
- Gerät „Wärmepumpe“, Entitäten `sensor.waermepumpe_*`, `binary_sensor.waermepumpe_*`, `number.waermepumpe_heizkoerper_*` / `number.waermepumpe_fussbodenheizung_*` (Heizkurven), `climate.heizkoerper` (Heizkreis 1, Heizkörper) / `climate.fussbodenheizung` (Heizkreis 2), `water_heater.warmwasser` (`water_heater.warmwasser_2` ist doppelt und ausgeblendet). `sensor.waermepumpe_wechselrichter_leistung` = aktuelle Leistung. Die „heute“-Zähler von Viessmann hängen stark nach, deshalb rechnen Dashboard und Energie-Dashboard mit `sensor.waermepumpe_stromverbrauch_dieses_jahr`.
- **Abfragelimit:** Die Integration würde alle 60 s abfragen (1440/Tag, Limit 1450). Deshalb ist in den Systemoptionen der Integration „Abfragen aktivieren“ **aus**, und die Automation `automation.waermepumpe_aktualisieren` ([waermepumpe.yaml](homeassistant/config/waermepumpe.yaml)) aktualisiert alle 2 min (720/Tag). Wird die Integration neu eingerichtet, die Option wieder ausschalten. Achtung: Nur die `sensor.*` laufen über die gemeinsame Abfrage; Binärsensoren, Heizkreise, Warmwasser, Zahlen und Auswahl fragen sich selbst ab und werden deshalb von der Automation mit aktualisiert.
- **Sicherheit:** Zugangsdaten (OAuth-Token, Client-ID) liegen nur in `.storage` (nicht im Repo). Keine Freigabe an Sprachassistenten/Cloud. Die Heizkurven und Temperaturen lassen sich im Dashboard ändern (Ansicht Heizung → „Heizkurven & Einstellungen“); das schreibt direkt in die Wärmepumpe.
- **Display:** Kachel „Wärmepumpe“ unten rechts auf der Klima-Seite → Seite „heizung“ (Status, Leistung, Außen, Jahresarbeitszahl, Vorlauf/Pumpe/Programm je Heizkreis, Warmwasser mit Taste „Einmal aufheizen“/„Aufheizen stoppen“, Strom diesen Monat). Daten aus `sensor.display_waermepumpe` (Attribut `daten`, Felder in [waermepumpe.yaml](homeassistant/config/waermepumpe.yaml)).
- **Außentemperatur:** `sensor.waermepumpe_aussentemperatur` (Fühler am Außengerät) ist die Außentemperatur für Dashboard „Zuhause“, Display (Startseite/Klima, Verläufe in [display.yaml](homeassistant/config/display.yaml)) – im Display-Generator über `TEMP_ENT`. `sensor.aussen_temperatur` / `sensor.aussen_luftfeuchtigkeit` sind seit 15.11.2026 Template-Sensoren in display.yaml (Wärmepumpen-Fühler bzw. Feuchte aus `weather.forecast_home`), damit Display-Firmware, simon42-Dashboard und Homepage unverändert weiterlaufen. Der frühere Zigbee-Außensensor ist jetzt **„Klima Lukas Bett“** (`sensor.lukas_bett_*`) am Bett in Lukas' Zimmer.
- **Kompressor-Analyse** (seit 15.11.2026, nur messen, keine Steuerung): `sensor.waermepumpe_kompressorstarts_24_h` (SQL auf die HA-Datenbank: Zählerstand jetzt minus vor 24 h – zählt auch Starts zwischen zwei 2-min-Abfragen), `sensor.waermepumpe_kompressor_laufzeit_24_h` (history_stats), `sensor.waermepumpe_kompressor_laufzeit_je_start_24_h`. Gleitende 24 h statt „seit 0 Uhr“, damit der Wert zu jeder Uhrzeit vergleichbar ist. YAML-Namen ohne Umlaut (sonst Entitäts-ID `warmepumpe_…`), Anzeigename über `customize`.
- **Dashboard „Zuhause“ → Heizung**, erster Abschnitt **„Kompressor-Analyse“** (ausführlicher als das Display): Starts / Laufzeit / Ø je Start (24 h), Zeitleiste Kompressor + WW-Aufheizen + Pumpen + Kompressor-Phase (48 h), Leistung (48 h), Außen vs. Wohnzimmer (48 h), Starts und Laufzeit gleitend über 7 Tage, Balken Starts pro Tag und Laufstunden pro Tag (30 Tage, Langzeitstatistik), Außentemperatur-Tagesmittel. Grundsatz: alles Neue auf dem Display kommt auch (detaillierter) ins Dashboard „Zuhause“.
- **Display „Wärmepumpe – Verlauf“:** Kopf-Kachel der Seite „heizung“ antippen (zeigt jetzt auch „Kompressorstarts 24 h“) → 4 Diagramme mit Umschalter 24 Stunden / 7 Tage: Kompressor an (Balken, Anteil je 10 min bzw. Stunde) mit Punkt je Start, Stromverbrauch, Außentemperatur (Wärmepumpen-Fühler), Wohnzimmer. Daten: `sensor.display_verlauf_waermepumpe` / `sensor.display_woche_waermepumpe` (Attribute k/p/s) in waermepumpe.yaml; nach Neuanlage oder Lücken auffüllen mit `T=$(cat ~/homeassistant/.ha-token) python3 homeassistant/tools/waermepumpe_verlauf_nachfuellen.py`.
- **Vorher/Nachher-Vergleich** (seit 25.11.2026): Grafana-Dashboard **„Wärmepumpe Vorher/Nachher“** (uid `waermepumpe-vergleich`, erzeugt von [messdaten/grafana/tools/waermepumpe_vergleich_erzeugen.py](messdaten/grafana/tools/waermepumpe_vergleich_erzeugen.py), gemeinsamer Flux-Teil `waermepumpe_vergleich_basis.flux`). Aus den Tagen vor `BASIS_BIS` (26.11.2026 00:00) wird eine Gerade kWh/Tag ↔ Tagesmittel außen gerechnet; jeder Tag danach wird gegen „alte Einstellungen, gleiches Wetter“ verglichen (Stat-Kacheln seit Änderung / letzte 7 Tage / Formel, Balken tatsächlich vs. erwartet, Abweichung je Tag, Streudiagramm, Raumtemperaturen). Lila Markierungen = Änderungen an `number.waermepumpe_*` (seit 25.11. in InfluxDB; die beiden Änderungen vom 25.11. abends wurden von Hand nachgetragen). Eingebettet in **„Zuhause“ → Heizung → Vorher/Nachher-Vergleich** (iframes `d-solo`, nur im Heimnetz), dazu Tabelle Ausgangslage/jetzt und Protokoll der Änderungen. Basis-Datum oder Preis ändern: Konstanten im Skript anpassen, Skript ausführen (Grafana lädt die Datei nach ~10 s).
- Dashboard „Zuhause“: Übersicht → Heizung, Ansicht **Heizung** (Heizkreise, Warmwasser, Verdichter, Heizkurven), Energie → Wärmepumpe, Waschmaschine und Balkonkraftwerk.

## Balkonkraftwerk (Nedis-Steckdose), Waschmaschine (Shelly) und Nedis-Lampen

- Nedis SmartLife ist Tuya: Integration **Tuya** (Oberfläche), angemeldet mit dem Benutzercode aus der **Nedis-App** und QR-Code (geht direkt, ohne Smart-Life-App). Cloud.
- Es gibt nur **eine** Nedis-Steckdose, in der Tuya-App „Solar“: Sie misst das **Balkonkraftwerk** (Erzeugung, Leistung immer positiv, speist auf Phase A). Entitäten `sensor.balkonkraftwerk_leistung` / `_spannung` / `_stromstaerke`, `switch.balkonkraftwerk` (schaltet das Balkonkraftwerk ab!). Der Zähler der Steckdose zählt unzuverlässig → Riemann-Summe `sensor.balkonkraftwerk_energie` (fortlaufend; seit 0 Uhr: Utility-Meter `sensor.balkonkraftwerk_heute`) in [balkonkraftwerk.yaml](homeassistant/config/balkonkraftwerk.yaml), im Energie-Dashboard als **Solar**. Bis 15.11.2026 hieß sie irrtümlich `waschmaschine_*` (Verlauf umbenannt).
- **Waschmaschine** = Shelly Plus Plug S (192.168.178.96, Integration Shelly): `switch.waschmaschine`, `sensor.waschmaschine_leistung` / `_energie` (Energie-Dashboard: Gerät). Nur das Dashboard „Zuhause“ schaltet (über `script.waschmaschine_schalten`: aus nur, wenn sie unter 10 W zieht – Achtung, in Waschpausen zieht sie manchmal weniger, so ging sie am 24.11.2026 mitten im Waschgang aus). **Am Display ist sie seit 25.11.2026 absichtlich nicht schaltbar:** Die Kachel „Wäsche“ (Seite Haus) öffnet die Seite „waesche“ mit Waschgängen + Laufzeit je Tag (10 Tage) und Strom pro Tag (30 Tage). Daten: SQL-Sensor `sensor.display_waesche` in [balkonkraftwerk.yaml](homeassistant/config/balkonkraftwerk.yaml) (Waschgang = Status „läuft“ bis „fertig“, Pausen < 15 min zählen dazu; Waschgänge nur 10 Tage wegen purge_keep_days, Strom aus der Langzeitstatistik). Dashboard „Zuhause“ → Energie → Waschmaschine: Kachel Waschgänge (10 Tage) und Tabelle je Tag. WLAN: hängt (richtig) am Powerline-Adapter im Keller (`fritz.powerline`, 1260E), aber nur ~2 Mbit/s bei −68 dBm (Shelly 3EM am selben Adapter: 39 Mbit/s) → HA verliert die Verbindung zeitweise; Abhilfe: Steckdose/Adapter anders platzieren (nicht hinter der Maschine). `sensor.waschmaschine_status` (aus/bereit/läuft/fertig; läuft > 15 W 2 min, fertig < 5 W 8 min, bleibt bis Steckdose aus / neue Wäsche / 6 h) → Display: Hinweis „Wäsche ist fertig“ (Startseite) und Kachel auf Seite Haus; bewusst kein Handy-Hinweis.
- Ebenfalls über Tuya: Wohnzimmer-Lampen `light.wohnzimmer_oben_links` / `_oben_rechts` / `_unten_links` / `_unten_rechts` (Nedis GX53) und 4 Tuya-Szenen.

## Rauchmelder (2 × Shelly Plus Smoke)

- **Rauchmelder Gang** (1. OG, `shellyplussmoke-a0a3b3e6acac`, .176) und **Rauchmelder Küche** (EG, `shellyplussmoke-a0a3b3e72ee4`, .131). Entitäten `binary_sensor.rauchmelder_{gang,kueche}_rauch`, `sensor.…_batterie`, `sensor.…_zuletzt_gesehen`, `button.…_alarm_stummschalten`.
- Batteriegeräte: schlafen fast immer, melden sich einmal am Tag und sofort bei Rauch. Aufwecken zum Einrichten: Taste **lange** drücken (Testalarm, piept laut); kurz drücken reicht nicht.
- Damit ein Alarm sofort ankommt, muss im Melder der *Outbound WebSocket* auf `ws://192.168.178.140:8123/api/shelly/ws` stehen (HA trägt ihn beim ersten Aufwachen ein; prüfen: `curl http://<ip>/rpc/Ws.GetConfig`, solange er wach ist).
- [rauchmelder.yaml](homeassistant/config/rauchmelder.yaml) + [rauchmelder.jinja](homeassistant/config/custom_templates/rauchmelder.jinja):
  - **Rauchalarm:** kritische Push-Nachricht an Lukas' iPhone (auch bei „Nicht stören“) und Jonas' Handy mit Taste „Alarm stummschalten“, Licht auf 100 %, Musik pausiert, HA-Benachrichtigung; danach Entwarnung.
  - **Wartung:** täglich 18 Uhr Hinweis bei Batterie < 20 % oder > 36 h nicht gemeldet; steht auch in der Hinweise-Kachel des Displays.
  - Display: `sensor.display_rauchalarm` („aus“ oder Ort) → roter Vollbild-Alarm auf der LVGL-Systemebene (`disp::rauchalarm`), Bildschirm geht an, Nachtmodus bleibt aus; Antippen blendet aus.

## LED-Streifen Schreibtisch (Magic Home)

- Zwei WLAN-LED-Controller „Controller RGB IR“ (Magic Home, Chip `bl606a0`, beide melden sich als `bl606a0`) an Lukas' Schreibtisch, indirekte Beleuchtung, Raum „Lukas Zimmer“ (Lukas' ganzes Dachzimmer ist ein HA-Raum, `area_id` wohnzimmer). Integration **Magicome Flux LED** (`flux_led`, lokal), Farbreihenfolge GRB.
  - **links** (hinter dem Schreibtisch): 192.168.178.23, MAC B4:E8:42:13:53:46 → `light.led_schreibtisch_links`
  - **rechts** (am Raumteilerschrank): 192.168.178.118, MAC 18:B9:05:CC:EB:BB → `light.led_schreibtisch_rechts`
- Die beiden gehören zusammen: Lichtgruppe **`light.led_schreibtisch`** ([licht.yaml](homeassistant/config/licht.yaml), YAML-Gruppe → Änderungen brauchen einen HA-Neustart) schaltet beide gleichzeitig. Dashboards, Hue-Kopplung und „Lukas weg → aus“ nutzen die Gruppe.
- Die 2 Ausgänge je Controller sind parallel (ein Kanal).
- **Folgt Hue:** solange `input_boolean.led_schreibtisch_folgt_hue` an ist, übernimmt die Gruppe An/Aus, Farbe und Helligkeit des Hue-Raums `light.wohnzimmer` (Surimu + Lightbar; App, Dimmer, Szenen). Nur Hue → LED: die Streifen bleiben einzeln steuerbar. Dashboards „Zuhause“ (Übersicht + Räume) und „simon42“ (Lukas Zimmer, Lichter): Kachel „LED Schreibtisch“ (antippen = Farbe) und Schalter „LED folgt Hue“.
- **Nur lokal:** Cloud-Fernzugriff aus (`switch.led_schreibtisch_{links,rechts}_remotezugriff`), Internet in der FRITZ!Box gesperrt (`switch.led_schreibtisch_{links,rechts}_internetzugang` aus). Die Magic-Home-App funktioniert dadurch nicht mehr.

## PC-Beleuchtung (OpenRGB)

- Auf Lukas' Desktop-PC (PC-Lukas, 192.168.178.71) läuft **OpenRGB** mit SDK-Server (Port 6742, startet mit Windows). HA-Integration **OpenRGB** („PC Lukas“, lokal). Nur verfügbar, solange der PC läuft.
- Geräte: 4 × RAM (ENE DRAM) → `light.pc_ram_1…4`, Mainboard MSI MPG X570 Gaming Plus (Anschlüsse JRGB/JRAINBOW, daran der CPU-Kühler-Ring) → `light.pc_mainboard`, Tastatur HyperX Alloy FPS RGB → `light.pc_tastatur`; Profile: `select.pc_lukas_profil`. Raum „Lukas Zimmer“.
- Gruppe **`light.pc_beleuchtung`** (RAM + Mainboard, [licht.yaml](homeassistant/config/licht.yaml)); Tastatur bewusst einzeln. Kacheln „PC Beleuchtung“ und „PC Tastatur“ in beiden Dashboards.
- Hersteller-RGB-Software (MSI Mystic Light u. ä.) darf nicht parallel laufen, sonst streiten sich beide um die LEDs.

## Automationen

[homeassistant/config/automationen.yaml](homeassistant/config/automationen.yaml), Hinweise an `notify.mobile_app_iphone_lukas`. Ein-/Ausschalten im Dashboard „Zuhause“ → System → Automationen.
- **Lukas' Zimmer aus:** `binary_sensor.lukas_unterwegs` (iPhone 20 min nicht im FRITZ!Box-WLAN, `device_tracker.iphone_2`, oder Person nicht zuhause) → Licht (Hue: wohnzimmer, Surimu, Lightbar, LED-Streifen Schreibtisch) aus, mit Hinweis; Klimaanlage nur, wenn die Klima-Automatik aus ist.
- **Klima-Automatik Lukas** ([klima_lukas.yaml](homeassistant/config/klima_lukas.yaml), Schalter `input_boolean.klima_lukas_automatik`): heizt nach dem Zigbee-Sensor `sensor.lukas_wohnzimmer_temperatur`, nicht nach dem Gerätefühler (der zeigt beim Heizen 2–7 K zu viel). Modus `sensor.klima_lukas_modus` = tag / nacht / unterwegs mit Zielen `input_number.klima_lukas_ziel_*` (Start: 20,5 / 17 / 17 °C), Nacht 23:30–07:30. Sollwert am Gerät = Ziel + Ausgleich (2 K) + Abstand zum Ziel (max. 3 K), 16–26 °C; ein bei Ziel −0,3, aus bei Ziel +0,6. Handbedienung → 3 h Pause (Moduswechsel hebt sie auf). Kühlen/Entfeuchten wird nie angefasst. Einstellungen im Dashboard „Zuhause“ → Übersicht → Klimaanlage Lukas → Automatik (mit Verlauf Gerätefühler / Schrank / Bett). Anwesenheit aller Personen nur über die FRITZ!Box-WLAN-Tracker (Lukas `device_tracker.iphone_2`, Jonas `a34_von_jonas`, Mama `a22_von_sandra`, Papa `ady_lx9`).
- **Zu warm / zu kalt:** Zimmertemperatur 15 min über `input_number.klima_hitze_schwelle` (26 °C; bei > 300 W Einspeisung (Überschuss Balkonkraftwerk, max. 800 W) 2 °C früher) bzw. unter `input_number.klima_kaelte_schwelle` (17 °C), Lukas zuhause, tagsüber → Hinweis mit Taste „Kühlen 23 °C“ / „Heizen 21 °C“ (`mobile_app_notification_action`), höchstens alle 3 h.
- **Unwetterwarnung** (DWD ab Stufe 2), **Homeserver auf Akku** (< 40 % / < 15 %), **Toner < 10 %**, **Überlast Stromzähler**.
- Licht beim Kommen/Gehen/Schlafen macht weiterhin die Hue-Bridge. Außentemperatur wird noch nicht genutzt (Sensor liegt drinnen).

## Spritpreise (Tankerkönig)

- Integration **Tankerkönig** in der HA-Oberfläche (API-Schlüssel von https://onboarding.tankerkoenig.de, steht nur in `.storage`). Standort 49,12 / 12,07, Radius 12 km, damit alle 5 Tankstellen erreichbar sind.
- Unsere 5 Tankstellen und Entitäts-IDs (`sensor.sprit_<kürzel>_diesel` / `_super_e5` / `_super_e10`, `binary_sensor.sprit_<kürzel>_geoeffnet`):
  `diesenbach` = AVIA An der Hasler Zell 3, Regenstauf (Hagebaumarkt, hier tanken wir meistens), `esso` = Esso Regensburger Str. 30, Regenstauf, `regensburg` = JET Nordgaustr. 1, Regensburg (auf dem Weg nach Regensburg), `burglengenfeld` = Leu Energie Oberer Mühlweg 12, Burglengenfeld, `zeitlarn` = AVIA Hauptstraße 11, Zeitlarn. Nach einer Neueinrichtung die Entitäten wieder so umbenennen; die Liste mit Anzeige- und Kurznamen (Startseite: Hagebau, Esso, JET, BUL, Zeitlarn) steht in `custom_templates/sprit.jinja` (`TANKSTELLEN`). Preise auf dem Display mit 2 Nachkommastellen, aufgerundet (Makro `preis`); in den Dashboards Anzeigegenauigkeit 2 Stellen.
- [sprit.yaml](homeassistant/config/sprit.yaml): Display-Daten, `sensor.sprit_guenstigster_diesel` / `_super_e5` (günstigste geöffnete Tankstelle, Name im Attribut `tankstelle`; Makro in `custom_templates/sprit.jinja`). Die Preise gehen auch nach InfluxDB (`sensor.sprit_*`).
- Dashboard „Zuhause“ → Übersicht → Bereich „Spritpreise“.
- **Nutzungsbedingungen Tankerkönig:** Der Schlüssel darf nie ins Repo/auf GitHub (auch nicht der Demo-Schlüssel). Abfragen höchstens alle 5 min, alle Tankstellen in einem Aufruf (die HA-Integration fragt alle 30 min per `prices.php` ab, passt). Namensnennung „tankerkoenig.de, CC BY 4.0“ steht auf der Display-Seite Sprit und im Dashboard. Bei Problemen mit dem Schlüssel Tankerkönig kontaktieren, keinen zweiten beantragen.

## Tailscale, Uptime Kuma, AdGuard

- **Zugangsdaten** (nicht im Repo, nur für den Besitzer lesbar): `uptime-kuma/.kuma-login`, `adguard/.adguard-login`.
- **Tailscale:** Anmeldung einmalig mit `docker exec tailscale tailscale up --hostname=homeserver --accept-dns=false` (Link öffnen, der Befehl wartet bis zur Bestätigung). Der Container startet `tailscaled` direkt, weil das Startskript des Images ohne Anmeldung nach 60 s neu startet und die Anmeldung dabei verloren geht. Danach sind alle Dienste von unterwegs über `http://homeserver:<port>` bzw. die Tailscale-IP `100.x.y.z` erreichbar (Tailscale-App auf dem Handy aktiv). `--accept-dns=false`, damit Tailscale die DNS-Einstellungen des Servers nicht verändert. MagicDNS ist an: voller Name `homeserver.<tailnet>.ts.net`. Seit 15.11.2026: HA-Netzwerk-URLs intern `http://192.168.178.140:8123`, extern `http://homeserver.<tailnet>.ts.net:8123` (Companion-App schaltet außerhalb des Heim-WLANs automatisch um); Homepage-[custom.js](homepage/config/custom.js) ersetzt die Heim-IP in Links durch die aufgerufene Adresse, damit die Links auch über Tailscale funktionieren. `tailscale0` hat keine firewalld-Zone → Standardzone (Ports ≥ 1025 offen). Kein Subnetz-Routing (FRITZ!Box u. a. sind unterwegs nicht erreichbar).
- **Uptime Kuma:** Monitore und Benachrichtigung wurden mit [uptime-kuma/tools/einrichten.js](uptime-kuma/tools/einrichten.js) angelegt (Anleitung im Kopf der Datei). Weitere Monitore (Homepage, AirPlay) mit [monitore-ergaenzen.js](uptime-kuma/tools/monitore-ergaenzen.js); Music Assistant hat absichtlich keinen, weil es über HA ausgeschaltet werden kann. Meldungen gehen über Home Assistant (`notify.mobile_app_iphone_lukas`) ans iPhone. Wenn Home Assistant selbst ausfällt, kommt deshalb keine Meldung an; das sieht man nur im Kuma-Dashboard. Kuma hat lesenden Zugriff auf den Docker-Socket, um Container ohne Webseite (InfluxDB, Tailscale) zu prüfen.
- **AdGuard Home:** DNS lauscht nur auf `192.168.178.140:53`, weil `systemd-resolved` schon `127.0.0.53:53` belegt. Upstream: Quad9 + Cloudflare (DNS-over-HTTPS), Namen unter `fritz.box` und Rückwärtsauflösung fragt AdGuard bei der Fritzbox. Filterlisten: AdGuard DNS filter, AdAway.
  - Im Heimnetz aktiv wird AdGuard erst über die Fritzbox: *Heimnetz → Netzwerk → Netzwerkeinstellungen → IPv4-Einstellungen → Lokaler DNS-Server* = `192.168.178.140`. Für IPv6 unter *IPv6-Einstellungen* ebenfalls den DNSv6-Server im Heimnetz setzen, sonst fragen Geräte per IPv6 an AdGuard vorbei.
  - **Wenn der Server aus ist, geht im Heimnetz kein Internet mehr** (keine Namensauflösung). Notfall: in der Fritzbox den lokalen DNS-Server wieder leeren.
  - **Pause-Knopf:** `script.werbeblocker_pausieren` ([homeassistant/config/adguard.yaml](homeassistant/config/adguard.yaml)) pausiert AdGuard für 30 Minuten über dessen API; AdGuard schaltet sich danach selbst wieder ein. Der Knopf liegt in den Dashboards „Zuhause“ und „simon42-strat“ (Übersicht → Werbeblocker) und als Schalter auf dem Wohnzimmer-Display (Seite Optionen).
  - **Schnell ausschalten:** In Home Assistant ist AdGuard eingebunden (Integration „AdGuard Home“). `switch.adguard_home_schutz` schaltet das Blocken ab; DNS läuft dann ungefiltert weiter, das Internet funktioniert normal.
  - Falls eine Seite oder App nicht mehr geht: in AdGuard unter *Abfrageprotokoll* die geblockte Adresse suchen und freigeben.

## Music Assistant

- **Eigene Musik:** der Jellyfin-Musikordner `~/medien/musik` ist nur lesend als `/media/musik` in den Container eingehängt ([docker-compose.yml](music-assistant/docker-compose.yml)) und als Quelle „Filesystem (local disk)“ eingerichtet (`filesystem_local--7PcBnyeZ`). Neue Lieder einfach in den Ordner legen – Music Assistant liest ihn regelmäßig neu ein. Fehlt der ID3-Tag *albumartist*, landet das Album unter „Various Artists“ (nur eine Warnung im Log). `musik-aussortiert` ist bewusst nicht eingebunden.

- Läuft als eigener Container (HA läuft in Docker, daher kein Add-on). Speicher auf 700 MB begrenzt, braucht ca. 200 MB.
- **An/Aus aus Home Assistant:** `switch.music_assistant` ([homeassistant/config/music_assistant.yaml](homeassistant/config/music_assistant.yaml)) schreibt `an`/`aus` in `homeassistant/config/.music-assistant-schalter`. Die systemd-Benutzer-Einheit `music-assistant-steuerung.path` bemerkt das und ruft [music-assistant/tools/steuerung.sh](music-assistant/tools/steuerung.sh) auf (`docker start/stop`). HA bekommt so keinen Docker-Zugriff.
- Einmalig einrichten (Linger ist schon aktiv, damit Benutzer-Dienste ohne Anmeldung laufen):
  ```sh
  ln -sf ~/homeserver/music-assistant/tools/music-assistant-steuerung.{path,service} ~/.config/systemd/user/
  systemctl --user daemon-reload && systemctl --user enable --now music-assistant-steuerung.path
  ```
- Ein gestoppter Container bleibt auch nach einem Neustart aus (`restart: unless-stopped`).
- Direkt nach dem Einschalten braucht MA ca. 1 min; die Display-Skripte warten bis zu 60 s auf den Lautsprecher. Das Makro `musik_player` fragt den gewählten Lautsprecher direkt ab, damit `sensor.display_musik` nach einem MA-Neustart nicht ohne Player hängen bleibt.
- Schalter im Dashboard: „Zuhause“ und „simon42-strat“, Übersicht → Abschnitt Musik (unter Werbeblocker), daneben die RAM-Auslastung des Servers.

## Musikanlage (AirPlay → Bluetooth)

- Die Musikanlage hängt an einem **Logitech BT Adapter** (`EC:81:93:9B:BD:3F`), der mit dem MacBook gekoppelt und „trusted“ ist (verbindet sich selbst wieder).
- [airplay/](airplay/) (shairport-sync, AirPlay 1 / „classic“) erscheint im Netz als Lautsprecher **„Musikanlage“**: auf dem iPhone im AirPlay-Menü und in Music Assistant. Ausgabe über PipeWire nur auf den Bluetooth-Adapter ([shairport-sync.conf](airplay/shairport-sync.conf)); ist die Anlage aus, kommt nichts aus den MacBook-Lautsprechern.
- AirPlay 2 geht nicht, weil es die Ports 319/320 bräuchte (Firewall lässt nur Ports ≥ 1025 zu).
- Bluetooth-Verbindung prüfen/neu verbinden: `bluetoothctl info EC:81:93:9B:BD:3F` / `bluetoothctl connect EC:81:93:9B:BD:3F`.
- **In HA** ([homeassistant/config/musikanlage.yaml](homeassistant/config/musikanlage.yaml)): `binary_sensor.musikanlage_bluetooth` (über BlueZ/D-Bus, alle 20 s), `script.musikanlage_neu_verbinden` (trennen, verbinden, AirPlay neu starten, Musik weiter). Taste auf dem Display (Musik → Karte „Ausgabe“, oben rechts) und im Dashboard „Zuhause“. Ist der Adapter getrennt, versucht HA alle 2 min selbst zu verbinden.
- **Wichtig:** Nach jeder neuen Bluetooth-Verbindung bleibt shairport-sync stumm (der PipeWire-Ausgang bekommt eine neue Nummer). Deshalb startet HA danach den Container `airplay` neu: `shell_command.airplay_neustart` schreibt `airplay-neustart` in die Music-Assistant-Schalter-Datei, [steuerung.sh](music-assistant/tools/steuerung.sh) macht `docker restart airplay` und schreibt wieder `an`.
- shairport-sync kündigt sich nur auf `wld0` an (`interface` in der conf). Sonst meldet Avahi den Lautsprecher auch auf den Docker-Netzen (172.x), Music Assistant verbindet sich dorthin und es kommt kein Ton.

## Müllabfuhr

- Termine im lokalen Kalender `calendar.mullabfuhr` (Restmüll, Papiertonne, Gelbe Tonne ganztägig; Umweltmobil mit Uhrzeit und Haltestelle).
- Gefüllt mit [homeassistant/tools/muellkalender.py](homeassistant/tools/muellkalender.py) aus dem AWIDO-Kalender des Landkreises. Der Landkreis veröffentlicht jeweils ein Jahr. **Einmal im Jahr (Dezember) laufen lassen:** `python3 ~/homeserver/homeassistant/tools/muellkalender.py 2028`. Doppelte Termine werden übersprungen.
- [homeassistant/config/muell.yaml](homeassistant/config/muell.yaml): Sensor `sensor.nachste_mullabfuhr` (nur Tonnen; Attribut `text`, z. B. „Restmüll morgen“) und Erinnerung um 18 Uhr aufs iPhone, wenn am nächsten Tag etwas ansteht (beim Umweltmobil mit Uhrzeiten und Orten).

## Kalender in Home Assistant

| Kalender | Art | Inhalt |
|---|---|---|
| `calendar.mullabfuhr` | lokal, per Skript gefüllt | Tonnen + Umweltmobil (nur Haltestellen in Regenstauf) |
| `calendar.geburtstage` | lokal, jährliche Termine | Familie; Erinnerung 8 Uhr |
| `calendar.formel_1` | Abo (Remote Calendar) | ECAL-Feed vom iPhone (Training, Qualifying, Rennen) |
| `calendar.motogp` | Abo (Remote Calendar) | fixtur.es `league/motogp-qualifiers.ics` |
| `calendar.fc_bayern` | Abo (Remote Calendar) | fixtur.es `bayern-munchen.ics` (Bundesliga, CL, DFB-Pokal) |
| `calendar.sport` | lokal, von Hand | Länderspiele, CL-Finale, EM 2028, Olympia, Biathlon-Weltcup/WM, Vierschanzentournee, Darts-WM – jährlich neu eintragen |
| `calendar.feiertage`, `calendar.arbeitstage` | Integrationen Holiday/Workday | Bayern |
| `calendar.familie`, `todo.aufgaben` | lokal | frei nutzbar |

## Geburtstage

- Lokaler Kalender `calendar.geburtstage`, Termine ganztägig mit „Wiederholen: jährlich“. Titel z. B. `Oma (1950)` – das Jahr in Klammern ergibt das Alter in der Nachricht.
- [homeassistant/config/geburtstage.yaml](homeassistant/config/geburtstage.yaml): Erinnerung um 8 Uhr aufs iPhone.

## JDownloader

Container `jlesage/jdownloader-2`: die normale JDownloader-Oberfläche läuft im Container und wird per Browser
(noVNC) unter http://192.168.178.140:5800 bedient – auch über Tailscale von unterwegs. Links einfach in das Fenster
einfügen (Strg+V bzw. „Links hinzufügen“). Downloads landen in `~/medien/downloads` (im Container `/output`),
Archive entpackt JDownloader selbst. Einstellungen und Linklisten liegen in `jdownloader/config/` (nicht im Repo).
Java ist auf 768 MB begrenzt (`JDOWNLOADER_MAX_MEM`), weil der Server nur 8 GB RAM hat. Optional lässt sich ein
MyJDownloader-Konto eintragen, dann geht es auch über die App/my.jdownloader.org.

**Schutz vor Schadsoftware:** bevor etwas einsortiert wird, prüft der Sortierer jedes Paket mit ClamAV
(eigenes Image aus [Dockerfile](jdownloader/sortierer/Dockerfile), weil es das offizielle ClamAV-Image nicht für
ARM64 gibt; Signaturen in `jdownloader/clamdb/`, freshclam holt sie 4× täglich). Fund in einem Video-Paket → ganzes
Paket gelöscht, in anderen Downloads nur die befallene Datei. Aus Video-Paketen werden außerdem ausführbare Dateien
(`.exe`, `.bat`, `.lnk`, `.iso`, …) gelöscht, und jedes Video muss an den ersten Bytes wirklich ein Video sein
(gefälschte `film.mkv` → Paket gelöscht). Jeder Fund kommt über Home Assistant als Mitteilung aufs iPhone
(`HA_TOKEN` in `jdownloader/.env`). Ohne Virensignaturen wird nichts einsortiert. Ein Scan braucht ~8 s und kurz
rund 1 GB RAM (clamscan lädt die Signaturen jedes Mal; ein dauerhaft laufender clamd bräuchte das ständig).

**Automatisch in Jellyfin:** der zweite Container `jdownloader-sortierer` ([sortieren.py](jdownloader/sortierer/sortieren.py))
schaut jede Minute in `~/medien/downloads`. Ist ein Paket 5 Minuten unverändert und lädt nichts mehr (`.part`),
verschiebt er die Videos (samt Untertiteln) so, wie Jellyfin sie erwartet, räumt den Paketordner auf und lässt
Jellyfin neu einlesen (API-Schlüssel in `jdownloader/.env`):

| Erkannt am Namen | Ziel |
|---|---|
| `S01E02` oder `1x02` | `serien/Name/Season 01/Name S01E02.mkv` (vorhandener Ordner wie „Name (2020)“ wird weiterbenutzt) |
| `[Gruppe] Name - 05 …` | `anime/Name/…` (Dateiname bleibt) |
| sonst | `filme/Titel (Jahr)/Titel (Jahr).mkv` (Titel/Jahr aus Paket- bzw. Dateiname, Release-Kürzel fallen weg) |

**YouTube:** eine Packagizer-Regel in JDownloader („YouTube → youtube-Ordner (Homeserver)“, in
`config/cfg/…PackagizerSettings.rulelist.json`) legt alles von YouTube nach `downloads/youtube/<Kanal>`.
YouTube-Einstellungen in `config/cfg/plugins/youtube/` (nur bei gestopptem Container ändern, sonst überschreibt
JDownloader sie): Dateiname `*VIDEO_NAME* [*VIDEO_ID*].*EXT*`, Paket = `*CHANNEL_NAME*`, höchstens 1080p, nur H.264
(AV1/VP9 gesperrt – laufen nicht auf jedem Fernseher), automatisch nur das Video (Ton, Bild, Beschreibung,
Untertitel abgeschaltet; im LinkGrabber weiter von Hand wählbar). Der Sortierer
holt damit von der YouTube-Seite Kanal, Datum, Beschreibung, Vorschaubild (maxres) und Kanalbild und legt ab:
`~/medien/youtube/<Kanal>/Season <Jahr>/<Datum> - <Titel>.mp4` + `.nfo` + `-thumb.jpg`, im Kanalordner
`tvshow.nfo`, `poster.jpg` (Kanalbild), `fanart.jpg`. Jellyfin-Bibliothek **„YouTube“** (Serien-Typ, ohne
Internet-Metadaten): Kanal = Serie, Jahr = Staffel. Nur-Ton-Downloads (MP3/M4A) bleiben in `downloads/youtube`.
Hinweis: YouTubes Nutzungsbedingungen erlauben Herunterladen eigentlich nur über YouTube selbst.

Wird falsch geraten, im LinkGrabber als Speicherort einen Unterordner wählen: `…/filme`, `…/serien` oder `…/anime`
erzwingt die Art (z. B. Anime ohne `[Gruppe]`, oder Serien ohne Folgennummer). Gibt es das Ziel schon, bleibt die
Datei liegen. Andere Downloads (keine Videos) bleiben einfach in `~/medien/downloads`. Protokoll:
`docker logs jdownloader-sortierer`. Ausprobieren, wie ein Name einsortiert würde:
`python3 jdownloader/sortierer/sortieren.py --test "Name.S01E02.1080p.mkv"`.
Auf der Platte sind nur noch gut 30 GB frei – große Downloads im Blick behalten.

## ARD Mediathek in Jellyfin

Plugin **„Mediathek Downloader“** ([MediathekViewDL](https://github.com/CatNoir2006/jellyfin-plugin-MediathekViewDL),
GPL-3.0, Version 0.8.4.0 für Jellyfin 12; Plugin-Quelle
`https://raw.githubusercontent.com/CatNoir2006/jellyfin-plugin-manifest/main/manifest.json`). Vor der Installation
durchgesehen (Dezember 2026): Verbindungen nur zu mediathekviewweb.de, ARD/ZDF-Servern (feste Domainliste, nur
HTTPS) und api.zapp.mediathekview.de; startet nur Jellyfins eigenes ffmpeg; löscht nur eigene `.mvdl-tmp`-Dateien
(und tote `.strm`, abgeschaltet); alle Plugin-Funktionen nur für Admins; Release wird öffentlich per GitHub Actions
gebaut, Jellyfin prüft die Prüfsumme.

- **Stöbern und anschauen (alle Konten, ohne Download):** in den Jellyfin-Apps unter *Kanäle* →
  **„Mediathek (Virtual)“** → Sendung → Folge wählen → spielt direkt vom ARD/ZDF-Server. Sendungen: ARD Tatort,
  Hubert ohne Staller; ZDF Spielfilme, Die Rosenheim-Cops, Der Bergdoktor, Die Chefin, SOKO-Krimis, Notruf
  Hafenkante, Das Traumschiff, Herzkino, Bares für Rares, Wetten, dass..? (ZDF-Abos mit Kriterium Sender = ZDF).
  Der Kanal hat keine Bilder – das Plugin liefert keine (die MediathekView-Daten enthalten keine).
  Das sind „virtuelle Abos“ (Dashboard → Plugins → Mediathek Downloader → Abo Verwaltung); sie laden nachweislich
  nichts herunter. Weitere Sendungen dort als *virtuelles* Abo hinzufügen.
- **Einzeln herunterladen (nur Admin):** Dashboard → Plugins → Mediathek Downloader → *Suche* → „Direkt-Download“.
  Serien landen in `~/medien/mediathek` (Bibliothek „Mediathek“), Spielfilme in `~/medien/mediathek-filme`
  (zweiter Ordner der Bibliothek „Filme“). Nur diese zwei Ordner sind für Jellyfin beschreibbar, der Rest von
  `~/medien` bleibt nur lesbar ([docker-compose.yml](jellyfin/docker-compose.yml)). Mindestens 20 GB bleiben frei.
- **Kein automatisches Herunterladen:** es gibt keine normalen Abos, und der geplante Task „Mediathek
  Abo-Downloader“ hat keinen Zeitplan mehr (Dashboard → Geplante Aufgaben).

- **Bilder in der Bibliothek „Mediathek“:** Serien und Staffeln holen Infos und Bilder von TMDb (Poster, Logo,
  Hintergrund), Folgen dagegen nicht – die behalten Titel/Beschreibung aus der Mediathek (`.nfo`) und ein Standbild.
  Wird eine Serie falsch erkannt: Serie → ⋮ → *Identifizieren*.

Plugin-Einstellungen liegen in `jellyfin/config/plugins/configurations/` (nicht im Repo). Testfolgen von vorher:
Tatort „4 Finger“ (`~/medien/mediathek/Tatort/`) und Hubert ohne Staller S14E01 (`~/medien/serien/`).

## Jellyfin-Optik (Fanart, Media Bar)

Vom Benutzer per Klick installiert (Auto-Modus blockiert Fremd-Plugins), vorher durchgesehen:

- **Fanart** (offizieller Katalog): zusätzliche Bilder (Logos, Banner, Hintergründe) für Filme, Serien, Staffeln und
  Musik – in allen Bibliotheken als Bildquelle **nach** TMDb eingetragen.
- **Media Bar** + **File Transformation** (Plugin-Quelle `https://www.iamparadox.dev/jellyfin/plugins/manifest.json`):
  großes Banner mit Hintergrundbild und Logo oben auf der Startseite (Web und Apps, die die Weboberfläche nutzen).
  Skript kommt eingebettet vom eigenen Server (`/MediaBar/slideshowpure.js`). **Trailer aus** (`EnableTrailers:
  false`), sonst lädt der Browser YouTube-Code; der SponsorBlock-Abruf ist standardmäßig aus.

Fehlende Bilder nachladen: Bibliothek → ⋮ → *Metadaten aktualisieren* → „Fehlende Bilder suchen“.

## Jellyfin-Plugins und Homepage

**Jellyfin-Plugins:** Intro Skipper, Segment Editor (beide aus der Quelle `https://manifest.intro-skipper.org/manifest.json`,
in Jellyfin als Plugin-Repository eingetragen), Playback Reporting, TMDb Box Sets, Open Subtitles, AniList, Mediathek Downloader,
Fanart, Media Bar, File Transformation.
Gekaufte iTunes-Filme (.m4v mit Apple-Kopierschutz, im Protokoll `drmi`/`drms`) kann Jellyfin nicht abspielen. Open Subtitles braucht ein kostenloses Konto auf opensubtitles.com (Dashboard → Plugins → Open Subtitles).
Plugins liegen in `jellyfin/config/plugins/` (nicht im Repo), Updates über Dashboard → Plugins.

**Homepage** (`homepage/`): Konfiguration in `homepage/config/*.yaml`, Zugangsdaten für die Widgets in `homepage/.env`
(Vorlage `.env.example`). Der HA-Token heißt in Home Assistant „Homepage“. Für das Jellyfin-Widget einen API-Schlüssel
in Jellyfin anlegen (Dashboard → API-Schlüssel), in `.env` eintragen und `docker compose up -d` im Ordner ausführen. Jellyfin 12 braucht im Widget `version: 2` (neue Anmeldung per Header).

## Home-Assistant-Dashboards sichern

Dashboards, die in der Oberfläche bearbeitet werden, speichert HA in `.storage`. Zum Sichern:

```sh
~/homeserver/homeassistant/tools/dashboards-sichern.sh
cd ~/homeserver && git add -A && git commit -m "Dashboards gesichert" && git push
```

## Bekannte harmlose Meldungen

- **`fs-verity … FILE CORRUPTED!`** im Systemprotokoll (`journalctl -p err`): kein Festplattenschaden. Der Asahi-Kernel nutzt 16-KB-Speicherseiten, containerd (Docker) schützt Image-Dateien mit fs-verity in 4-KB-Blöcken; die Prüfung liest dabei Nullen (der „real_hash“ ist immer der SHA-256 eines leeren 4-KB-Blocks, `ad7facb2…`). Die Container laufen normal.
- **ESPHome-Dashboard in HA:** absichtlich nicht verknüpft (das Dashboard hat ein Passwort, das HA dort nicht kann). Der alte Eintrag vom Raspberry-Add-on (Port 63824) wurde aus `.storage/esphome.dashboard` entfernt. Firmware-Updates fürs Display laufen über das ESPHome-Dashboard selbst.

## Systemeinstellungen außerhalb des Repos

Diese Einstellungen liegen im System des MacBooks, nicht in diesem Repo. Bei einer Neuinstallation müssen sie von Hand wiederholt werden (alles mit `sudo`).

**Ohne Oberfläche (KDE abgeschaltet, nicht deinstalliert) und Bildschirm aus** (seit 13.11.2026, spart ~250–300 MB RAM)

```sh
sudo systemctl set-default multi-user.target
# /etc/systemd/system/bildschirm-aus.service (oneshot, WantedBy=multi-user.target,
# After=systemd-backlight@backlight:apple-panel-bl.service):
#   ExecStart=/bin/sh -c 'echo 0 > /sys/class/backlight/apple-panel-bl/brightness; echo 4 > /sys/class/backlight/apple-panel-bl/bl_power; true'
sudo systemctl enable bildschirm-aus.service
# KDE zurück: einmalig  sudo systemctl isolate graphical.target
#             dauerhaft sudo systemctl set-default graphical.target && sudo systemctl disable bildschirm-aus
```

Ohne Anmeldung am Bildschirm schaltet WirePlumber Bluetooth-Ton ab (bluetoothd: `a2dp-sink … Protocol not available`). Abhilfe (ohne sudo), `~/.config/wireplumber/wireplumber.conf.d/51-bluetooth-ohne-anmeldung.conf`:

```
wireplumber.profiles = { main = { monitor.bluez.seat-monitoring = disabled } }
```

danach `systemctl --user restart wireplumber`. Dazu muss Linger an sein (`loginctl enable-linger $USER`, ist es).

**Dauerbetrieb mit zugeklapptem Deckel**

```sh
sudo mkdir -p /etc/systemd/logind.conf.d
sudo tee /etc/systemd/logind.conf.d/10-homeserver.conf <<'EOF'
[Login]
HandleLidSwitch=ignore
HandleLidSwitchExternalPower=ignore
HandleLidSwitchDocked=ignore
EOF
sudo systemctl reload systemd-logind
sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target suspend-then-hibernate.target
```

In KDE (Energieverwaltung) zusätzlich für Netzbetrieb, Akku und niedrigen Akku: Deckel = „Bildschirm ausschalten“, kein automatischer Standby.

**Akku schonen: Ladelimit 80 %**

```sh
echo 'ACTION=="add|change", SUBSYSTEM=="power_supply", KERNEL=="macsmc-battery", ATTR{charge_control_end_threshold}="80"' \
  | sudo tee /etc/udev/rules.d/90-battery-charge-limit.rules
sudo udevadm control --reload
echo 80 | sudo tee /sys/class/power_supply/macsmc-battery/charge_control_end_threshold
```

**Anker-USB-C-Hub: Stromsparmodus aus**

Der MacBook-Hub von Anker (zwei USB-C-Stecker, belegt beide Ports) hängt am Server. Daran stecken der Zigbee-Stick und das Ladekabel. Laden über den PD-Anschluss des Hubs funktioniert, USB-3-Geräte laufen mit 5 Gbit/s. HDMI am Hub geht unter Asahi nicht.

Problem unter Asahi: Linux schickt den USB-2-Teil des Hubs (`291a:0020`) schlafen, wenn nichts daran hängt, und weckt ihn beim Einstecken nicht wieder auf. Langsame Geräte wie der Zigbee-Stick sind dann unsichtbar (USB-Sticks laufen über den USB-3-Teil und gehen trotzdem). Lösung: Stromsparmodus für alle Anker-Hubs (Hersteller-ID `291a`) aus.

```sh
echo 'ACTION=="add", SUBSYSTEM=="usb", ATTR{idVendor}=="291a", TEST=="power/control", ATTR{power/control}="on"' \
  | sudo tee /etc/udev/rules.d/50-anker-hub-kein-schlaf.rules
sudo udevadm control --reload
```

Prüfen: `cat /sys/bus/usb/devices/1-1/power/control` muss `on` zeigen. Wurde der Zigbee-Stick im laufenden Betrieb umgesteckt und Zigbee bleibt „nicht verfügbar“: in Home Assistant die ZHA-Integration neu laden. Nach einem Neustart klappt das von allein (getestet am 24.11.2026). Tipp: Zigbee-Stick mit kurzer USB-Verlängerung anschließen, USB-3-Geräte direkt daneben stören den Funk.

**Unnötige Dienste aus (spart RAM)**

```sh
sudo systemctl disable --now ModemManager abrtd abrt-journal-core abrt-oops abrt-xorg
balooctl6 disable
```

Außerdem im KDE-Autostart ausgeblendet: Kalender-Erinnerungen, Discover-Update-Hinweise, Xwayland-Videobrücke (Datei mit `Hidden=true` in `~/.config/autostart/`).

**Was die Compose-Dateien voraussetzen**

- Home Assistant läuft mit `security_opt: label=disable` und `cap_add: NET_ADMIN, NET_RAW` und bindet `/run/dbus` ein. Das ist nötig für Bluetooth (Shelly-BLU-Sensoren).
- Der Zigbee-Stick wird unter seinem `/dev/serial/by-id/...`-Pfad durchgereicht. Die ZHA-Konfiguration erwartet genau diesen Pfad.
- Der Sensor „Homeserver Leistung“ liest den Stromverbrauch des MacBooks aus `/sys/class/hwmon` (`AC Input Power`).

## Wichtige Details zu Home Assistant

- **Entitäten-Namen:** `sensor.<raum>_temperatur` / `_luftfeuchtigkeit`, Stromzähler `sensor.strom_phase_a_leistung` / `_bezug` / `_einspeisung`.
- **Zwei Hausanschlüsse, zwei Zähler:** (1) **Hauptzähler**: Haus mit allen Verbrauchern (auch Wärmepumpe) und dem Balkonkraftwerk (max. 800 W) – den misst der Shelly EM3. Die gemessene Einspeisung ist also nur der Überschuss des Balkonkraftwerks. (2) **Eigener Zähler für die große PV-Anlage** (Power-One Aurora im Keller) – speist komplett ein, wird (noch) nicht gemessen. Die große PV darf deshalb später **nicht** als „Solar“ ins Energie-Dashboard (sonst rechnet HA ihren Ertrag als Hausverbrauch), sondern nur als eigene Anzeige. Die Erzeugung des Balkonkraftwerks selbst wird derzeit nicht gemessen (nur der Überschuss).
- **Netzanschluss wie der echte Zähler:** Der Shelly EM3 zählt jede Phase einzeln, der Hauszähler verrechnet alle drei. Deshalb gibt es verrechnete Sensoren: `sensor.netzleistung_gesamt` (Summe der Phasen, negativ = Einspeisung), daraus `sensor.netzbezug` und `sensor.einspeisung` (kWh) sowie die Tageszähler `sensor.netzbezug_heute` / `sensor.einspeisung_heute`. Das Energie-Dashboard nutzt diese Sensoren.
- **Shelly mit eigener Meldung an HA:** Der EM3 schickt seine Werte (CoIoT) an `192.168.178.140:5683`. Batterie-Shellys (H&T) müssen ebenfalls auf diese Adresse zeigen.
- **Datenbank:** HA speichert Details 10 Tage (Stundenwerte dauerhaft). Langzeitdaten liegen in InfluxDB (`messdaten/`): Bucket `ha_roh` 30 Tage, `ha_langzeit` dauerhaft mit Minutenmitteln (Task „Minutenmittel“).
- **API-Zugang für Skripte:** Langlebiges Token in `homeassistant/.ha-token` (nicht im Repo, nur für den Besitzer lesbar).

## Neu aufsetzen

1. Repo nach `~/homeserver` klonen.
2. In jedem Ordner `.env.example` → `.env` bzw. `secrets.example.yaml` → `secrets.yaml` kopieren und ausfüllen.
3. Die [Systemeinstellungen](#systemeinstellungen-außerhalb-des-repos) wiederholen.
4. Home Assistant aus dem letzten HA-Backup wiederherstellen (enthält `.storage`, Datenbank, Zigbee).
5. In jedem Ordner `docker compose up -d`.

**Achtung:** Die InfluxDB- und Grafana-Daten (`messdaten/influxdb/data`, `messdaten/grafana/data`) sind in keinem Backup enthalten. Sie sollten mitgesichert werden, sobald eine externe Platte da ist.
