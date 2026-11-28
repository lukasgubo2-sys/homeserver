# Erzeugt die Display-Konfiguration (mehrseitiges Layout).
# Aufruf: python3 tools/gen_display_yaml.py config/wohnzimmer-display.yaml
import sys
ROOMS = [  # (id, Anzeigename) - Reihenfolge = Klima-Seite
    ('wohnzimmer', 'Wohnzimmer'), ('aussen', 'Außen'), ('lukas_wohnzimmer', 'Lukas Wohnzimmer'),
    ('elternschlafzimmer', 'Eltern'), ('bad', 'Bad')]
HOME_ROOMS = ['wohnzimmer', 'aussen']   # nur diese auf der Startseite
# Temperatur-Sensor abweichend von sensor.<raum>_temperatur: Außen = Fühler der Wärmepumpe (der Zigbee-Sensor liegt drinnen)
TEMP_ENT = {'aussen': 'sensor.waermepumpe_aussentemperatur'}
WICONS = ['F0599', 'F0594', 'F0595', 'F0590', 'F0591', 'F0592', 'F0593', 'F067E', 'F0596', 'F0597', 'F0598',
          'F067F', 'F059D', 'F059E', 'F05D6']
# Symbole 30 px: Navigation, Kalender-Kategorien, kleine Musik-Tasten
NAVICONS = ['F02DC', 'F140B', 'F050F', 'F0595', 'F0493', 'F0D90', 'F00ED', 'F075A',
            'F0A7A', 'F00EB', 'F0538', 'F023C', 'F037C', 'F04B8', 'F1056',
            'F040A', 'F03E4', 'F04AD', 'F057E', 'F0581', 'F0370', 'F0CB8', 'F004D', 'F04C3', 'F02D1', 'F0425',
            'F05A9', 'F02F9', 'F049D', 'F0411',   # WLAN, Fotos, Zufall, Playlist abspielen
            'F0335', 'F0336', 'F1107', 'F042A', 'F048B', 'F05AA', 'F05E0', 'F0028',   # Licht, Steckdose, Drucker, Server, Hinweise
            'F0298', 'F0439', 'F072A',   # Tankstelle, Radio, Waschmaschine
            'F0717', 'F0238', 'F006A', 'F058E', 'F0210', 'F001B', 'F0415', 'F0374',   # Klimaanlage
            'F1A43', 'F0438', 'F1AAF', 'F0F92', 'F012A',   # Wärmepumpe, Heizkörper, Fußbodenheizung, Warmwasser, Verlauf
            'F070D', 'F19A1', 'F058C', 'F0908', 'F0DD2', 'F0D80', 'F04DB', 'F009E', 'F06CC', 'F0917', 'F04B2', 'F05B7']   # Saugroboter: Roboter, Saugen, Wischen, beides, EG, 1. OG, Stopp, Suchen, Absaugen, Trocknen, Nicht stören, Mehr
CTLICONS = ['F049D', 'F049E', 'F04AE', 'F04AD', 'F0456', 'F0457', 'F0458', 'F040A', 'F03E4']   # Musik-Bedienung 40 px
BIGICONS = WICONS + ['F040A', 'F03E4', 'F075A']                              # 56 px: Wetter + Play/Pause/Note
GRAY, BLUE, ORANGE, GREEN, TEMP, CARD = '0x9AA4AD', '0x64B5F6', '0xFFA726', '0x66BB6A', '0xFF8A65', '0x1A2026'
ACCENT, LIGHT, DIM, WHITE = '0xF9A825', '0xC5CAD0', '0x5F6B75', '0xE8EAED'
PLAYER = "!lambda 'return id(m_player).state;'"   # aktiver Lautsprecher fuer HA-Aktionen

def g(cps): return '[' + ', '.join(f'"\\U000{c}"' for c in cps) + ']'
def ind(s, n): return '\n'.join((' ' * n + l) if l.strip() else l for l in s.split('\n'))

TEMP_FMT = "!lambda 'return std::isnan(x) ? std::string(\"--\") : str_sprintf(\"%.1f°\", x);'"
HUM_FMT = "!lambda 'return std::isnan(x) ? std::string(\"\") : str_sprintf(\"%.0f %% Feuchte\", x);'"

def lbl(x, y, text, font=None, color=None, id=None, extra=''):
    s = f"- label:\n"
    if id: s += f"    id: {id}\n"
    s += f"    x: {x}\n    y: {y}\n"
    if font: s += f"    text_font: {font}\n"
    if color: s += f"    text_color: {color}\n"
    if extra: s += extra
    s += f"    text: {text}\n"
    return s

def card(x, y, w, h, widgets, id=None, click=None):
    s = "- obj:\n"
    if id: s += f"    id: {id}\n"
    s += f"    styles: card\n    x: {x}\n    y: {y}\n    width: {w}\n    height: {h}\n"
    if click:
        s += "    pressed:\n      bg_color: 0x27313A\n    on_click:\n" + ind(click, 6) + "\n"
    else:
        s += "    clickable: false\n"
    s += "    widgets:\n" + ind(''.join(widgets).rstrip('\n'), 6) + "\n"
    return s

def goto_room(i):
    return f"- lambda: id(raum_idx) = {i};\n- lvgl.page.show: raum"   # zeichnet beim Laden der Seite

def axis(y, w, x0=13, ids=(None, None)):
    return [lbl(x0, y, '"-24 h"', color=GRAY, id=ids[0]),
            lbl(x0 + w // 2 - 60, y, '"-12 h"', color=GRAY, id=ids[1], extra="    width: 120\n    text_align: CENTER\n"),
            lbl(x0 + w - 44, y, '"jetzt"', color=GRAY)]

def zeit_buttons(suffix):
    """Umschalter 24 Stunden / 7 Tage oben rechts auf einer Detailseite (alle teilen id(woche))."""
    out = []
    for bid, txt, x, chk, w in ((f'btn_24h{suffix}', '24 Stunden', 505, 'true', 'false'), (f'btn_7d{suffix}', '7 Tage', 650, 'false', 'true')):
        out.append(f"""- button:
    id: {bid}
    x: {x}
    y: 8
    width: 135
    height: 52
    state:
      checked: {chk}
    on_click:
      - script.execute:
          id: zeitraum_setzen
          w: {w}
    widgets:
      - label:
          align: CENTER
          text_font: font_m
          text: "{txt}"
""")
    return out

NAV_IDS = 'nav_energie, nav_klima, nav_kalender, nav_home, nav_musik, nav_wetter, nav_display'
SEITE = {'home': 0, 'musik': 1, 'songtext': 2, 'kalender': 3, 'playlists': 4, 'diashow': 5, 'gast': 6,
         'playlist': 7, 'haus': 8, 'raum': 10, 'energie_netz': 11, 'energie_phasen': 12, 'heizung_verlauf': 13, 'waesche': 14}   # sonst 9

def nav_onload(active, page='', extra=''):
    return ("    on_load:\n"
            "      - lambda: |-\n"
            "          id(auf_home) = " + ('true' if active == 'nav_home' else 'false') + ";\n"
            f"          id(seite) = {SEITE.get(page, 9)};\n" + extra +
            f"      - lvgl.widget.update:\n          id: [{NAV_IDS}]\n"
            "          state:\n            checked: false\n"
            f"      - lvgl.widget.update:\n          id: {active}\n          state:\n            checked: true\n")

def ha(action, **data):
    """Home-Assistant-Aktion; Werte als YAML-Text (auch !lambda)."""
    s = f"- homeassistant.action:\n    action: {action}\n"
    if data:
        s += "    data:\n" + ''.join(f"      {k}: {v}\n" for k, v in data.items())
    return s

def icon_btn(id, x, y, w, h, icon, font, click, lbl_id=None, color=None, style=''):
    s = f"- button:\n    id: {id}\n    x: {x}\n    y: {y}\n    width: {w}\n    height: {h}\n{style}"
    s += "    on_click:\n" + ind(click.rstrip('\n'), 6) + "\n"
    s += "    widgets:\n      - label:\n"
    if lbl_id: s += f"          id: {lbl_id}\n"
    s += f"          align: CENTER\n          text_font: {font}\n"
    if color: s += f"          text_color: {color}\n"
    s += f"          text: \"\\U000{icon}\"\n"
    return s

def hide(*ids):
    return ''.join(f"lv_obj_add_flag(id({i}), LV_OBJ_FLAG_HIDDEN); " for i in ids)

def show(*ids):
    return ''.join(f"lv_obj_remove_flag(id({i}), LV_OBJ_FLAG_HIDDEN); " for i in ids)

out = []
P = out.append
P("""# Wohnzimmer-Display: Waveshare ESP32-S3-Touch-LCD-7 (800x480, GT911-Touch, CH422G)
# Updates per WLAN aus dem ESPHome-Dashboard (http://192.168.178.140:6052), Notfall: USB an "UART1".
# Seiten: Start, Energie (+ Detail Bezug/Einspeisung, Detail Phasen), Klima (+ Raum-Detail, Klimaanlage, Heizung/Wärmepumpe + Verlauf),
# Kalender, Musik (+ Songtext, Playlists), Wetter, Optionen. Detailseiten mit Umschalter 24 Stunden / 7 Tage.
# Daten aus Home Assistant: Verlaeufe/Wetter display.yaml, Musik display_musik.yaml,
# Kalender display_kalender.yaml (alle in ~/homeserver/homeassistant/config/).
# Zeichenfunktionen (Graphen, Monatsansicht) und Songtext-Logik stehen in display_helpers.h.
# Diese Datei wird erzeugt: python3 tools/gen_display_yaml.py config/wohnzimmer-display.yaml
substitutions:
  name: wohnzimmer-display
  friendly_name: Wohnzimmer Display

esphome:
  name: ${name}
  friendly_name: ${friendly_name}
  min_version: 2026.10.0
  includes:
    - display_helpers.h
  on_boot:
    priority: -100
    then:
      - script.execute: update_clock

esp32:
  board: esp32-s3-devkitc-1
  flash_size: 16MB
  framework:
    type: esp-idf
    sdkconfig_options:
      CONFIG_ESP32S3_DATA_CACHE_64KB: "y"
      CONFIG_SPIRAM_FETCH_INSTRUCTIONS: "y"
      CONFIG_SPIRAM_RODATA: "y"

psram:
  mode: octal
  speed: 80MHz

logger:
  hardware_uart: UART0   # Buchse "UART1" am Display (USB-Seriell-Chip) -> Improv/WLAN-Eingabe dort

api:
  encryption:
    key: !secret api_key

ota:
  - platform: esphome
    encryption: {}    # nutzt den api-Schluessel

# Kein WLAN-Passwort in dieser Datei: es wurde beim ersten Aufspielen per Improv eingegeben
# und ist auf dem Geraet gespeichert. Notfalls oeffnet das Display einen eigenen Hotspot.
wifi:
  id: wlan
  ap:
    ssid: "Wohnzimmer-Display"
    password: !secret ap_password

captive_portal:
improv_serial:
debug:
  update_interval: 120s

# Cover-Bilder der Musik (Adresse kommt aus Home Assistant, Spotify-Cover 300 px per http)
http_request:
  verify_ssl: false
  timeout: 8s
  watchdog_timeout: 20s   # ein haengender Download darf das Display nicht neu starten

image:
  - platform: online_image
    id: cover
    url: http://192.168.178.140:8123/
    format: AUTO
    type: RGB565
    resize: 240x240
    on_download_finished:
      # neu setzen (erst leer), damit LVGL das neue Bild im selben Speicher auch neu zeichnet
      - lambda: |-
          lv_image_set_src(id(img_cover), (const void *) nullptr);
          lv_image_set_src(id(img_cover), (const void *) id(cover)->get_lv_image_dsc());
          lv_obj_remove_flag(id(img_cover), LV_OBJ_FLAG_HIDDEN);
          lv_obj_add_flag(id(lbl_cover_ph), LV_OBJ_FLAG_HIDDEN);
    on_error:
      - script.execute: cover_weg
  # Diashow: Fotos sind in Home Assistant schon auf 800x480 umgerechnet (diashow/umwandeln.py)
  - platform: online_image
    id: foto
    url: http://192.168.178.140:8123/
    format: JPEG
    type: RGB565
    resize: 800x480
    on_download_finished:
      - lambda: |-
          lv_image_set_src(id(img_dia), (const void *) nullptr);
          lv_image_set_src(id(img_dia), (const void *) id(foto)->get_lv_image_dsc());
          lv_obj_remove_flag(id(img_dia), LV_OBJ_FLAG_HIDDEN);
          lv_obj_add_flag(id(lbl_dia_info), LV_OBJ_FLAG_HIDDEN);
  # Gast-WLAN: QR-Code von der FRITZ!Box (132 px, genau verdoppelt -> scharf)
  - platform: online_image
    id: qr
    url: http://192.168.178.140:8123/
    format: PNG
    type: RGB565
    resize: 264x264
    on_download_finished:
      - lambda: |-
          lv_image_set_src(id(img_qr), (const void *) nullptr);
          lv_image_set_src(id(img_qr), (const void *) id(qr)->get_lv_image_dsc());
          lv_obj_remove_flag(id(img_qr), LV_OBJ_FLAG_HIDDEN);

i2c:
  sda: GPIO8
  scl: GPIO9
  scan: false

ch422g:
  - id: ch422g_hub

display:
  - platform: mipi_rgb
    model: ESP32-S3-TOUCH-LCD-7-800X480
    id: main_display
    update_interval: never
    auto_clear_enabled: false
    # Hintergrundbeleuchtung (CH422G EXIO2) wird unten als eigener Schalter gesteuert
    enable_pin:
      - ch422g: ch422g_hub
        number: 6

touchscreen:
  - platform: gt911
    id: touch
    interrupt_pin: GPIO4
    reset_pin:
      ch422g: ch422g_hub
      number: 1
    # Bildschirm aus (Nacht) -> Antippen schaltet ihn wieder ein, ohne etwas auszuloesen
    on_release:
      - if:
          condition:
            switch.is_off: backlight
          then:
            - switch.turn_on: backlight

globals:
  - id: klima_soll    # Solltemperatur der Klimaanlage (wird beim Tippen sofort angezeigt)
    type: int
    initial_value: "20"
  - id: raum_idx      # welcher Raum auf der Detailseite gezeigt wird
    type: int
    initial_value: "0"
  - id: auf_home
    type: bool
    initial_value: "true"
  - id: woche         # Raum-Detail: false = 24 h, true = 7 Tage
    type: bool
    initial_value: "false"
  - id: seite         # sichtbare Seite: 0 Start, 1 Musik, 2 Songtext, 3 Kalender, 4 Playlists, 9 andere
    type: int
    initial_value: "0"
  - id: lyr_idx       # zuletzt gezeigte Songtext-Zeile (-2 = neu zeichnen)
    type: int
    initial_value: "-2"
  - id: dia_url       # Adresse des naechsten Diashow-Fotos
    type: std::string
  - id: dia_pause     # Diashow angehalten (Taste in der Leiste)
    type: bool
    initial_value: "false"
  - id: dia_seit      # millis() beim letzten Fotowechsel (0 = sofort wechseln)
    type: uint32_t
    initial_value: "0"

switch:
  # Hintergrundbeleuchtung: nur an/aus moeglich (die Platine kann nicht dimmen)
  - platform: gpio
    id: backlight
    name: Bildschirm
    icon: mdi:monitor
    pin:
      ch422g: ch422g_hub
      number: 2
    restore_mode: ALWAYS_ON
    on_turn_off:
      - lvgl.pause:
    on_turn_on:
      - lvgl.resume:
      - lambda: |-
          if (lv_display_get_default() != nullptr) lv_display_trigger_activity(nullptr);
      - lvgl.widget.redraw:
  # Nachtmodus: 22-6 Uhr geht der Bildschirm nach 30 s ohne Beruehrung aus
  - platform: template
    id: nachtmodus
    name: Nachtmodus
    icon: mdi:weather-night
    optimistic: true
    restore_mode: RESTORE_DEFAULT_ON
    on_turn_on:
      - lvgl.widget.update:
          id: sw_nacht
          state:
            checked: true
    on_turn_off:
      - lvgl.widget.update:
          id: sw_nacht
          state:
            checked: false
  # Bildschirmschoner: nach 5 min ohne Beruehrung auf der Startseite die Diashow zeigen
  - platform: template
    id: diashow_schoner
    name: Diashow als Bildschirmschoner
    icon: mdi:image-multiple
    optimistic: true
    restore_mode: RESTORE_DEFAULT_ON
    on_turn_on:
      - lvgl.widget.update:
          id: sw_dia
          state:
            checked: true
    on_turn_off:
      - lvgl.widget.update:
          id: sw_dia
          state:
            checked: false

interval:
  - interval: 2s
    then:
      # nach 2 min ohne Beruehrung zurueck zur Startseite (nicht bei laufender Musik auf Musik/Songtext)
      - if:
          condition:
            lambda: |-
              bool musik = (id(seite) == 1 || id(seite) == 2) && id(m_status).state == "playing";
              return !id(auf_home) && !musik && id(seite) != 5 && lv_display_get_inactive_time(nullptr) > 120000;
          then:
            - lvgl.page.show: home
      # Bildschirmschoner: 5 min unberuehrt auf der Startseite -> Diashow (wenn Fotos da sind)
      - if:
          condition:
            lambda: |-
              return id(diashow_schoner).state && id(seite) == 0 && id(backlight).state &&
                     !id(dia_bilder).state.empty() && lv_display_get_inactive_time(nullptr) > 300000;
          then:
            - lvgl.page.show: diashow
      # Diashow: naechstes Foto, wenn die eingestellte Zeit um ist (Sekunden aus HA)
      - if:
          condition:
            lambda: |-
              if (id(seite) != 5 || id(dia_pause) || !id(backlight).state || id(dia_bilder).state.empty()) return false;
              float s = std::isnan(id(dia_sek).state) ? 60 : id(dia_sek).state;
              return id(dia_seit) == 0 || millis() - id(dia_seit) >= (uint32_t) (s * 1000);
          then:
            - script.execute:
                id: dia_weiter
                richtung: 1
      # Diashow: Bedienleiste nach 8 s ohne Beruehrung wieder ausblenden
      - if:
          condition:
            lambda: |-
              return id(seite) == 5 && !lv_obj_has_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN) &&
                     lv_display_get_inactive_time(nullptr) > 8000;
          then:
            - script.execute:
                id: dia_leiste_zeigen
                an: false
      - if:
          condition:
            lambda: |-
              if (!id(nachtmodus).state || !id(backlight).state) return false;
              if (disp::rauch_aktiv(id(rauch).state)) return false;  // Rauchalarm: an lassen
              if (id(seite) == 2 && id(m_status).state == "playing") return false;  // Songtext mitlesen
              auto t = id(ha_time).now();
              if (!t.is_valid() || !(t.hour >= 22 || t.hour < 6)) return false;
              return lv_display_get_inactive_time(nullptr) > 30000;
          then:
            - switch.turn_off: backlight
  # Musik: Fortschrittsbalken und Songtext-Zeile (nur wenn die Seite sichtbar ist)
  - interval: 250ms
    then:
      - lambda: |-
          int s = id(seite);
          if (s != 1 && s != 2) return;
          const std::string &st = id(m_status).state;
          bool aktiv = st == "playing" || st == "paused" || st == "buffering";
          double dauer = std::isnan(id(m_dauer).state) ? 0 : id(m_dauer).state;
          double pos = disp::musik_position(st, id(m_start).state, id(m_pos).state, id(ha_time).now().timestamp);
          if (dauer > 0 && pos > dauer) pos = dauer;
          if (s == 1) {
            static std::string alt;
            lv_bar_set_value(id(bar_m), (aktiv && dauer > 0) ? (int) (pos / dauer * 1000) : 0, LV_ANIM_OFF);
            std::string p = aktiv ? disp::mmss(pos) : std::string("");
            if (p != alt) {
              alt = p;
              lv_label_set_text(id(lbl_m_pos), p.c_str());
              lv_label_set_text(id(lbl_m_dauer), (aktiv && dauer > 0) ? disp::mmss(dauer).c_str() : "");
            }
            return;
          }
          if (disp::songtext().empty()) return;
          int i = disp::songtext_index(pos);
          if (i == id(lyr_idx)) return;
          id(lyr_idx) = i;
          lv_obj_t *z[] = {id(ly_0), id(ly_1), id(ly_2), id(ly_3), id(ly_4)};
          for (int k = 0; k < 5; k++) lv_label_set_text(z[k], disp::songtext_zeile(i - 2 + k));
  - interval: 30s
    then:
      - lambda: |-
          int s = millis() / 1000;
          std::string ip = "--";
          for (auto &a : id(wlan).get_ip_addresses()) if (a.is_set() && a.is_ip4()) { char b[network::IP_ADDRESS_BUFFER_SIZE]; ip = a.str_to(b); break; }
          lv_label_set_text(id(lbl_info), str_sprintf("WLAN-Signal: %.0f dBm\\nIP-Adresse: %s", id(wlan_signal).state, ip.c_str()).c_str());
          lv_label_set_text(id(lbl_info2), str_sprintf("Läuft seit: %d Tagen %d h %d min\\nServer: RAM %.0f %% belegt",
                                                       s / 86400, (s / 3600) % 24, (s / 60) % 60, id(srv_ram).state).c_str());

time:
  - platform: homeassistant
    id: ha_time
    timezone: Europe/Berlin
    on_time_sync:
      - script.execute: update_clock
    on_time:
      - seconds: 0
        then:
          - script.execute: update_clock
      # morgens Bildschirm wieder an
      - seconds: 0
        minutes: 0
        hours: 6
        then:
          - switch.turn_on: backlight

font:
  - file: "gfonts://Roboto"
    id: font_s
    size: 18
    bpp: 4
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto"
    id: font_m
    size: 24
    bpp: 4
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto@500"
    id: font_l
    size: 38
    bpp: 4
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto@300"
    id: font_xl
    size: 64
    bpp: 4
    glyphs: "0123456789:-–. W"
  # Symbole (Material Design Icons)
  - file: &mdi
      type: web
      url: https://cdn.jsdelivr.net/npm/@mdi/font@7.4.47/fonts/materialdesignicons-webfont.ttf
    id: icon_nav
    size: 30
    bpp: 4
    glyphs: """ + g(NAVICONS) + """
  - file: *mdi
    id: icon_s
    size: 36
    bpp: 4
    glyphs: """ + g(WICONS) + """
  - file: *mdi
    id: icon_ctl
    size: 40
    bpp: 4
    glyphs: """ + g(CTLICONS) + """
  - file: *mdi
    id: icon_m
    size: 56
    bpp: 4
    glyphs: """ + g(BIGICONS) + """
  - file: *mdi
    id: icon_l
    size: 96
    bpp: 4
    glyphs: """ + g(WICONS) + """
""")

# ---------- Scripts
P("""
script:
  - id: update_clock
    then:
      - lvgl.label.update:
          id: [lbl_clock, lbl_dia_uhr]
          text: !lambda |-
            auto t = id(ha_time).now();
            if (!t.is_valid()) return std::string("--:--");
            return t.strftime("%H:%M");
      - lvgl.label.update:
          id: lbl_date
          text: !lambda |-
            static const char *const tage[] = {"Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag"};
            static const char *const monate[] = {"Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember"};
            auto t = id(ha_time).now();
            if (!t.is_valid()) return std::string("");
            char buf[48];
            snprintf(buf, sizeof(buf), "%s, %d. %s", tage[t.day_of_week - 1], t.day_of_month, monate[t.month - 1]);
            return std::string(buf);
  # Raum-Detailseite mit Daten des gewaehlten Raums fuellen
  - id: raum_zeigen
    then:
      - lambda: |-
          static const char *const namen[] = {""" + ', '.join(f'"{n}"' for _, n in ROOMS) + """};
          text_sensor::TextSensor *vt[] = {""" + ', '.join(f'id(vt_t_{r})' for r, _ in ROOMS) + """};
          text_sensor::TextSensor *vh[] = {""" + ', '.join(f'id(vt_h_{r})' for r, _ in ROOMS) + """};
          text_sensor::TextSensor *wt[] = {""" + ', '.join(f'id(vw_t_{r})' for r, _ in ROOMS) + """};
          text_sensor::TextSensor *wh[] = {""" + ', '.join(f'id(vw_h_{r})' for r, _ in ROOMS) + """};
          sensor::Sensor *st[] = {""" + ', '.join(f'id(t_{r})' for r, _ in ROOMS) + """};
          sensor::Sensor *sh[] = {""" + ', '.join(f'id(h_{r})' for r, _ in ROOMS) + """};
          if (id(seite) != 10) return;  // nur sichtbar zeichnen; beim Oeffnen zeichnet on_load
          int i = id(raum_idx);
          bool w = id(woche);
          int n = w ? 168 : 96;  // 7 Tage Stundenwerte / 24 h Viertelstundenwerte
          lv_label_set_text(id(lbl_r_name), namen[i]);
          lv_label_set_text(id(lbl_r_t_titel), w ? "Temperatur, letzte 7 Tage" : "Temperatur, letzte 24 h");
          lv_label_set_text(id(lbl_r_h_titel), w ? "Luftfeuchte, letzte 7 Tage" : "Luftfeuchte, letzte 24 h");
          for (auto *l : {id(ax_t0), id(ax_h0)}) lv_label_set_text(l, w ? "-7 Tage" : "-24 h");
          for (auto *l : {id(ax_t1), id(ax_h1)}) lv_label_set_text(l, w ? "-3,5 Tage" : "-12 h");
          float t = st[i]->state, h = sh[i]->state;
          auto a = disp::zeichne_linie(id(cv_r_t), 744, 92, disp::liste((w ? wt : vt)[i]->state), n, """ + TEMP + """, """ + CARD + """, 2.0f, 4);
          std::string s = std::isnan(t) ? std::string("") : str_sprintf("jetzt %.1f°     ", t);
          s += a.ok() ? str_sprintf("min %.1f°   max %.1f°", a.lo, a.hi) : std::string("noch keine Daten");
          lv_label_set_text(id(lbl_r_t_range), s.c_str());
          auto b = disp::zeichne_linie(id(cv_r_h), 744, 92, disp::liste((w ? wh : vh)[i]->state), n, """ + BLUE + """, """ + CARD + """, 10.0f, 4);
          s = std::isnan(h) ? std::string("") : str_sprintf("jetzt %.0f %%     ", h);
          s += b.ok() ? str_sprintf("min %.0f %%   max %.0f %%", b.lo, b.hi) : std::string("noch keine Daten");
          lv_label_set_text(id(lbl_r_h_range), s.c_str());
  # Umschalter 24 h / 7 Tage auf der Raum-Detailseite
  - id: zeitraum_setzen
    parameters:
      w: bool
    then:
      - lambda: id(woche) = w;
      - lvgl.widget.update:
          id: [btn_24h, btn_24h_n, btn_24h_p, btn_24h_w]
          state:
            checked: !lambda return !w;
      - lvgl.widget.update:
          id: [btn_7d, btn_7d_n, btn_7d_p, btn_7d_w]
          state:
            checked: !lambda return w;
      - script.execute: raum_zeigen
      - script.execute: netz_zeigen
      - script.execute: phasen_zeigen
      - script.execute: wp_verlauf_zeigen
  # Energie-Detail: Netzbezug und Einspeisung (24 h aus dem 10-min-Netzverlauf, 7 Tage stuendlich)
  - id: netz_zeigen
    then:
      - lambda: |-
          if (id(seite) != 11) return;  // nur sichtbar zeichnen; beim Oeffnen zeichnet on_load
          bool w = id(woche);
          int n = w ? 168 : 144;
          float h = w ? 1.0f : 1.0f / 6;  // Stunden je Wert
          std::vector<float> b, e, so;
          if (w) {
            b = disp::liste(id(vw_bezug).state);
            e = disp::liste(id(vw_einsp).state);
            so = disp::liste(id(vw_solar).state);
          } else {
            so = disp::liste(id(vt_solar).state);
            for (float x : disp::liste(id(vt_netz).state)) {
              b.push_back(std::isnan(x) ? NAN : fmaxf(x, 0));
              e.push_back(std::isnan(x) ? NAN : fmaxf(-x, 0));
            }
          }
          lv_label_set_text(id(lbl_n_b_titel), w ? "Netzbezug, letzte 7 Tage" : "Netzbezug, letzte 24 h");
          lv_label_set_text(id(lbl_n_e_titel), w ? "Einspeisung, letzte 7 Tage" : "Einspeisung, letzte 24 h");
          lv_label_set_text(id(lbl_n_s_titel), w ? "Balkonkraftwerk-Erzeugung, letzte 7 Tage" : "Balkonkraftwerk-Erzeugung, letzte 24 h");
          lv_label_set_text(id(ax_s0), w ? "-7 Tage" : "-24 h");
          lv_label_set_text(id(ax_s1), w ? "-3,5 Tage" : "-12 h");
          lv_obj_t *cv[] = {id(cv_n_b), id(cv_n_e), id(cv_n_s)};
          lv_obj_t *rg[] = {id(lbl_n_b_range), id(lbl_n_e_range), id(lbl_n_s_range)};
          std::vector<float> *v[] = {&b, &e, &so};
          uint32_t farbe[] = {""" + ORANGE + """, """ + GREEN + """, """ + ACCENT + """};
          for (int i = 0; i < 3; i++) {
            auto s = disp::zeichne_linie(cv[i], 744, 58, *v[i], n, farbe[i], """ + CARD + """, 300.0f, 4, true);
            auto en = disp::energie(disp::letzte(*v[i], n), h);
            lv_label_set_text(rg[i], s.ok() ? str_sprintf("%.1f kWh     max %.0f W", en.bezug, s.hi).c_str() : "noch keine Daten");
          }
  # Energie-Detail: Phasen A, B, C als Balken (positiv = Bezug, negativ = Einspeisung)
  - id: phasen_zeigen
    then:
      - lambda: |-
          if (id(seite) != 12) return;  // nur sichtbar zeichnen; beim Oeffnen zeichnet on_load
          bool w = id(woche);
          int n = w ? 168 : 144;
          float h = w ? 1.0f : 1.0f / 6;
          text_sensor::TextSensor *vt[] = {id(vt_pa), id(vt_pb), id(vt_pc)};
          text_sensor::TextSensor *vw[] = {id(vw_pa), id(vw_pb), id(vw_pc)};
          lv_obj_t *cv[] = {id(cv_pa), id(cv_pb), id(cv_pc)};
          lv_obj_t *ti[] = {id(lbl_pa_titel), id(lbl_pb_titel), id(lbl_pc_titel)};
          lv_obj_t *rg[] = {id(lbl_pa_range), id(lbl_pb_range), id(lbl_pc_range)};
          const char *name[] = {"A", "B", "C"};
          for (int i = 0; i < 3; i++) {
            auto v = disp::liste((w ? vw : vt)[i]->state);
            disp::zeichne_balken(cv[i], 744, 58, v, n, """ + ORANGE + """, """ + GREEN + """, """ + CARD + """);
            auto en = disp::energie(disp::letzte(v, n), h);
            lv_label_set_text(ti[i], str_sprintf("Phase %s, letzte %s", name[i], w ? "7 Tage" : "24 h").c_str());
            lv_label_set_text(rg[i], en.ok ? str_sprintf("Bezug %.1f kWh     Einspeisung %.1f kWh", en.bezug, en.einsp).c_str() : "noch keine Daten");
          }
          lv_label_set_text(id(ax_p0), w ? "-7 Tage" : "-24 h");
          lv_label_set_text(id(ax_p1), w ? "-3,5 Tage" : "-12 h");
""")

# ---------- Werbeblocker-Zustand aus Home Assistant
P("""
binary_sensor:
  - platform: homeassistant
    id: adguard_schutz
    entity_id: switch.adguard_home_schutz
    on_state:
      - lvgl.widget.update:
          id: sw_adguard
          state:
            checked: !lambda return x;
      - lvgl.label.update:
          id: lbl_adguard
          text: !lambda |-
            return x ? std::string("Aktiv · Ausschalten = 30 Minuten Pause")
                     : std::string("Pausiert · Einschalten mit dem Schalter");
  # Music Assistant an/aus (spart RAM auf dem Server)
  - platform: homeassistant
    id: ma_an
    entity_id: switch.music_assistant
    on_state:
      - lvgl.widget.update:
          id: sw_musik
          state:
            checked: !lambda return x;
      - script.execute: optionen_text
  # Musikanlage: Bluetooth-Adapter verbunden? / Neu-Verbinden laeuft gerade?
  - platform: homeassistant
    id: bt_an
    entity_id: binary_sensor.musikanlage_bluetooth
    on_state:
      - script.execute: bt_anzeigen
  - platform: homeassistant
    id: bt_laeuft
    entity_id: script.musikanlage_neu_verbinden
    on_state:
      - script.execute: bt_anzeigen
  # Gast-WLAN der FRITZ!Box
  - platform: homeassistant
    id: gast_an
    entity_id: switch.fritzbox_wlan_gast
    on_state:
      - lvgl.widget.update:
          id: sw_gast
          state:
            checked: !lambda return x;
      - script.execute: gast_anzeigen
      - script.execute: haus_anzeigen
""")

# ---------- Sensors
S = ["""
sensor:
  - platform: wifi_signal
    id: wlan_signal
    name: WLAN-Signal
    update_interval: 60s
  # Diagnose: Speicher und Auslastung (zeigt, ob das Display an seine Grenzen kommt)
  - platform: debug
    free:
      name: Freier Speicher intern
      entity_category: diagnostic
    block:
      name: Größter freier Block
      entity_category: diagnostic
    psram:
      name: Freier PSRAM
      entity_category: diagnostic
    loop_time:
      name: Längste Schleife
      entity_category: diagnostic
  # Diagnose: Laufzeit seit dem letzten Start (springt bei Neustart auf 0)
  - platform: uptime
    name: Laufzeit
    update_interval: 60s
  - platform: homeassistant
    id: netz
    entity_id: sensor.netzleistung_gesamt
    on_value:
      - lvgl.label.update:
          id: lbl_netz
          text:
            format: "%.0f W"
            args: [x]
      - lvgl.label.update:
          id: lbl_e_netz
          text:
            format: "%.0f W"
            args: [x]
      - if:
          condition:
            lambda: return x < 0;
          then:
            - lvgl.label.update:
                id: [lbl_netz, lbl_e_netz]
                text_color: """ + GREEN + """
            - lvgl.label.update:
                id: [lbl_netz_titel, lbl_e_netz_titel]
                text: "Einspeisung"
          else:
            - lvgl.label.update:
                id: [lbl_netz, lbl_e_netz]
                text_color: """ + ORANGE + """
            - lvgl.label.update:
                id: [lbl_netz_titel, lbl_e_netz_titel]
                text: "Netzbezug"
  - platform: homeassistant
    id: netz_mittel
    entity_id: sensor.netzleistung_mittel_10_min
    on_value:
      - lvgl.label.update:
          id: lbl_e_mittel
          text:
            format: "Ø 10 min: %.0f W"
            args: [x]
  - platform: homeassistant
    id: solar_leistung
    entity_id: sensor.balkonkraftwerk_leistung
    on_value:
      - lvgl.label.update:
          id: lbl_e_solar
          text: !lambda 'return std::isnan(x) ? std::string("--") : str_sprintf("%.0f W", x);'
  - platform: homeassistant
    id: solar_heute
    entity_id: sensor.balkonkraftwerk_heute
    on_value:
      - lvgl.label.update:
          id: lbl_e_solar_heute
          text: !lambda 'return str_sprintf("heute %.2f kWh", std::isnan(x) ? 0.0f : x);'
  - platform: homeassistant
    id: bezug_heute
    entity_id: sensor.netzbezug_heute
    on_value:
      - lvgl.label.update:
          id: [lbl_bezug, lbl_e_bezug]
          text: !lambda 'return str_sprintf("%.2f kWh", std::isnan(x) ? 0.0f : x);'
  - platform: homeassistant
    id: einspeisung_heute
    entity_id: sensor.einspeisung_heute
    on_value:
      - lvgl.label.update:
          id: lbl_einspeisung
          text: !lambda 'return str_sprintf("%.2f kWh", std::isnan(x) ? 0.0f : x);'
  - platform: homeassistant
    id: homeserver
    entity_id: sensor.homeserver_leistung
    on_value:
      - lvgl.label.update:
          id: lbl_h_srv_w
          text:
            format: "%.1f W"
            args: [x]
  - platform: homeassistant
    id: srv_ram
    entity_id: sensor.server_ram_auslastung
    on_value:
      - script.execute: optionen_text
  # Musik (sensor.display_musik)
  - platform: homeassistant
    id: m_vol
    entity_id: sensor.display_musik
    attribute: lautstaerke
    on_value:
      - script.execute: musik_anzeigen
  - platform: homeassistant
    id: m_dauer
    entity_id: sensor.display_musik
    attribute: dauer
  - platform: homeassistant
    id: m_pos
    entity_id: sensor.display_musik
    attribute: position
  # Diashow: Sekunden pro Foto (input_number in HA)
  - platform: homeassistant
    id: dia_sek
    entity_id: input_number.diashow_sekunden
    on_value:
      - script.execute: dia_takt_zeigen
"""]
for ph in 'abc':
    for q, unit in (('leistung', 'W'), ('strom', 'A'), ('spannung', 'V')):
        S.append(f"""  - platform: homeassistant
    id: p{ph}_{q}
    entity_id: sensor.strom_phase_{ph}_{q}
""")
        if q == 'leistung':
            S.append(f"""    on_value:
      - lvgl.label.update:
          id: lbl_p{ph}
          text:
            format: "%.0f W"
            args: [x]
          text_color: !lambda 'return lv_color_hex(x < 0 ? {GREEN} : 0xE8EAED);'
""")
        else:
            S.append(f"""    on_value:
      - script.execute: phase_{ph}_text
""")
for i, (r, n) in enumerate(ROOMS):
    t_ids = f'[lbl_t_{r}, lbl_k_t_{r}]' if r in HOME_ROOMS else f'lbl_k_t_{r}'
    h_ids = f'[lbl_h_{r}, lbl_k_h_{r}]' if r in HOME_ROOMS else f'lbl_k_h_{r}'
    S.append(f"""  - platform: homeassistant
    id: t_{r}
    entity_id: {TEMP_ENT.get(r, f'sensor.{r}_temperatur')}
    on_value:
      - lvgl.label.update:
          id: {t_ids}
          text: {TEMP_FMT}
      - if:
          condition:
            lambda: return id(raum_idx) == {i};
          then:
            - script.execute: raum_zeigen
  - platform: homeassistant
    id: h_{r}
    entity_id: sensor.{r}_luftfeuchtigkeit
    on_value:
      - lvgl.label.update:
          id: {h_ids}
          text: {HUM_FMT}
""")
S.append("""  - platform: homeassistant
    id: w_temp
    entity_id: weather.forecast_home
    attribute: temperature
    on_value:
      - lvgl.label.update:
          id: [lbl_w_temp, lbl_hw_temp]
          text: !lambda 'return std::isnan(x) ? std::string("--°") : str_sprintf("%.0f°", x);'
  - platform: homeassistant
    id: w_feuchte
    entity_id: weather.forecast_home
    attribute: humidity
    on_value:
      - lvgl.label.update:
          id: lbl_w_feuchte
          text:
            format: "Feuchte %.0f %%"
            args: [x]
  - platform: homeassistant
    id: w_wind
    entity_id: weather.forecast_home
    attribute: wind_speed
    on_value:
      - lvgl.label.update:
          id: lbl_w_wind
          text:
            format: "Wind %.0f km/h"
            args: [x]
""")
P(''.join(S))

# phase text scripts (A, V)
P("  # Phasen: Strom und Spannung in einer Zeile\n")
# append to script list: do via separate script block merge -> simpler: generate here as extra scripts
PH_SCRIPTS = ''.join(f"""  - id: phase_{ph}_text
    then:
      - lvgl.label.update:
          id: lbl_p{ph}_sub
          text: !lambda 'return str_sprintf("%.2f A · %.0f V", id(p{ph}_strom).state, id(p{ph}_spannung).state);'
""" for ph in 'abc')

SP = range(4)    # Lautsprecher-Tasten
PL = range(8)    # Playlist-Tasten
KL = range(7)    # Zeilen der Terminliste
KACHELN = (('muell', 'k_muell', 'Müllabfuhr'), ('geb', 'k_geb', 'Geburtstag'))   # dritte Kachel = Spritpreise
PH_SCRIPTS += """  # Musik: alle Anzeigen aus sensor.display_musik (Musik-Seite, Startseite, Songtext, Playlists)
  - id: musik_anzeigen
    then:
      - lambda: |-
          const std::string &st = id(m_status).state;
          bool aus = st == "aus", spielt = st == "playing";
          bool aktiv = spielt || st == "paused" || st == "buffering";
          const std::string &titel = id(m_titel).state, &kuenstler = id(m_kuenstler).state;
          bool hat = aktiv && !titel.empty();
          const char *zustand = spielt ? "spielt" : st == "paused" ? "pausiert" : st == "unavailable" ? "nicht erreichbar"
                                : st == "off" ? "aus" : st == "buffering" ? "lädt" : "bereit";
          std::string kopf = aus ? std::string("Music Assistant ist ausgeschaltet") : id(m_name).state + " · " + zustand;
          lv_label_set_text(id(lbl_m_player), kopf.c_str());
          lv_label_set_text(id(lbl_m_titel), hat ? titel.c_str() : aus ? "Musik ist aus" : "Nichts läuft");
          lv_label_set_text(id(lbl_m_kuenstler), hat ? kuenstler.c_str() : aus ? "" : "Playlist wählen oder am Handy starten");
          lv_label_set_text(id(lbl_m_album), hat ? id(m_album).state.c_str() : "");
          lv_label_set_text(id(lbl_s_titel), hat ? titel.c_str() : "Nichts läuft");
          lv_label_set_text(id(lbl_s_kuenstler), hat ? kuenstler.c_str() : "");
          lv_label_set_text(id(lbl_pl_ziel), (std::string("abspielen auf: ") + id(m_name).state).c_str());
          const char *pp = spielt ? "\\U000F03E4" : "\\U000F040A";
          lv_label_set_text(id(lbl_m_play), pp);
          bool sh = id(m_shuffle).state == "an";
          lv_label_set_text(id(lbl_m_shuffle), sh ? "\\U000F049D" : "\\U000F049E");
          lv_obj_set_style_text_color(id(lbl_m_shuffle), lv_color_hex(sh ? """ + ACCENT + " : " + GRAY + """), 0);
          const std::string &rp = id(m_repeat).state;
          lv_label_set_text(id(lbl_m_repeat), rp == "one" ? "\\U000F0458" : rp == "all" ? "\\U000F0456" : "\\U000F0457");
          lv_obj_set_style_text_color(id(lbl_m_repeat), lv_color_hex(rp == "off" ? """ + GRAY + " : " + ACCENT + """), 0);
          float v = id(m_vol).state;
          if (!std::isnan(v)) {
            lv_label_set_text(id(lbl_m_vol), str_sprintf("%.0f %%", v).c_str());
            lv_label_set_text(id(lbl_m_vol_icon), v < 1 ? "\\U000F0581" : "\\U000F057E");
            if (!lv_obj_has_state(id(sl_vol), LV_STATE_PRESSED)) lv_slider_set_value(id(sl_vol), (int) v, LV_ANIM_OFF);
          }
          if (aus) { """ + show('btn_m_ein') + """} else { """ + hide('btn_m_ein') + """}
          // Lautsprecher-Tasten aus "entity;Name;Zustand|..."
          auto &ids = disp::spieler_ids();
          ids.clear();
          auto sp = disp::teile(id(m_liste).state, '|');
          lv_obj_t *btn[] = {""" + ', '.join(f'id(btn_sp{i})' for i in SP) + """};
          lv_obj_t *lbl[] = {""" + ', '.join(f'id(lbl_sp{i})' for i in SP) + """};
          for (int i = 0; i < 4; i++) {
            auto f = i < (int) sp.size() ? disp::teile(sp[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 3 && !f[0].empty();
            ids.push_back(ok ? f[0] : std::string(""));
            if (!ok) { lv_obj_add_flag(btn[i], LV_OBJ_FLAG_HIDDEN); continue; }
            lv_obj_remove_flag(btn[i], LV_OBJ_FLAG_HIDDEN);
            lv_label_set_text(lbl[i], f[1].c_str());
            lv_obj_set_style_text_color(lbl[i], lv_color_hex(f[2] == "unavailable" ? """ + DIM + " : " + WHITE + """), 0);
            if (f[0] == id(m_player).state) lv_obj_add_state(btn[i], LV_STATE_CHECKED);
            else lv_obj_remove_state(btn[i], LV_STATE_CHECKED);
          }
  - id: cover_weg
    then:
      - lambda: '""" + hide('img_cover') + show('lbl_cover_ph') + """'
  - id: playlists_anzeigen
    then:
      - lambda: |-
          auto &uris = disp::playlist_uris();
          auto &namen = disp::playlist_namen();
          uris.clear();
          namen.clear();
          auto pl = disp::teile(id(m_playlists).state, '|');
          lv_obj_t *b[] = {""" + ', '.join(f'id(btn_pl{i})' for i in PL) + """};
          lv_obj_t *l[] = {""" + ', '.join(f'id(lbl_pl{i})' for i in PL) + """};
          for (int i = 0; i < 8; i++) {
            auto f = i < (int) pl.size() ? disp::teile(pl[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 2 && !f[1].empty();
            uris.push_back(ok ? f[1] : std::string(""));
            namen.push_back(ok ? f[0] : std::string(""));
            if (!ok) { lv_obj_add_flag(b[i], LV_OBJ_FLAG_HIDDEN); continue; }
            lv_obj_remove_flag(b[i], LV_OBJ_FLAG_HIDDEN);
            lv_label_set_text(l[i], f[0].c_str());
          }
  # Radio-Seite: Sender aus dem Attribut "radios" ("Name;library://radio/<id>|...")
  - id: radios_anzeigen
    then:
      - lambda: |-
          auto &uris = disp::radio_uris();
          uris.clear();
          auto r = disp::teile(id(m_radios).state, '|');
          lv_obj_t *b[] = {""" + ', '.join(f'id(btn_ra{i})' for i in PL) + """};
          lv_obj_t *l[] = {""" + ', '.join(f'id(lbl_ra{i})' for i in PL) + """};
          for (int i = 0; i < 8; i++) {
            auto f = i < (int) r.size() ? disp::teile(r[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 2 && !f[1].empty();
            uris.push_back(ok ? f[1] : std::string(""));
            if (!ok) { lv_obj_add_flag(b[i], LV_OBJ_FLAG_HIDDEN); continue; }
            lv_obj_remove_flag(b[i], LV_OBJ_FLAG_HIDDEN);
            lv_label_set_text(l[i], f[0].c_str());
          }
  # Songtext: synchron -> Zeilen im Takt (Intervall oben), sonst ganzer Text zum Scrollen
  - id: songtext_anzeigen
    then:
      - lambda: |-
          const std::string &st = id(s_status).state;
          bool sync = st == "ok" && id(s_sync).state == "ja";
          bool frei = st == "ok" && !sync;
          if (sync) disp::songtext_laden(id(s_text).state);
          else disp::songtext().clear();
          id(lyr_idx) = -2;
          lv_obj_t *z[] = {id(ly_0), id(ly_1), id(ly_2), id(ly_3), id(ly_4)};
          for (auto *l : z) lv_label_set_text(l, "");
          if (frei) {
            lv_label_set_text(id(lbl_s_frei), id(s_text).state.c_str());
            """ + show('cont_s_frei') + """
          } else {
            """ + hide('cont_s_frei') + """
          }
          if (!sync && !frei)
            lv_label_set_text(id(ly_2), st == "laedt" ? "Songtext wird geladen …" : st == "keiner" ? "Kein Songtext gefunden" : "");
  # Kalender-Seite: Monatsansicht (Zeichnen dauert etwas -> nur wenn sich Monat/Punkte aendern)
  - id: kalender_monat
    then:
      - lambda: |-
          disp::zeichne_monat(id(cv_monat), 280, 300, id(font_s)->get_lv_font(), id(k_monat).state, id(k_tage).state, """ + CARD + """);
          lv_label_set_text(id(lbl_k_monat), id(k_titel).state.c_str());
  # Kalender-Seite: Terminliste
  - id: kalender_liste
    then:
      - lambda: |-
          auto z = disp::teile(id(k_liste).state, '|');
          lv_obj_t *ic[] = {""" + ', '.join(f'id(kl{i}_icon)' for i in KL) + """};
          lv_obj_t *ti[] = {""" + ', '.join(f'id(kl{i}_titel)' for i in KL) + """};
          lv_obj_t *un[] = {""" + ', '.join(f'id(kl{i}_wann)' for i in KL) + """};
          for (int i = 0; i < 7; i++) {
            auto f = i < (int) z.size() ? disp::teile(z[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 4;
            char k = ok && !f[3].empty() ? f[3][0] : 'k';
            lv_label_set_text(ic[i], ok ? disp::kat_icon(k) : "");
            lv_obj_set_style_text_color(ic[i], lv_color_hex(disp::kat_farbe(k)), 0);
            lv_label_set_text(ti[i], ok ? f[2].c_str() : (i == 0 ? "Keine Termine" : ""));
            std::string w = ok ? f[0] + (f[1].empty() ? std::string("") : " · " + f[1] + " Uhr") : std::string("");
            lv_label_set_text(un[i], w.c_str());
          }
  # Startseite: Kacheln Muell / Geburtstag ("Haupttext|Untertext|Kategorie")
  - id: kacheln_anzeigen
    then:
      - lambda: |-
          text_sensor::TextSensor *q[] = {""" + ', '.join(f'id({s})' for _, s, _ in KACHELN) + """};
          lv_obj_t *ic[] = {""" + ', '.join(f'id(hk_{k}_icon)' for k, _, _ in KACHELN) + """};
          lv_obj_t *ha[] = {""" + ', '.join(f'id(hk_{k}_haupt)' for k, _, _ in KACHELN) + """};
          lv_obj_t *un[] = {""" + ', '.join(f'id(hk_{k}_unter)' for k, _, _ in KACHELN) + """};
          for (int i = 0; i < """ + str(len(KACHELN)) + """; i++) {
            auto f = disp::teile(q[i]->state, '|');
            bool ok = f.size() >= 3;
            char k = ok && !f[2].empty() ? f[2][0] : 'k';
            lv_label_set_text(ic[i], disp::kat_icon(k));
            lv_obj_set_style_text_color(ic[i], lv_color_hex(disp::kat_farbe(k)), 0);
            lv_label_set_text(ha[i], ok ? f[0].c_str() : "--");
            lv_label_set_text(un[i], ok ? f[1].c_str() : "");
          }
  - id: optionen_text
    then:
      - lambda: |-
          bool an = id(ma_an).state;
          std::string t = an ? str_sprintf("Läuft · Server-RAM %.0f %% belegt", id(srv_ram).state)
                             : std::string("Aus · spart etwa 200 MB RAM auf dem Server");
          lv_label_set_text(id(lbl_musik_opt), t.c_str());
  # Diashow: zufaelliges naechstes Foto (nicht dasselbe wie eben)
  # Diashow: naechstes (richtung 1) oder vorheriges (-1) Foto; gemischt, jedes Foto einmal pro Runde
  - id: dia_weiter
    parameters:
      richtung: int
    then:
      - lambda: |-
          auto b = disp::teile(id(dia_bilder).state, '|');
          id(dia_seit) = millis() | 1;
          id(dia_url).clear();
          if (b.empty() || b[0].empty()) return;
          int idx = disp::dia_index(b.size(), richtung);
          if (idx < 0) return;
          id(dia_url) = "http://192.168.178.140:8123/local/diashow/" + b[idx];
      - if:
          condition:
            lambda: return !id(dia_url).empty();
          then:
            - online_image.set_url:
                id: foto
                url: !lambda return id(dia_url);
  # Diashow-Bedienleiste ein-/ausblenden (Uhr nur ohne Leiste)
  - id: dia_leiste_zeigen
    parameters:
      an: bool
    then:
      - lambda: |-
          if (an) {
            lv_obj_remove_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN);
            lv_obj_add_flag(id(lbl_dia_uhr), LV_OBJ_FLAG_HIDDEN);
          } else {
            lv_obj_add_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN);
            lv_obj_remove_flag(id(lbl_dia_uhr), LV_OBJ_FLAG_HIDDEN);
          }
          lv_label_set_text(id(lbl_dia_pause), id(dia_pause) ? "\U000F040A" : "\U000F03E4");
      - script.execute: dia_takt_zeigen
  # Diashow: gewaehlte Zeit pro Foto markieren
  - id: dia_takt_zeigen
    then:
      - lambda: |-
          float s = std::isnan(id(dia_sek).state) ? 60 : id(dia_sek).state;
          lv_obj_t *b[] = {id(btn_dt0), id(btn_dt1), id(btn_dt2), id(btn_dt3)};
          const int w[] = {30, 60, 120, 300};
          for (int i = 0; i < 4; i++) lv_obj_set_state(b[i], LV_STATE_CHECKED, (int) s == w[i]);
  # Geoeffnete Playlist: eine Zeile je Lied (Nr., Titel, Interpret), Antippen spielt ab diesem Lied
  - id: playlist_liste
    then:
      - lambda: |-
          lv_obj_t *c = id(cont_pll);
          lv_obj_set_flex_flow(c, LV_FLEX_FLOW_COLUMN);  // Zeilen untereinander
          lv_obj_set_style_pad_row(c, 6, 0);
          lv_obj_clean(c);
          lv_obj_scroll_to_y(c, 0, LV_ANIM_OFF);
          const std::string &st = id(pl_status).state;
          int gesamt = atoi(id(pl_anzahl).state.c_str());
          auto z = disp::teile(id(pl_liste).state, '|');
          int n = (st == "ok" && !id(pl_liste).state.empty()) ? z.size() : 0;
          std::string info = st == "laedt" ? std::string("Lieder werden geladen …")
                             : st == "fehler" ? std::string("Playlist konnte nicht geladen werden")
                             : gesamt > n ? str_sprintf("%d Lieder (die ersten %d) · Lied antippen zum Abspielen", gesamt, n)
                             : str_sprintf("%d Lieder · Lied antippen zum Abspielen", n);
          lv_label_set_text(id(lbl_pll_info), info.c_str());
          const lv_font_t *fm = id(font_m)->get_lv_font(), *fs = id(font_s)->get_lv_font();
          for (int i = 0; i < n; i++) {
            if (i % 10 == 0) App.feed_wdt();  // lange Listen: Watchdog nicht ausloesen
            std::string titel = z[i], kuenstler;
            size_t p = z[i].find(" - ");
            if (p != std::string::npos) { kuenstler = z[i].substr(0, p); titel = z[i].substr(p + 3); }
            lv_obj_t *b = lv_button_create(c);
            lv_obj_set_size(b, lv_pct(100), 58);
            lv_obj_set_style_bg_color(b, lv_color_hex(""" + CARD + """), 0);
            lv_obj_set_style_bg_color(b, lv_color_hex(0x37474F), LV_STATE_PRESSED);
            lv_obj_set_style_radius(b, 12, 0);
            lv_obj_set_style_shadow_width(b, 0, 0);
            lv_obj_set_style_pad_hor(b, 14, 0);
            lv_obj_t *nr = lv_label_create(b);
            lv_label_set_text(nr, str_sprintf("%d", i + 1).c_str());
            lv_obj_set_style_text_font(nr, fs, 0);
            lv_obj_set_style_text_color(nr, lv_color_hex(""" + DIM + """), 0);
            lv_obj_align(nr, LV_ALIGN_LEFT_MID, 0, 0);
            lv_obj_t *t = lv_label_create(b);
            lv_label_set_text(t, titel.c_str());
            lv_label_set_long_mode(t, LV_LABEL_LONG_MODE_DOTS);
            lv_obj_set_width(t, 440);
            lv_obj_set_style_text_font(t, fm, 0);
            lv_obj_set_style_text_color(t, lv_color_hex(""" + WHITE + """), 0);
            lv_obj_align(t, LV_ALIGN_LEFT_MID, 44, 0);
            lv_obj_t *k = lv_label_create(b);
            lv_label_set_text(k, kuenstler.c_str());
            lv_label_set_long_mode(k, LV_LABEL_LONG_MODE_DOTS);
            lv_obj_set_width(k, 230);
            lv_obj_set_style_text_font(k, fs, 0);
            lv_obj_set_style_text_color(k, lv_color_hex(""" + GRAY + """), 0);
            lv_obj_set_style_text_align(k, LV_TEXT_ALIGN_RIGHT, 0);
            lv_obj_align(k, LV_ALIGN_RIGHT_MID, 0, 0);
            lv_obj_add_event_cb(b, [](lv_event_t *e) {
              id(titel_spielen)->execute((int) (intptr_t) lv_event_get_user_data(e));
            }, LV_EVENT_CLICKED, (void *) (intptr_t) i);
          }
  - id: titel_spielen
    parameters:
      i: int
    then:
""" + ind(ha('script.display_musik_titel_spielen', index="!lambda 'return to_string(i);'").rstrip('\n'), 6) + """
      - lvgl.page.show: musik
  # Gast-WLAN-Seite: Zustand, QR-Code nur wenn das Gast-WLAN an ist
  - id: gast_anzeigen
    then:
      - lambda: |-
          bool an = id(gast_an).state;
          lv_label_set_text(id(lbl_gast_status), an ? "Gast-WLAN ist an" : "Gast-WLAN ist aus");
          lv_label_set_text(id(lbl_gast_hinweis), an ? "QR-Code mit der Kamera des Handys scannen – das Handy verbindet sich dann von selbst."
                                                     : "Zum Einschalten den Schalter antippen. Danach erscheint rechts der QR-Code.");
          if (an) { """ + show('lbl_qr_hinweis') + hide('lbl_qr_aus') + """}
          else { """ + hide('img_qr', 'lbl_qr_hinweis') + show('lbl_qr_aus') + """}
      - if:
          condition:
            lambda: return id(gast_an).state && id(gast_bild).state.rfind("/api/", 0) == 0;
          then:
            - online_image.set_url:
                id: qr
                url: !lambda return "http://192.168.178.140:8123" + id(gast_bild).state;
"""

TONER = (('C', '0x26C6DA'), ('M', '0xEC407A'), ('Y', '0xFFEE58'), ('K', '0xBDBDBD'))
PERS = range(5)
PH_SCRIPTS += """  # Klimaanlage Lukas: Kachel auf der Klima-Seite und Seite "klimaanlage" ("Modus;Soll;Ist;Luefter;Schwenken;Eco;Boost;Schlaf;Verbindung")
  - id: klima_anzeigen
    then:
      - lambda: |-
          auto f = disp::teile(id(kl_daten).state, ';');
          bool ok = f.size() >= 9;
          std::string m = ok ? f[0] : std::string("unavailable");
          bool da = ok && m != "unavailable" && m != "unknown" && f[8] == "1";
          static const char *mods[] = {"cool", "heat", "auto", "dry", "fan_only"};
          static const char *mtxt[] = {"Kühlen", "Heizen", "Auto", "Trocknen", "Lüften"};
          static const char *mverb[] = {"Kühlt", "Heizt", "Automatik", "Entfeuchtet", "Lüftet"};
          uint32_t mfarbe[] = {""" + BLUE + """, """ + ORANGE + """, """ + GREEN + """, 0x4DD0E1, """ + LIGHT + """};
          int mi = -1;
          for (int i = 0; i < 5; i++) if (m == mods[i]) mi = i;
          if (ok && atoi(f[1].c_str()) > 0) id(klima_soll) = atoi(f[1].c_str());
          std::string ist = ok && !f[2].empty() ? f[2] + " °C" : std::string("--");
          static const char *fans[] = {"quiet", "low", "medium", "high", "turbo", "auto"};
          static const char *ftxt[] = {"Leise", "Niedrig", "Mittel", "Hoch", "Turbo", "Auto"};
          int fi = -1;
          for (int i = 0; i < 6; i++) if (ok && f[3] == fans[i]) fi = i;
          // Kachel auf der Klima-Seite
          std::string haupt = !da ? std::string("Nicht erreichbar") : mi < 0 ? std::string("Aus") : std::string(mtxt[mi]) + str_sprintf(" · %d°", id(klima_soll));
          lv_label_set_text(id(lbl_kk_haupt), haupt.c_str());
          lv_obj_set_style_text_color(id(lbl_kk_haupt), lv_color_hex(!da ? 0xEF5350 : mi < 0 ? """ + GRAY + """ : mfarbe[mi]), 0);
          std::string unter = "Raum " + ist + (fi >= 0 && mi >= 0 ? std::string(" · Lüfter ") + ftxt[fi] : std::string(""));
          lv_label_set_text(id(lbl_kk_unter), unter.c_str());
          // Seite Klimaanlage
          std::string st = !da ? std::string("Keine Verbindung zur Klimaanlage") : (mi < 0 ? std::string("Aus") : std::string(mverb[mi])) + " · Raum " + ist;
          lv_label_set_text(id(lbl_kl_status), st.c_str());
          lv_label_set_text(id(lbl_kl_soll), str_sprintf("%d", id(klima_soll)).c_str());
          lv_obj_set_style_text_color(id(lbl_kl_soll), lv_color_hex(mi < 0 ? """ + DIM + """ : """ + WHITE + """), 0);
          lv_label_set_text(id(lbl_kl_power), mi < 0 ? "Einschalten" : "Ausschalten");
          lv_obj_set_style_bg_color(id(btn_kl_power), lv_color_hex(mi < 0 ? """ + GREEN + """ : 0x3A2A2A), 0);
          lv_obj_t *mb[] = {id(btn_km0), id(btn_km1), id(btn_km2), id(btn_km3), id(btn_km4)};
          for (int i = 0; i < 5; i++) lv_obj_set_style_bg_color(mb[i], lv_color_hex(i == mi ? mfarbe[i] : 0x262D33), 0);
          lv_obj_t *fb[] = {id(btn_kf0), id(btn_kf1), id(btn_kf2), id(btn_kf3), id(btn_kf4), id(btn_kf5)};
          for (int i = 0; i < 6; i++) lv_obj_set_style_bg_color(fb[i], lv_color_hex(i == fi ? """ + ACCENT + """ : 0x262D33), 0);
          bool sw[] = {ok && f[5] == "1", ok && f[6] == "1", ok && f[7] == "1", ok && f[4] == "on"};
          lv_obj_t *sb[] = {id(btn_ks0), id(btn_ks1), id(btn_ks2), id(btn_ks3)};
          for (int i = 0; i < 4; i++) lv_obj_set_style_bg_color(sb[i], lv_color_hex(sw[i] ? """ + GREEN + """ : 0x262D33), 0);
"""
PH_SCRIPTS += """  # Seite Haus: Internet, Drucker, Server, Personen, Licht/Steckdose (sensor.display_haus)
  - id: haus_anzeigen
    then:
      - lambda: |-
          lv_label_set_text(id(lbl_h_drucker), ("Drucker · " + id(h_drucker).state).c_str());
          auto t = disp::teile(id(h_toner).state, ';');
          lv_obj_t *bar[] = {""" + ', '.join(f'id(bar_toner{i})' for i in range(4)) + """};
          lv_obj_t *lb[] = {""" + ', '.join(f'id(lbl_toner{i})' for i in range(4)) + """};
          for (int i = 0; i < 4; i++) {
            int v = i < (int) t.size() ? atoi(t[i].c_str()) : -1;
            lv_bar_set_value(bar[i], v < 0 ? 0 : v, LV_ANIM_OFF);
            lv_label_set_text(lb[i], v < 0 ? "--" : str_sprintf("%d %%", v).c_str());
            lv_obj_set_style_text_color(lb[i], lv_color_hex(v >= 0 && v <= 15 ? 0xFF7043 : """ + WHITE + """), 0);
          }
          auto s = disp::teile(id(h_server).state, ';');
          lv_obj_t *sb[] = {id(bar_srv0), id(bar_srv1), id(bar_srv2)};
          lv_obj_t *sl[] = {id(lbl_srv0), id(lbl_srv1), id(lbl_srv2)};
          for (int i = 0; i < 3; i++) {
            int v = i < (int) s.size() ? atoi(s[i].c_str()) : 0;
            lv_bar_set_value(sb[i], v, LV_ANIM_OFF);
            lv_label_set_text(sl[i], str_sprintf("%d %%", v).c_str());
            lv_obj_set_style_bg_color(sb[i], lv_color_hex(v >= 90 ? 0xEF5350 : v >= 75 ? """ + ORANGE + """ : """ + BLUE + """), LV_PART_INDICATOR);
          }
          lv_label_set_text(id(lbl_h_akku), s.size() >= 4 ? ("Akku " + s[3] + " %").c_str() : "");
          // Wer ist zuhause: Kreis gruen = zuhause, grau = weg, dunkel = kein Handy zugeordnet
          auto p = disp::teile(id(h_personen).state, '|');
          lv_obj_t *kr[] = {""" + ', '.join(f'id(obj_p{i})' for i in PERS) + """};
          lv_obj_t *in[] = {""" + ', '.join(f'id(lbl_p{i}_i)' for i in PERS) + """};
          lv_obj_t *na[] = {""" + ', '.join(f'id(lbl_p{i}_n)' for i in PERS) + """};
          for (int i = 0; i < 5; i++) {
            auto f = i < (int) p.size() ? disp::teile(p[i], ';') : std::vector<std::string>{};
            if (f.size() < 2 || f[0].empty()) { lv_obj_add_flag(kr[i], LV_OBJ_FLAG_HIDDEN); lv_label_set_text(na[i], ""); continue; }
            lv_obj_remove_flag(kr[i], LV_OBJ_FLAG_HIDDEN);
            bool da = f[1] == "home", weg = f[1] == "not_home" || (!da && f[1] != "unknown" && f[1] != "unavailable");
            lv_obj_set_style_bg_color(kr[i], lv_color_hex(da ? """ + GREEN + """ : weg ? 0x455A64 : 0x262D33), 0);
            lv_label_set_text(in[i], f[0].substr(0, 1).c_str());
            lv_obj_set_style_text_color(in[i], lv_color_hex(da || weg ? 0xFFFFFF : """ + DIM + """), 0);
            lv_label_set_text(na[i], f[0].c_str());
          }
          bool licht = id(h_licht).state == "on";
          lv_label_set_text(id(lbl_h_licht_icon), licht ? "\\U000F0335" : "\\U000F0336");
          lv_obj_set_style_text_color(id(lbl_h_licht_icon), lv_color_hex(licht ? 0xFFD54F : """ + GRAY + """), 0);
          lv_label_set_text(id(lbl_h_licht), licht ? "an" : id(h_licht).state == "off" ? "aus" : "nicht erreichbar");
          auto sd = disp::teile(id(h_steckdose).state, ';');
          bool st = !sd.empty() && sd[0] == "on";
          std::string sw = sd.size() > 1 ? sd[1] : std::string("0");
          std::string ws = sd.size() > 2 ? sd[2] : std::string("");   // Status aus HA: aus/bereit/läuft/fertig
          bool laeuft = st && (ws == "läuft" || atoi(sw.c_str()) > 10);
          bool fertig = st && !laeuft && ws == "fertig";
          lv_obj_set_style_text_color(id(lbl_h_sd_icon), lv_color_hex(fertig ? """ + ACCENT + """ : laeuft ? """ + ORANGE + """ : st ? """ + GREEN + """ : """ + GRAY + """), 0);
          lv_label_set_text(id(lbl_h_sd), fertig ? "fertig – ausräumen" : laeuft ? ("läuft · " + sw + " W").c_str() : st ? ("Standby · " + sw + " W").c_str()
                                          : (!sd.empty() && sd[0] == "off") ? "aus" : "nicht erreichbar");
          lv_label_set_text(id(lbl_ws_status), lv_label_get_text(id(lbl_h_sd)));
          lv_obj_set_style_text_color(id(lbl_ws_status), lv_color_hex(fertig ? """ + ACCENT + """ : laeuft ? """ + ORANGE + """ : """ + GRAY + """), 0);
          bool gast = id(gast_an).state;
          lv_label_set_text(id(lbl_h_gast), gast ? "an · QR-Code zeigen" : "aus");
          lv_obj_set_style_text_color(id(lbl_h_gast_icon), lv_color_hex(gast ? """ + GREEN + """ : """ + GRAY + """), 0);
  # Startseite: wichtigster Hinweis (oder "Alles in Ordnung")
  - id: hinweise_anzeigen
    then:
      - lambda: |-
          auto h = disp::teile(id(h_hinweise).state, '|');
          bool leer = id(h_hinweise).state.empty();
          std::string t = leer ? std::string("Alles in Ordnung") : h[0];
          if (h.size() > 1) t += str_sprintf(" (+%d)", (int) h.size() - 1);
          lv_label_set_text(id(lbl_hinw), t.c_str());
          lv_label_set_text(id(lbl_hinw_icon), leer ? "\\U000F05E0" : "\\U000F0028");
          lv_obj_set_style_text_color(id(lbl_hinw_icon), lv_color_hex(leer ? """ + GREEN + """ : 0xFF7043), 0);
          std::string alle;
          for (auto &x : h) if (!x.empty()) alle += (alle.empty() ? "" : "\\n") + x;
          lv_label_set_text(id(lbl_h_hinweise), leer ? "Keine Hinweise – alles in Ordnung." : alle.c_str());
  # Musik-Seite: Taste "Bluetooth" (Musikanlage neu verbinden)
  - id: bt_anzeigen
    then:
      - lambda: |-
          bool laeuft = id(bt_laeuft).state, an = id(bt_an).state;
          lv_label_set_text(id(lbl_bt), laeuft ? "Verbinde …" : an ? "Bluetooth verbunden" : "Bluetooth getrennt");
          lv_obj_set_style_text_color(id(lbl_bt), lv_color_hex(laeuft ? """ + ACCENT + """ : an ? """ + GREEN + """ : 0xFF7043), 0);
  # Spritpreise: Kachel der Startseite und Seite "Sprit" (sensor.display_sprit)
  - id: sprit_anzeigen
    then:
      - lambda: |-
          auto a = disp::teile(id(sp_avia).state, ';');      // Diesel;E5;E10;offen
          auto sp = disp::teile(id(sp_spanne).state, '|');   // je Sorte "tief;hoch;Uhrzeit Tief;Farbe"
          bool da = a.size() >= 4;
          bool offen = da && a[3] == "1";
          std::vector<std::string> f[2];
          uint32_t farbe[3] = {""" + WHITE + """, """ + WHITE + """, """ + WHITE + """};
          for (int i = 0; i < 2; i++) {
            f[i] = i < (int) sp.size() ? disp::teile(sp[i], ';') : std::vector<std::string>();
            char c = f[i].size() >= 4 && !f[i][3].empty() ? f[i][3][0] : 'w';
            farbe[i] = c == 'g' ? """ + GREEN + """ : c == 'o' ? """ + ORANGE + """ : """ + WHITE + """;
          }
          std::string p[3];
          for (int i = 0; i < 3; i++) p[i] = da ? a[i] : std::string("--");
          // Startseite: guenstigste unserer 5 Tankstellen je Sorte ("Preis;Kurzname;offen|...")
          auto g = disp::teile(id(sp_guenstig).state, '|');
          lv_obj_t *gp[] = {id(lbl_hs_diesel), id(lbl_hs_e5)};
          lv_obj_t *gn[] = {id(lbl_hs_diesel_wo), id(lbl_hs_e5_wo)};
          for (int i = 0; i < 2; i++) {
            auto x = i < (int) g.size() ? disp::teile(g[i], ';') : std::vector<std::string>();
            bool ok = x.size() >= 3 && x[0] != "--";
            bool auf = ok && x[2] == "1";
            lv_label_set_text(gp[i], ok ? x[0].c_str() : "--");
            lv_label_set_text(gn[i], ok ? (x[1] + (auf ? "" : " (zu)")).c_str() : "");
            lv_obj_set_style_text_color(gp[i], lv_color_hex(auf ? """ + WHITE + """ : """ + GRAY + """), 0);
          }
          // Seite Sprit
          lv_obj_t *pl[] = {id(lbl_sp_p0), id(lbl_sp_p1), id(lbl_sp_p2)};
          for (int i = 0; i < 3; i++) {
            lv_label_set_text(pl[i], p[i].c_str());
            lv_obj_set_style_text_color(pl[i], lv_color_hex(farbe[i]), 0);
          }
          lv_obj_t *sl[] = {id(lbl_sp_s0), id(lbl_sp_s1)};
          lv_obj_t *tl[] = {id(lbl_sp_tief0), id(lbl_sp_tief1)};
          for (int i = 0; i < 2; i++) {
            bool ok = f[i].size() >= 3 && f[i][0] != "--";
            lv_label_set_text(sl[i], ok ? ("24 h: " + f[i][0] + " – " + f[i][1]).c_str() : "24 h: noch keine Daten");
            lv_label_set_text(tl[i], ok && !f[i][2].empty() ? ("Tief " + f[i][2]).c_str() : "");
          }
          lv_label_set_text(id(lbl_sp_s2), "tankerkoenig.de (CC BY 4.0)");   // Namensnennung laut Lizenz
          std::string st = !da ? std::string("keine Preise") : (offen ? std::string("geöffnet") : std::string("geschlossen")) + " · " + id(sp_seit).state;
          lv_label_set_text(id(lbl_sp_status), st.c_str());
          lv_obj_set_style_text_color(id(lbl_sp_status), lv_color_hex(offen ? """ + GREEN + """ : 0xEF5350), 0);
  # Spritpreise in der Naehe: guenstigste geoeffnete Tankstelle je Sorte gruen, geschlossene grau
  - id: sprit_liste
    then:
      - lambda: |-
          auto z = disp::teile(id(sp_liste).state, '|');   // "Name;Diesel;E5;E10;offen"
          auto zahl = [](std::string t) { for (auto &c : t) if (c == ',') c = '.'; return t.empty() ? NAN : strtof(t.c_str(), nullptr); };
          float best[3] = {NAN, NAN, NAN};
          for (auto &r : z) {
            auto f = disp::teile(r, ';');
            if (f.size() < 5 || f[4] != "1") continue;
            for (int k = 0; k < 3; k++) { float v = zahl(f[k + 1]); if (!std::isnan(v) && (std::isnan(best[k]) || v < best[k])) best[k] = v; }
          }
          lv_obj_t *nm[] = {""" + ', '.join(f'id(lbl_spl{i}_n)' for i in range(5)) + """};
          lv_obj_t *pr[5][3] = {""" + ', '.join('{' + ', '.join(f'id(lbl_spl{i}_{k})' for k in range(3)) + '}' for i in range(5)) + """};
          for (int i = 0; i < 5; i++) {
            auto f = i < (int) z.size() ? disp::teile(z[i], ';') : std::vector<std::string>();
            bool ok = f.size() >= 5;
            bool offen = ok && f[4] == "1";
            lv_label_set_text(nm[i], ok ? f[0].c_str() : "");
            lv_obj_set_style_text_color(nm[i], lv_color_hex(offen ? """ + WHITE + """ : """ + DIM + """), 0);
            for (int k = 0; k < 3; k++) {
              std::string t = ok && !f[k + 1].empty() ? f[k + 1] : std::string(ok ? "--" : "");
              float v = ok ? zahl(f[k + 1]) : NAN;
              bool guenstig = offen && !std::isnan(v) && fabsf(v - best[k]) < 0.0005f;
              lv_label_set_text(pr[i][k], t.c_str());
              lv_obj_set_style_text_color(pr[i][k], lv_color_hex(!offen ? """ + DIM + """ : guenstig ? """ + GREEN + """ : """ + LIGHT + """), 0);
            }
          }
  # Spritpreise: 24-h-Verlauf der Avia (alle 10 min ein Wert)
  - id: sprit_verlauf
    then:
      - lambda: |-
          disp::zeichne_linie(id(cv_sp_d), 255, 64, disp::liste(id(sp_vd).state), 144, 0xFFD54F, """ + CARD + """, 0.04f, 2);
          disp::zeichne_linie(id(cv_sp_e), 255, 64, disp::liste(id(sp_ve).state), 144, """ + GREEN + """, """ + CARD + """, 0.04f, 2);
  # Wetterwarnung (DWD) statt Wettertext auf der Startseite, Farbe nach Stufe
  - id: warnung_anzeigen
    then:
      - lambda: |-
          auto w = disp::teile(id(h_warnung).state, '|');
          if (id(h_warnung).state.empty() || w.size() < 2) {
            lv_label_set_text(id(lbl_hw_text), disp::wetter_text(id(w_zustand).state));
            lv_obj_set_style_text_color(id(lbl_hw_text), lv_color_hex(""" + GRAY + """), 0);
            return;
          }
          int stufe = atoi(w[1].c_str());
          uint32_t farbe = stufe >= 4 ? 0xAB47BC : stufe == 3 ? 0xEF5350 : stufe == 2 ? 0xFF9800 : 0xFFEB3B;
          lv_label_set_text(id(lbl_hw_text), w[0].c_str());
          lv_obj_set_style_text_color(id(lbl_hw_text), lv_color_hex(farbe), 0);
"""

# ---------- Text sensors (Verlaeufe, Wetter)
T = ["""
text_sensor:
  # Diagnose: warum das Display zuletzt neu gestartet ist (z. B. Watchdog, Update, Strom)
  - platform: debug
    reset_reason:
      name: Neustart-Grund
  - platform: homeassistant
    id: vt_netz
    entity_id: sensor.display_verlauf_netz
    attribute: werte
    on_value:
      - lambda: |-
          auto s = disp::zeichne_balken(id(cv_netz), 744, 96, disp::liste(x), 144, """ + ORANGE + ", " + GREEN + ", " + CARD + """);
          lv_label_set_text(id(lbl_e_range), s.ok() ? str_sprintf("max %.0f W", s.hi).c_str() : "noch keine Daten");
      - script.execute: netz_zeigen
"""]
for tid, ent, attr, scr in (('vw_bezug', 'display_woche_energie', 'bezug', 'netz_zeigen'),
                            ('vw_einsp', 'display_woche_energie', 'einsp', 'netz_zeigen'),
                            ('vt_solar', 'display_verlauf_netz', 'solar', 'netz_zeigen'),
                            ('vw_solar', 'display_woche_energie', 'solar', 'netz_zeigen'),
                            ('vt_pa', 'display_verlauf_phasen', 'a', 'phasen_zeigen'),
                            ('vt_pb', 'display_verlauf_phasen', 'b', 'phasen_zeigen'),
                            ('vt_pc', 'display_verlauf_phasen', 'c', 'phasen_zeigen'),
                            ('vw_pa', 'display_woche_energie', 'a', 'phasen_zeigen'),
                            ('vw_pb', 'display_woche_energie', 'b', 'phasen_zeigen'),
                            ('vw_pc', 'display_woche_energie', 'c', 'phasen_zeigen')):
    T.append(f"""  - platform: homeassistant
    id: {tid}
    entity_id: sensor.{ent}
    attribute: {attr}
    on_value:
      - script.execute: {scr}
""")
# Klima-Seite: 2 Spalten; bei ungerader Anzahl ist die letzte Kachel ganz breit (Graph 580 px)
KW = {r: 190 for r, _ in ROOMS}
KW['bad'] = 84   # untere Reihe der Klima-Seite: Bad, Klimaanlage, Wärmepumpe je 248 px breit
for i, (r, n) in enumerate(ROOMS):
    T.append(f"""  - platform: homeassistant
    id: vt_t_{r}
    entity_id: sensor.display_verlauf_{r}
    attribute: t
    on_value:
      - lambda: 'disp::zeichne_linie(id(cv_k_{r}), {KW[r]}, 76, disp::liste(x), 96, {TEMP}, {CARD}, 2.0f, 0);'
      - if:
          condition:
            lambda: return id(raum_idx) == {i};
          then:
            - script.execute: raum_zeigen
  - platform: homeassistant
    id: vt_h_{r}
    entity_id: sensor.display_verlauf_{r}
    attribute: h
    on_value:
      - if:
          condition:
            lambda: return id(raum_idx) == {i};
          then:
            - script.execute: raum_zeigen
""")
    for q in 'th':
        T.append(f"""  - platform: homeassistant
    id: vw_{q}_{r}
    entity_id: sensor.display_woche_{r}
    attribute: {q}
    on_value:
      - if:
          condition:
            lambda: return id(raum_idx) == {i} && id(woche);
          then:
            - script.execute: raum_zeigen
""")
T.append("""  - platform: homeassistant
    id: w_zustand
    entity_id: weather.forecast_home
    on_value:
      - lvgl.label.update:
          id: [lbl_w_icon, lbl_hw_icon]
          text: !lambda return std::string(disp::wetter_icon(x));
      - lvgl.label.update:
          id: [lbl_w_text, lbl_hw_text]
          text: !lambda return std::string(disp::wetter_text(x));
      - script.execute: warnung_anzeigen
  - platform: homeassistant
    id: w_tage
    entity_id: sensor.display_wetter
    attribute: tage
    on_value:
      - lambda: |-
          lv_obj_t *tag[] = {""" + ', '.join(f'id(wd{i}_tag)' for i in range(5)) + """};
          lv_obj_t *ic[] = {""" + ', '.join(f'id(wd{i}_icon)' for i in range(5)) + """};
          lv_obj_t *mx[] = {""" + ', '.join(f'id(wd{i}_max)' for i in range(5)) + """};
          lv_obj_t *mn[] = {""" + ', '.join(f'id(wd{i}_min)' for i in range(5)) + """};
          lv_obj_t *rg[] = {""" + ', '.join(f'id(wd{i}_regen)' for i in range(5)) + """};
          auto tage = disp::teile(x, '|');
          for (int i = 0; i < 5; i++) {
            auto f = i < (int) tage.size() ? disp::teile(tage[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 5;
            lv_label_set_text(tag[i], ok ? f[0].c_str() : "");
            lv_label_set_text(ic[i], ok ? disp::wetter_icon(f[1]) : "");
            lv_label_set_text(mx[i], ok ? (f[2] + "°").c_str() : "");
            lv_label_set_text(mn[i], ok ? (f[3] + "°").c_str() : "");
            float mm = ok ? strtof(f[4].c_str(), nullptr) : 0;
            lv_label_set_text(rg[i], mm >= 0.1f ? str_sprintf("%.1f mm", mm).c_str() : "");
          }
  - platform: homeassistant
    id: w_stunden
    entity_id: sensor.display_wetter
    attribute: stunden
    on_value:
      - lambda: |-
          lv_obj_t *zeit[] = {""" + ', '.join(f'id(wh{i}_zeit)' for i in range(8)) + """};
          lv_obj_t *ic[] = {""" + ', '.join(f'id(wh{i}_icon)' for i in range(8)) + """};
          lv_obj_t *tp[] = {""" + ', '.join(f'id(wh{i}_temp)' for i in range(8)) + """};
          lv_obj_t *rg[] = {""" + ', '.join(f'id(wh{i}_regen)' for i in range(8)) + """};
          auto std_ = disp::teile(x, '|');
          for (int i = 0; i < 8; i++) {
            auto f = i < (int) std_.size() ? disp::teile(std_[i], ';') : std::vector<std::string>{};
            bool ok = f.size() >= 4;
            lv_label_set_text(zeit[i], ok ? f[0].c_str() : "");
            lv_label_set_text(ic[i], ok ? disp::wetter_icon(f[1]) : "");
            lv_label_set_text(tp[i], ok ? (f[2] + "°").c_str() : "");
            float mm = ok ? strtof(f[3].c_str(), nullptr) : 0;
            lv_label_set_text(rg[i], mm >= 0.1f ? str_sprintf("%.1f", mm).c_str() : "");
          }
""")

def ts(id, entity, attr=None, script=None, extra=''):
    s = f"  - platform: homeassistant\n    id: {id}\n    entity_id: {entity}\n"
    if attr: s += f"    attribute: {attr}\n"
    if script or extra:
        s += "    on_value:\n"
        if extra: s += extra
        if script: s += f"      - script.execute: {script}\n"
    return s

# Musik
T.append("  # Musik (sensor.display_musik): Zustand = playing/paused/idle/off/unavailable/aus\n")
T.append(ts('m_status', 'sensor.display_musik', script='musik_anzeigen'))
for tid, attr in (('m_player', 'player'), ('m_name', 'name'), ('m_titel', 'titel'), ('m_kuenstler', 'kuenstler'),
                  ('m_album', 'album'), ('m_shuffle', 'shuffle'), ('m_repeat', 'repeat'), ('m_liste', 'liste')):
    T.append(ts(tid, 'sensor.display_musik', attr, 'musik_anzeigen'))
T.append(ts('m_start', 'sensor.display_musik', 'start'))
T.append(ts('m_playlists', 'sensor.display_musik', 'playlists', 'playlists_anzeigen'))
T.append(ts('m_radios', 'sensor.display_musik', 'radios', 'radios_anzeigen'))
T.append(ts('m_bild', 'sensor.display_musik', 'bild', extra="""      - if:
          condition:
            lambda: return x.empty() || x == "unknown" || x.rfind("http", 0) != 0;
          then:
            - script.execute: cover_weg
          else:
            - online_image.set_url:
                id: cover
                url: !lambda return x;
"""))
# Songtext
T.append(ts('s_status', 'sensor.display_songtext', script='songtext_anzeigen'))
T.append(ts('s_sync', 'sensor.display_songtext', 'synchron', 'songtext_anzeigen'))
T.append(ts('s_text', 'sensor.display_songtext', 'text', 'songtext_anzeigen'))
# Kalender
T.append(ts('k_liste', 'sensor.display_kalender', 'liste', 'kalender_liste'))
T.append(ts('k_titel', 'sensor.display_kalender', 'monat_titel'))
for tid, attr in (('k_monat', 'monat'), ('k_tage', 'tage')):
    T.append(ts(tid, 'sensor.display_kalender', attr, 'kalender_monat'))
for _, tid, _ in KACHELN:
    T.append(ts(tid, 'sensor.display_kalender', {'k_muell': 'muell', 'k_geb': 'geburtstag'}[tid],
                'kacheln_anzeigen'))
# Geoeffnete Playlist (sensor.display_playlist)
T.append(ts('pl_status', 'sensor.display_playlist', script='playlist_liste'))
T.append(ts('pl_anzahl', 'sensor.display_playlist', 'anzahl'))
T.append(ts('pl_liste', 'sensor.display_playlist', 'liste', 'playlist_liste'))
T.append(ts('pl_name', 'sensor.display_playlist', 'name', extra="""      - lvgl.label.update:
          id: lbl_pll_name
          text: !lambda return x;
"""))
# Diashow-Fotos und Gast-WLAN-QR-Code
T.append(ts('dia_bilder', 'sensor.diashow_fotos', 'bilder', extra="""      - lvgl.label.update:
          id: lbl_dia_info
          text: !lambda 'return x.empty() ? std::string("Keine Fotos im Ordner Fotos/Bilderrahmen") : std::string("Fotos werden geladen …");'
"""))
T.append(ts('gast_bild', 'image.fritzbox_gastzugang', 'entity_picture', 'gast_anzeigen'))
# Haus-Seite, Hinweise, Wetterwarnung (sensor.display_haus)
for tid, attr in (('h_toner', 'toner'), ('h_drucker', 'drucker'), ('h_server', 'server'), ('h_personen', 'personen'),
                  ('h_licht', 'licht'), ('h_steckdose', 'steckdose')):
    T.append(ts(tid, 'sensor.display_haus', attr, 'haus_anzeigen'))
T.append(ts('h_hinweise', 'sensor.display_haus', 'hinweise', 'hinweise_anzeigen'))
# Saugroboter (sensor.display_saugroboter, Felder siehe homeassistant/config/saugroboter.yaml)
for tid, attr in (('sr_daten', 'daten'), ('sr_raeume', 'raeume'), ('sr_wartung', 'wartung'), ('sr_station', 'station'), ('sr_statistik', 'statistik')):
    T.append(ts(tid, 'sensor.display_saugroboter', attr, 'sauger_anzeigen'))
# Rauchalarm: roter Vollbild-Alarm, Bildschirm einschalten (auch nachts)
T.append(ts('rauch', 'sensor.display_rauchalarm', extra="""      - if:
          condition:
            lambda: return disp::rauch_aktiv(x);
          then:
            - switch.turn_on: backlight
      - lambda: disp::rauchalarm(x, id(font_l)->get_lv_font(), id(font_m)->get_lv_font());
"""))
T.append(ts('h_warnung', 'sensor.display_haus', 'warnung', 'warnung_anzeigen'))
# Klimaanlage Lukas (sensor.display_klimaanlage)
T.append(ts('kl_daten', 'sensor.display_klimaanlage', 'daten', 'klima_anzeigen'))
# Wärmepumpe (sensor.display_waermepumpe, Felder siehe homeassistant/config/waermepumpe.yaml)
T.append(ts('wp_daten', 'sensor.display_waermepumpe', 'daten', 'wp_anzeigen'))
for a in 'kps':
    T.append(ts(f'vt_wp_{a}', 'sensor.display_verlauf_waermepumpe', a, 'wp_verlauf_zeigen'))
    T.append(ts(f'vw_wp_{a}', 'sensor.display_woche_waermepumpe', a, 'wp_verlauf_zeigen'))
# Waschmaschine (sensor.display_waesche, SQL in balkonkraftwerk.yaml)
for tid, attr in (('ws_laeufe', 'laeufe'), ('ws_minuten', 'minuten'), ('ws_tage', 'tage'), ('ws_letzte', 'letzte'),
                  ('ws_kwh', 'kwh'), ('ws_tage30', 'tage30')):
    T.append(ts(tid, 'sensor.display_waesche', attr, 'waesche_zeigen'))
# Spritpreise (sensor.display_sprit, sensor.display_sprit_verlauf)
for tid, attr in (('sp_avia', 'avia'), ('sp_spanne', 'spanne'), ('sp_seit', 'seit'), ('sp_guenstig', 'guenstigst')):
    T.append(ts(tid, 'sensor.display_sprit', attr, 'sprit_anzeigen'))
T.append(ts('sp_liste', 'sensor.display_sprit', 'liste', 'sprit_liste'))
T.append(ts('sp_vd', 'sensor.display_sprit_verlauf', 'diesel', 'sprit_verlauf'))
T.append(ts('sp_ve', 'sensor.display_sprit_verlauf', 'e5', 'sprit_verlauf'))
P(''.join(T))

# ---------- LVGL
L = ["""
lvgl:
  displays: [main_display]
  touchscreens: [touch]
  color_depth: 16
  bg_color: 0x0F1316
  default_font: font_s
  theme:
    label:
      text_color: 0xE8EAED
    button:
      bg_color: 0x232A31
      radius: 14
      border_width: 0
      shadow_width: 0
      text_color: 0xE8EAED
      checked:
        bg_color: 0x2E3A45
        border_width: 3
        border_side: BOTTOM
        border_color: 0xF9A825
      pressed:
        bg_color: 0x37474F
  style_definitions:
    - id: card
      bg_color: """ + CARD + """
      radius: 16
      border_width: 0
      pad_all: 0
      scrollbar_mode: "off"
  # Navigationsleiste unten, liegt ueber allen Seiten
  top_layer:
    widgets:
"""]
NAV = [('nav_energie', 'F140B', 'Energie', 'energie'), ('nav_klima', 'F050F', 'Klima', 'klima'),
       ('nav_kalender', 'F00ED', 'Kalender', 'kalender'), ('nav_home', 'F02DC', 'Start', 'home'),
       ('nav_musik', 'F075A', 'Musik', 'musik'), ('nav_wetter', 'F0595', 'Wetter', 'wetter'),
       ('nav_display', 'F0493', 'Optionen', 'einstellungen')]
for k, (nid, icon, text, page) in enumerate(NAV):
    s = f"""- button:
    id: {nid}
    x: {12 + k * 112}
    y: 404
    width: 104
    height: 68
    pad_all: 2
    layout:
      type: FLEX
      flex_flow: COLUMN
      flex_align_main: CENTER
      flex_align_cross: CENTER
      flex_align_track: CENTER
      pad_row: 0
    on_click:
      - lvgl.page.show: {page}
    widgets:
      - label:
          text_font: icon_nav
          text: "\\U000{icon}"
      - label:
          text_font: font_s
          text: "{text}"
"""
    L.append(ind(s.rstrip('\n'), 6) + '\n')
L.append("  pages:\n")
pages = []

# ----- Startseite
W = []
W.append(lbl(24, 6, '"--:--"', font='font_xl', id='lbl_clock'))
W.append(lbl(28, 80, '""', font='font_m', color=GRAY, id='lbl_date'))
W.append(card(330, 12, 220, 98, [
    lbl(10, 18, '""', font='icon_m', color='0xFFD54F', id='lbl_hw_icon'),
    lbl(84, 12, '"--°"', font='font_l', id='lbl_hw_temp'),
    lbl(86, 60, '""', color=GRAY, id='lbl_hw_text')], click="- lvgl.page.show: wetter"))
W.append(card(565, 12, 220, 98, [
    lbl(18, 10, '"Netz"', color=GRAY, id='lbl_netz_titel'),
    lbl(18, 36, '"-- W"', font='font_l', id='lbl_netz')], click="- lvgl.page.show: energie"))
for k, r in enumerate(HOME_ROOMS):
    i = [rr for rr, _ in ROOMS].index(r); n = ROOMS[i][1]
    W.append(card([15, 278][k], 122, 244, 100, [
        lbl(16, 10, f'"{n}"', color=GRAY),
        lbl(16, 38, '"--"', font='font_l', id=f'lbl_t_{r}'),
        f"- label:\n    id: lbl_h_{r}\n    align: TOP_RIGHT\n    x: -14\n    y: 52\n    text_color: {BLUE}\n    text: \"\"\n"], click=goto_room(i)))
# Wärmepumpe (wie die Kachel auf der Klima-Seite) -> Seite heizung
W.append(card(541, 122, 244, 100, [
    lbl(14, 10, '"\\U000F1A43"', font='icon_nav', color=GRAY, id='lbl_hwp_icon'),
    lbl(52, 14, '"Wärmepumpe"', color=GRAY),
    lbl(16, 40, '"--"', font='font_m', id='lbl_hwp_haupt', extra="    width: 216\n    height: 30\n    long_mode: DOT\n"),
    lbl(16, 72, '""', color=GRAY, id='lbl_hwp_unter', extra="    width: 216\n    height: 22\n    long_mode: DOT\n")],
    click="- lvgl.page.show: heizung"))
# Kalender-Kacheln
for x, (k, _, titel) in zip((15, 278), KACHELN):
    W.append(card(x, 232, 244, 100, [
        lbl(12, 10, '""', font='icon_nav', id=f'hk_{k}_icon'),
        lbl(50, 14, f'"{titel}"', color=GRAY),
        lbl(14, 44, '"--"', font='font_m', id=f'hk_{k}_haupt', extra="    width: 218\n    long_mode: DOT\n"),
        lbl(14, 74, '""', color=GRAY, id=f'hk_{k}_unter', extra="    width: 218\n    long_mode: DOT\n"),
    ], click="- lvgl.page.show: kalender"))
# Spritpreise: guenstigste unserer 5 Tankstellen je Sorte, mit Ort -> Seite Sprit
sk = [lbl(12, 10, '"\\U000F0298"', font='icon_nav', color=ACCENT),
      lbl(50, 14, '"Am günstigsten"', color=GRAY)]
for n, k, y in (('Diesel', 'diesel', 42), ('E5', 'e5', 70)):
    sk += [lbl(14, y + 3, f'"{n}"', color=GRAY),
           lbl(88, y, '"--"', font='font_m', id=f'lbl_hs_{k}'),
           lbl(156, y + 3, '""', color=GRAY, id=f'lbl_hs_{k}_wo', extra="    width: 78\n    height: 24\n    long_mode: DOT\n")]
W.append(card(541, 232, 244, 100, sk, click="- lvgl.page.show: sprit"))
for x, t, lid, col, click in ((15, 'Bezug', 'lbl_bezug', ORANGE, 'energie'), (278, 'Einspeisung', 'lbl_einspeisung', GREEN, 'energie')):
    W.append(card(x, 342, 244, 48, [
        lbl(14, 13, f'"{t}"', color=GRAY),
        f"- label:\n    id: {lid}\n    align: RIGHT_MID\n    x: -14\n    text_font: font_m\n    text_color: {col}\n    text: \"--\"\n"],
        click=f"- lvgl.page.show: {click}" if click else None))
# Hinweise (Toner, Internet, Server, Gast-WLAN ...) -> Seite Haus
W.append(card(541, 342, 244, 48, [
    lbl(12, 9, '"\\U000F05E0"', font='icon_nav', color=GREEN, id='lbl_hinw_icon'),
    lbl(50, 13, '"Alles in Ordnung"', id='lbl_hinw', extra="    width: 182\n    long_mode: DOT\n")],
    click="- lvgl.page.show: haus"))
pages.append(("home", nav_onload('nav_home', 'home'), W))

# ----- Energie
W = []
W.append(card(15, 12, 244, 112, [
    lbl(16, 10, '"Netz"', color=GRAY, id='lbl_e_netz_titel'),
    lbl(16, 34, '"-- W"', font='font_l', id='lbl_e_netz'),
    lbl(16, 82, '""', color=GRAY, id='lbl_e_mittel')], click="- lvgl.page.show: energie_netz"))
W.append(card(278, 12, 244, 112, [
    lbl(16, 10, '"Balkonkraftwerk"', color=GRAY),
    lbl(16, 34, '"-- W"', font='font_l', color=ACCENT, id='lbl_e_solar'),
    lbl(16, 82, '""', color=GRAY, id='lbl_e_solar_heute')], click="- lvgl.page.show: energie_netz"))
W.append(card(541, 12, 244, 112, [
    lbl(16, 10, '"Bezug heute"', color=GRAY),
    lbl(16, 34, '"--"', font='font_l', color=ORANGE, id='lbl_e_bezug'),
    lbl(16, 82, '"seit 0 Uhr"', color=GRAY)], click="- lvgl.page.show: energie_netz"))
for i, ph in enumerate('abc'):
    W.append(card([15, 278, 541][i], 136, 244, 92, [
        lbl(16, 10, f'"Phase {ph.upper()}"', color=GRAY),
        f"- label:\n    id: lbl_p{ph}_sub\n    align: TOP_RIGHT\n    x: -14\n    y: 10\n    text_color: {GRAY}\n    text: \"\"\n",
        lbl(16, 36, '"-- W"', font='font_l', id=f'lbl_p{ph}')], click="- lvgl.page.show: energie_phasen"))
W.append(card(15, 240, 770, 152, [
    lbl(13, 8, '"Netzleistung, letzte 24 h"', color=GRAY),
    f"- label:\n    id: lbl_e_range\n    align: TOP_RIGHT\n    x: -13\n    y: 8\n    text_color: {GRAY}\n    text: \"\"\n",
    "- canvas:\n    id: cv_netz\n    x: 13\n    y: 32\n    width: 744\n    height: 96\n"] + axis(128, 744),
    click="- lvgl.page.show: energie_netz"))
pages.append(("energie", nav_onload('nav_energie'), W))

def rng(lid, y=8):
    return f"- label:\n    id: {lid}\n    align: TOP_RIGHT\n    x: -13\n    y: {y}\n    text_color: {GRAY}\n    text: \"\"\n"

# ----- Energie-Detail: Netzbezug + Einspeisung
W = [lbl(24, 12, '"Strom & Solar"', font='font_l')] + zeit_buttons('_n')
for key, y, col in (('b', 68, ORANGE), ('e', 172, GREEN), ('s', 276, ACCENT)):
    last = key == 's'
    W.append(card(15, y, 770, 116 if last else 98, [
        lbl(13, 6, '""', color=col, id=f'lbl_n_{key}_titel'), rng(f'lbl_n_{key}_range', 6),
        f"- canvas:\n    id: cv_n_{key}\n    x: 13\n    y: 30\n    width: 744\n    height: 58\n"]
        + (axis(90, 744, ids=('ax_s0', 'ax_s1')) if last else [])))
pages.append(("energie_netz", nav_onload('nav_energie', 'energie_netz') + "      - script.execute: netz_zeigen\n", W))

# ----- Energie-Detail: Phasen A, B, C
W = [lbl(24, 12, '"Phasen"', font='font_l')] + zeit_buttons('_p')
for i, ph in enumerate('abc'):
    last = ph == 'c'
    W.append(card(15, [68, 172, 276][i], 770, 116 if last else 98, [
        lbl(13, 6, '""', id=f'lbl_p{ph}_titel'), rng(f'lbl_p{ph}_range', 6),
        f"- canvas:\n    id: cv_p{ph}\n    x: 13\n    y: 30\n    width: 744\n    height: 58\n"]
        + (axis(90, 744, ids=('ax_p0', 'ax_p1')) if last else [])))
pages.append(("energie_phasen", nav_onload('nav_energie', 'energie_phasen') + "      - script.execute: phasen_zeigen\n", W))

# ----- Klima
W = []
for i, (r, n) in enumerate(ROOMS):
    x = [15, 408][i % 2]; y = [12, 138, 264][i // 2]
    schmal = r == 'bad'
    W.append(card(x, y, 248 if schmal else 377, 118, [
        lbl(16, 10, f'"{n}"', color=GRAY),
        lbl(16, 36, '"--"', font='font_l', id=f'lbl_k_t_{r}'),
        lbl(16, 84, '""', color=BLUE, id=f'lbl_k_h_{r}'),
        f"- canvas:\n    id: cv_k_{r}\n    x: {150 if schmal else 172}\n    y: 21\n    width: {KW[r]}\n    height: 76\n"], click=goto_room(i)))
# Klimaanlage Lukas -> eigene Seite
W.append(card(276, 264, 248, 118, [
    lbl(14, 10, '"\\U000F001B"', font='icon_nav', color=GRAY),
    lbl(52, 14, '"Klimaanlage Lukas"', color=GRAY),
    lbl(16, 46, '"--"', font='font_m', id='lbl_kk_haupt', extra="    width: 220\n    height: 30\n    long_mode: DOT\n"),
    lbl(16, 84, '""', color=GRAY, id='lbl_kk_unter', extra="    width: 220\n    height: 22\n    long_mode: DOT\n")],
    click="- lvgl.page.show: klimaanlage"))
# Wärmepumpe -> Seite heizung
W.append(card(537, 264, 248, 118, [
    lbl(14, 10, '"\\U000F1A43"', font='icon_nav', color=GRAY, id='lbl_wpk_icon'),
    lbl(52, 14, '"Wärmepumpe"', color=GRAY),
    lbl(16, 46, '"--"', font='font_m', id='lbl_wpk_haupt', extra="    width: 220\n    height: 30\n    long_mode: DOT\n"),
    lbl(16, 84, '""', color=GRAY, id='lbl_wpk_unter', extra="    width: 220\n    height: 22\n    long_mode: DOT\n")],
    click="- lvgl.page.show: heizung"))
pages.append(("klima", nav_onload('nav_klima'), W))

# ----- Klimaanlage Lukas: Ein/Aus, Solltemperatur, Modus, Luefter, Extras
KLIMA_ENT = 'climate.klimaanlage_lukas'
def kl_btn(id, x, y, w, h, text, click, icon=None):
    s = f"- button:\n    id: {id}\n    x: {x}\n    y: {y}\n    width: {w}\n    height: {h}\n    bg_color: 0x262D33\n    pad_all: 0\n"
    s += "    on_click:\n" + ind(click.rstrip('\n'), 6) + "\n    widgets:\n"
    if icon:
        s += f"      - label:\n          align: TOP_MID\n          y: 8\n          text_font: icon_nav\n          text: \"\\U000{icon}\"\n"
        s += f"      - label:\n          align: BOTTOM_MID\n          y: -8\n          text: \"{text}\"\n"
    else:
        s += f"      - label:\n          align: CENTER\n          text: \"{text}\"\n"
    return s
def kl_soll(d):
    return (f"- lambda: id(klima_soll) = std::max(16, std::min(30, id(klima_soll) + ({d})));\n"
            "- lvgl.label.update:\n    id: lbl_kl_soll\n    text: !lambda 'return str_sprintf(\"%d\", id(klima_soll));'\n"
            + ha('climate.set_temperature', entity_id=KLIMA_ENT, temperature="!lambda 'return str_sprintf(\"%d\", id(klima_soll));'"))
W = []
W.append(card(15, 12, 770, 150, [
    lbl(14, 10, '"\\U000F001B"', font='icon_nav', color=ACCENT),
    lbl(52, 14, '"Klimaanlage Lukas"', color=GRAY),
    lbl(16, 48, '"--"', font='font_m', id='lbl_kl_status', extra="    width: 330\n    height: 30\n    long_mode: DOT\n"),
    f"""- button:
    id: btn_kl_power
    x: 14
    y: 88
    width: 200
    height: 48
    pad_all: 0
    on_click:
""" + ind(ha('script.turn_on', entity_id='script.klimaanlage_ein_aus').rstrip('\n'), 6) + """
    widgets:
      - label:
          id: lbl_kl_power
          align: CENTER
          text_font: font_m
          text: "--"
""",
    icon_btn('btn_kl_minus', 400, 30, 90, 90, 'F0374', 'icon_nav', kl_soll(-1)),
    lbl(500, 22, '"--"', font='font_xl', id='lbl_kl_soll', extra="    width: 110\n    text_align: CENTER\n"),
    lbl(612, 30, '"°C"', font='font_m', color=GRAY),
    icon_btn('btn_kl_plus', 664, 30, 90, 90, 'F0415', 'icon_nav', kl_soll(1)),
]))
mk = [lbl(14, 6, '"Modus"', color=GRAY)]
for i, (m, t, ic) in enumerate((('cool', 'Kühlen', 'F0717'), ('heat', 'Heizen', 'F0238'), ('auto', 'Auto', 'F006A'),
                                ('dry', 'Trocknen', 'F058E'), ('fan_only', 'Lüften', 'F0210'))):
    mk.append(kl_btn(f'btn_km{i}', 14 + i * 150, 30, 140, 68, t, ha('climate.set_hvac_mode', entity_id=KLIMA_ENT, hvac_mode=m), icon=ic))
W.append(card(15, 174, 770, 108, mk))
fk = [lbl(14, 6, '"Lüfter"', color=GRAY)]
for i, (m, t) in enumerate((('quiet', 'Leise'), ('low', 'Niedrig'), ('medium', 'Mittel'), ('high', 'Hoch'), ('turbo', 'Turbo'), ('auto', 'Auto'))):
    fk.append(kl_btn(f'btn_kf{i}', 14 + (i % 3) * 72, 30 + (i // 3) * 36, 66, 32, t, ha('climate.set_fan_mode', entity_id=KLIMA_ENT, fan_mode=m)))
W.append(card(15, 294, 246, 98, fk))
xk = [lbl(14, 6, '"Extras"', color=GRAY)]
for i, (e, t) in enumerate((('switch.klimaanlage_lukas_eco', 'Eco'), ('switch.klimaanlage_lukas_boost', 'Boost'),
                            ('switch.klimaanlage_lukas_schlafmodus', 'Schlafmodus'), (None, 'Lamellen schwenken'))):
    click = ha('switch.toggle', entity_id=e) if e else ha('climate.set_swing_mode', entity_id=KLIMA_ENT,
        swing_mode="!lambda 'auto f = disp::teile(id(kl_daten).state, (char) 59); return std::string(f.size() > 4 && f[4] == \"on\" ? \"off\" : \"on\");'")
    xk.append(kl_btn(f'btn_ks{i}', 14 + (i % 2) * 248, 30 + (i // 2) * 36, 238, 32, t, click))
W.append(card(273, 294, 512, 98, xk))
pages.append(("klimaanlage", nav_onload('nav_klima', 'klimaanlage') + "      - script.execute: klima_anzeigen\n", W))

# ----- Heizung: Wärmepumpe (nur anzeigen; einzige Taste: Warmwasser einmal aufheizen)
WP_WW_TASTE = ("- homeassistant.action:\n    action: button.press\n    data:\n"
    "      entity_id: !lambda 'auto f = disp::teile(id(wp_daten).state, (char) 59); return std::string(f.size() > 10 && f[10] == \"1\" ? "
    "\"button.waermepumpe_einmalige_ladung_deaktivieren\" : \"button.waermepumpe_einmalige_ladung_aktivieren\");'\n"
    "- lvgl.label.update:\n    id: lbl_wp_ww_btn\n    text: \"Wird gesendet …\"\n"
    "- delay: 5s\n" + ha('homeassistant.update_entity', entity_id='sensor.waermepumpe_aussentemperatur'))
W = []
kopf = [lbl(14, 10, '"\\U000F1A43"', font='icon_nav', color=ACCENT, id='lbl_wp_icon'),
        lbl(52, 14, '"Wärmepumpe"', color=GRAY),
        lbl(180, 10, '"\\U000F012A"', font='icon_nav', color=BLUE),
        lbl(216, 14, '"Verlauf"', color=BLUE),
        f"- label:\n    id: lbl_wp_status\n    align: TOP_RIGHT\n    x: -14\n    y: 14\n    text_color: {GRAY}\n    text: \"\"\n"]
for n, x, lid in (('Leistung', 16, 'lbl_wp_leistung'), ('Außen', 206, 'lbl_wp_aussen'),
                  ('Kompressorstarts 24 h', 396, 'lbl_wp_starts'), ('Jahresarbeitszahl', 606, 'lbl_wp_jaz')):
    kopf += [lbl(x, 46, f'"{n}"', color=GRAY), lbl(x, 68, '"--"', font='font_l', id=lid)]
W.append(card(15, 12, 770, 120, kopf, click="- lvgl.page.show: heizung_verlauf"))
for x, k, icon, name in ((15, 'hk', 'F0438', 'Heizkörper'), (408, 'fb', 'F1AAF', 'Fußbodenheizung')):
    W.append(card(x, 144, 377, 120, [
        lbl(14, 10, f'"\\U000{icon}"', font='icon_nav', color=GRAY, id=f'lbl_wp_{k}_icon'),
        lbl(52, 14, f'"{name}"', color=GRAY),
        lbl(16, 46, '"Vorlauf"', color=GRAY),
        lbl(16, 68, '"--"', font='font_l', id=f'lbl_wp_{k}_vl'),
        lbl(190, 52, '""', id=f'lbl_wp_{k}_pumpe', extra="    width: 175\n    long_mode: DOT\n"),
        lbl(190, 80, '""', color=GRAY, id=f'lbl_wp_{k}_prog', extra="    width: 175\n    long_mode: DOT\n")]))
W.append(card(15, 276, 500, 116, [
    lbl(14, 10, '"\\U000F0F92"', font='icon_nav', color=BLUE),
    lbl(52, 14, '"Warmwasser"', color=GRAY),
    lbl(16, 48, '"--"', font='font_l', id='lbl_wp_ww'),
    lbl(18, 90, '""', color=GRAY, id='lbl_wp_ww_soll'),
    f"""- button:
    id: btn_wp_ww
    x: 270
    y: 34
    width: 214
    height: 66
    pad_all: 0
    bg_color: 0x262D33
    on_click:
""" + ind(WP_WW_TASTE.rstrip('\n'), 6) + """
    widgets:
      - label:
          id: lbl_wp_ww_btn
          align: CENTER
          text_font: font_m
          text: "Einmal aufheizen"
"""]))
W.append(card(527, 276, 258, 116, [
    lbl(14, 14, '"Strom diesen Monat"', color=GRAY),
    lbl(16, 48, '"--"', font='font_l', id='lbl_wp_monat'),
    lbl(18, 90, '"Heizen + Warmwasser"', color=GRAY)]))
pages.append(("heizung", nav_onload('nav_klima', 'heizung') + "      - script.execute: wp_anzeigen\n", W))

# ----- Wärmepumpe – Verlauf: Kompressor an/aus + Starts, Leistung, Außentemperatur, Wohnzimmer (24 h / 7 Tage)
W = [lbl(24, 12, '"Wärmepumpe – Verlauf"', font='font_l')] + zeit_buttons('_w')
for key, y, h, ch, col in (('k', 68, 62, 30, ORANGE), ('p', 136, 76, 42, ACCENT), ('a', 218, 76, 42, BLUE), ('r', 300, 92, 42, TEMP)):
    W.append(card(15, y, 770, h, [
        lbl(13, 3, '""', color=col, id=f'lbl_wv_{key}_titel'), rng(f'lbl_wv_{key}_range', 3),
        f"- canvas:\n    id: cv_wv_{key}\n    x: 13\n    y: 24\n    width: 744\n    height: {ch}\n"]
        + (axis(68, 744, ids=('ax_w0', 'ax_w1')) if key == 'r' else [])))
pages.append(("heizung_verlauf", nav_onload('nav_klima', 'heizung_verlauf') + "      - script.execute: wp_verlauf_zeigen\n", W))

PH_SCRIPTS += """  # Wärmepumpe – Verlauf (Daten: homeassistant/config/waermepumpe.yaml und display.yaml)
  - id: wp_verlauf_zeigen
    then:
      - lambda: |-
          if (id(seite) != 13) return;  // nur sichtbar zeichnen; beim Oeffnen zeichnet on_load
          bool w = id(woche);
          int n = w ? 168 : 144, nt = w ? 168 : 96;  // Kompressor/Leistung 10 min, Temperaturen 15 min
          float h = w ? 1.0f : 1.0f / 6;            // Stunden je Wert (Kompressor/Leistung)
          const char *zr = w ? "letzte 7 Tage" : "letzte 24 h";
          auto k = disp::letzte(disp::liste((w ? id(vw_wp_k) : id(vt_wp_k))->state), n);
          auto st = disp::letzte(disp::liste((w ? id(vw_wp_s) : id(vt_wp_s))->state), n);
          auto p = disp::letzte(disp::liste((w ? id(vw_wp_p) : id(vt_wp_p))->state), n);
          lv_label_set_text(id(lbl_wv_k_titel), str_sprintf("Kompressor (Punkt = Start), %s", zr).c_str());
          lv_label_set_text(id(lbl_wv_p_titel), str_sprintf("Stromverbrauch Wärmepumpe, %s", zr).c_str());
          lv_label_set_text(id(lbl_wv_a_titel), str_sprintf("Außentemperatur, %s", zr).c_str());
          lv_label_set_text(id(lbl_wv_r_titel), str_sprintf("Wohnzimmer, %s", zr).c_str());
          lv_label_set_text(id(ax_w0), w ? "-7 Tage" : "-24 h");
          lv_label_set_text(id(ax_w1), w ? "-3,5 Tage" : "-12 h");
          // Kompressor: Starts, Laufzeit, mittlere Laufzeit je Start
          disp::zeichne_kompressor(id(cv_wv_k), 744, 30, k, st, n, """ + ORANGE + """, """ + WHITE + """, """ + CARD + """);
          int starts = (int) lroundf(disp::summe(st));
          float lauf = disp::summe(k) / 100.0f * h;
          std::string s = k.empty() ? std::string("noch keine Daten") : str_sprintf("%d %s · %.1f h gelaufen", starts, starts == 1 ? "Start" : "Starts", lauf);
          if (starts > 0) s += str_sprintf(" · Ø %.1f h je Start", lauf / starts);
          lv_label_set_text(id(lbl_wv_k_range), s.c_str());
          // Leistung
          auto sp = disp::zeichne_linie(id(cv_wv_p), 744, 42, p, n, """ + ACCENT + """, """ + CARD + """, 1000.0f, 3, true);
          auto en = disp::energie(p, h);
          lv_label_set_text(id(lbl_wv_p_range), sp.ok() ? str_sprintf("%.1f kWh     max %.1f kW", en.bezug, sp.hi / 1000.0f).c_str() : "noch keine Daten");
          // Temperaturen (dieselben Verläufe wie Klima-Seite)
          lv_obj_t *cv[] = {id(cv_wv_a), id(cv_wv_r)};
          lv_obj_t *rg[] = {id(lbl_wv_a_range), id(lbl_wv_r_range)};
          text_sensor::TextSensor *vt[] = {id(vt_t_aussen), id(vt_t_wohnzimmer)};
          text_sensor::TextSensor *vw[] = {id(vw_t_aussen), id(vw_t_wohnzimmer)};
          sensor::Sensor *jetzt[] = {id(t_aussen), id(t_wohnzimmer)};
          uint32_t farbe[] = {""" + BLUE + """, """ + TEMP + """};
          for (int i = 0; i < 2; i++) {
            auto a = disp::zeichne_linie(cv[i], 744, 42, disp::liste((w ? vw : vt)[i]->state), nt, farbe[i], """ + CARD + """, 2.0f, 3);
            float t = jetzt[i]->state;
            s = std::isnan(t) ? std::string("") : str_sprintf("jetzt %.1f°     ", t);
            s += a.ok() ? str_sprintf("min %.1f°   max %.1f°", a.lo, a.hi) : std::string("noch keine Daten");
            lv_label_set_text(rg[i], s.c_str());
          }
"""

PH_SCRIPTS += """  # Wärmepumpe: Kachel auf der Klima-Seite und Seite "heizung" (Felder siehe homeassistant/config/waermepumpe.yaml)
  - id: wp_anzeigen
    then:
      - lambda: |-
          auto f = disp::teile(id(wp_daten).state, ';');
          bool ok = f.size() >= 16 && f[15] == "1";
          auto g = [&](int i) -> std::string { return ok && i < (int) f.size() ? f[i] : std::string(""); };
          auto grad = [&](int i) -> std::string { return g(i).empty() ? std::string("--") : g(i) + "°"; };
          bool an = g(1) == "1", ww = g(10) == "1";
          int w = atoi(g(2).c_str());
          std::string leist = g(2).empty() ? std::string("--") : w >= 1000 ? str_sprintf("%.1f kW", w / 1000.0f) : str_sprintf("%d W", w);
          std::string st = !ok ? std::string("Nicht erreichbar") : ww ? std::string("Warmwasser wird aufgeheizt") : an ? std::string("Verdichter läuft") : std::string("Bereit");
          uint32_t farbe = !ok ? 0xEF5350 : an || ww ? """ + ORANGE + """ : """ + GREEN + """;
          // Kachel auf der Klima-Seite
          lv_label_set_text(id(lbl_wpk_haupt), (!ok ? std::string("Nicht erreichbar") : an ? "Läuft · " + leist : std::string("Bereit")).c_str());
          lv_obj_set_style_text_color(id(lbl_wpk_haupt), lv_color_hex(farbe), 0);
          lv_obj_set_style_text_color(id(lbl_wpk_icon), lv_color_hex(an ? """ + ORANGE + """ : """ + GRAY + """), 0);
          lv_label_set_text(id(lbl_wpk_unter), ("Vorlauf " + grad(4) + " · WW " + grad(8)).c_str());
          // dieselbe Kachel auf der Startseite
          lv_label_set_text(id(lbl_hwp_haupt), lv_label_get_text(id(lbl_wpk_haupt)));
          lv_obj_set_style_text_color(id(lbl_hwp_haupt), lv_color_hex(farbe), 0);
          lv_obj_set_style_text_color(id(lbl_hwp_icon), lv_color_hex(an ? """ + ORANGE + """ : """ + GRAY + """), 0);
          lv_label_set_text(id(lbl_hwp_unter), lv_label_get_text(id(lbl_wpk_unter)));
          // Seite Heizung
          lv_label_set_text(id(lbl_wp_status), st.c_str());
          lv_obj_set_style_text_color(id(lbl_wp_status), lv_color_hex(farbe), 0);
          lv_label_set_text(id(lbl_wp_leistung), (an ? leist : std::string("aus")).c_str());
          lv_label_set_text(id(lbl_wp_aussen), grad(3).c_str());
          lv_label_set_text(id(lbl_wp_jaz), g(11).empty() ? "--" : g(11).c_str());
          lv_label_set_text(id(lbl_wp_starts), g(16).empty() ? "--" : g(16).c_str());
          auto prog = [&](int i) -> std::string {
            std::string p = g(i);
            if (p == "home") return "Programm Normal";
            if (p == "comfort") return "Programm Komfort";
            if (p == "sleep") return "Programm Reduziert";
            return p.empty() ? std::string("") : "Programm " + p;
          };
          lv_obj_t *vl[] = {id(lbl_wp_hk_vl), id(lbl_wp_fb_vl)};
          lv_obj_t *pu[] = {id(lbl_wp_hk_pumpe), id(lbl_wp_fb_pumpe)};
          lv_obj_t *pr[] = {id(lbl_wp_hk_prog), id(lbl_wp_fb_prog)};
          lv_obj_t *ic[] = {id(lbl_wp_hk_icon), id(lbl_wp_fb_icon)};
          for (int k = 0; k < 2; k++) {
            bool pumpe = g(6 + k) == "1";
            lv_label_set_text(vl[k], grad(4 + k).c_str());
            lv_label_set_text(pu[k], !ok ? "" : pumpe ? "Pumpe läuft" : "Pumpe aus");
            lv_obj_set_style_text_color(pu[k], lv_color_hex(pumpe ? """ + ORANGE + """ : """ + GRAY + """), 0);
            lv_obj_set_style_text_color(ic[k], lv_color_hex(pumpe ? """ + ORANGE + """ : """ + GRAY + """), 0);
            lv_label_set_text(pr[k], prog(12 + k).c_str());
          }
          lv_label_set_text(id(lbl_wp_ww), grad(8).c_str());
          lv_label_set_text(id(lbl_wp_ww_soll), g(9).empty() ? "" : ("Soll " + g(9) + "°").c_str());
          lv_label_set_text(id(lbl_wp_ww_btn), ww ? "Aufheizen stoppen" : "Einmal aufheizen");
          lv_obj_set_style_bg_color(id(btn_wp_ww), lv_color_hex(ww ? """ + ORANGE + """ : 0x262D33), 0);
          lv_label_set_text(id(lbl_wp_monat), g(14).empty() ? "--" : (g(14) + " kWh").c_str());
"""

# ----- Kalender: Monatsansicht links, naechste Termine rechts
W = []
WT = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
W.append(card(15, 12, 300, 380, [
    lbl(16, 10, '""', font='font_m', id='lbl_k_monat')] +
    [lbl(10 + j * 40, 46, f'"{t}"', color=('0xFFB74D' if j >= 5 else GRAY), extra="    width: 40\n    text_align: CENTER\n")
     for j, t in enumerate(WT)] +
    ["- canvas:\n    id: cv_monat\n    x: 10\n    y: 74\n    width: 280\n    height: 300\n"]))
rows = [lbl(16, 10, '"Nächste Termine"', color=GRAY)]
for i in KL:
    y = 42 + i * 48
    rows += [lbl(12, y + 6, '""', font='icon_nav', id=f'kl{i}_icon'),
             lbl(54, y, '""', font='font_m', id=f'kl{i}_titel', extra="    width: 390\n    height: 30\n    long_mode: DOT\n"),
             lbl(54, y + 27, '""', color=GRAY, id=f'kl{i}_wann', extra="    width: 390\n    long_mode: DOT\n")]
W.append(card(330, 12, 455, 380, rows))
pages.append(("kalender", nav_onload('nav_kalender', 'kalender'), W))

# ----- Musik
W = []
W.append(card(15, 12, 260, 260, [
    lbl(0, 0, '"\\U000F075A"', font='icon_m', color=DIM, id='lbl_cover_ph', extra="    align: CENTER\n"),
    "- image:\n    id: img_cover\n    src: cover\n    align: CENTER\n    width: 240\n    height: 240\n    hidden: true\n"]))
W.append(lbl(290, 22, '""', color=GRAY, id='lbl_m_player', extra="    width: 295\n    long_mode: DOT\n"))
W.append(icon_btn('btn_m_radio', 599, 10, 56, 52, 'F0439', 'icon_nav', "- lvgl.page.show: radio"))
W.append(icon_btn('btn_m_songtext', 664, 10, 56, 52, 'F0370', 'icon_nav', "- lvgl.page.show: songtext"))
W.append(icon_btn('btn_m_playlists', 729, 10, 56, 52, 'F0CB8', 'icon_nav', "- lvgl.page.show: playlists"))
W.append(lbl(290, 70, '"Nichts läuft"', font='font_l', id='lbl_m_titel', extra="    width: 495\n    long_mode: SCROLL_CIRCULAR\n"))
W.append(lbl(290, 118, '""', font='font_m', color=LIGHT, id='lbl_m_kuenstler', extra="    width: 495\n    long_mode: DOT\n"))
W.append(lbl(290, 150, '""', color=GRAY, id='lbl_m_album', extra="    width: 495\n    long_mode: DOT\n"))
W.append(f"""- bar:
    id: bar_m
    x: 290
    y: 186
    width: 495
    height: 8
    min_value: 0
    max_value: 1000
    value: 0
    bg_color: 0x2C343C
    radius: 4
    indicator:
      bg_color: {ACCENT}
      radius: 4
""")
W.append(lbl(290, 200, '""', color=GRAY, id='lbl_m_pos'))
W.append(lbl(705, 200, '""', color=GRAY, id='lbl_m_dauer', extra="    width: 80\n    text_align: RIGHT\n"))
SHUF = "!lambda 'return id(m_shuffle).state == \"an\" ? std::string(\"false\") : std::string(\"true\");'"
REP = "!lambda 'auto r = id(m_repeat).state; return r == \"off\" ? std::string(\"all\") : r == \"all\" ? std::string(\"one\") : std::string(\"off\");'"
PLAY = """- if:
    condition:
      lambda: 'auto s = id(m_status).state; return s == "playing" || s == "paused" || s == "buffering";'
    then:
""" + ind(ha('media_player.media_play_pause', entity_id=PLAYER).rstrip('\n'), 6) + """
    else:
      - lvgl.page.show: playlists"""
W.append(icon_btn('btn_m_shuffle', 307, 228, 70, 64, 'F049E', 'icon_ctl', ha('media_player.shuffle_set', entity_id=PLAYER, shuffle=SHUF), lbl_id='lbl_m_shuffle', color=GRAY))
W.append(icon_btn('btn_m_prev', 391, 228, 80, 64, 'F04AE', 'icon_ctl', ha('media_player.media_previous_track', entity_id=PLAYER)))
W.append(icon_btn('btn_m_play', 485, 222, 104, 76, 'F040A', 'icon_m', PLAY, lbl_id='lbl_m_play', color='0x10161A',
                  style=f"    bg_color: {ACCENT}\n    radius: 38\n    pressed:\n      bg_color: 0xFBC02D\n"))
W.append(icon_btn('btn_m_next', 603, 228, 80, 64, 'F04AD', 'icon_ctl', ha('media_player.media_next_track', entity_id=PLAYER)))
W.append(icon_btn('btn_m_repeat', 697, 228, 70, 64, 'F0457', 'icon_ctl', ha('media_player.repeat_set', entity_id=PLAYER, repeat=REP), lbl_id='lbl_m_repeat', color=GRAY))
# Music Assistant aus -> grosse Einschalt-Taste ueber der Bedienung
W.append(f"""- button:
    id: btn_m_ein
    x: 290
    y: 222
    width: 495
    height: 76
    hidden: true
    bg_color: {ACCENT}
    on_click:
""" + ind(ha('switch.turn_on', entity_id='switch.music_assistant').rstrip('\n'), 6) + """
    widgets:
      - label:
          align: CENTER
          text_font: font_m
          text_color: 0x10161A
          text: "Music Assistant einschalten"
""")
W.append(card(15, 284, 260, 108, [
    lbl(16, 14, '"\\U000F057E"', font='icon_nav', id='lbl_m_vol_icon'),
    lbl(58, 18, '"--"', font='font_m', id='lbl_m_vol'),
    f"""- slider:
    id: sl_vol
    x: 24
    y: 70
    width: 212
    height: 12
    min_value: 0
    max_value: 100
    value: 0
    bg_color: 0x2C343C
    indicator:
      bg_color: {ACCENT}
    knob:
      bg_color: {WHITE}
      pad_all: 8
    on_value:
      - lvgl.label.update:
          id: lbl_m_vol
          text:
            format: "%.0f %%"
            args: [x]
    on_release:
""" + ind(ha('media_player.volume_set', entity_id=PLAYER,
             volume_level="!lambda 'return str_sprintf(\"%.2f\", x / 100.0f);'").rstrip('\n'), 6) + "\n"]))
spk = [lbl(14, 8, '"Ausgabe"', color=GRAY),
       # Antippen: Bluetooth zur Musikanlage trennen + neu verbinden, AirPlay neu starten (HA-Skript)
       """- button:
    x: 250
    y: 0
    width: 231
    height: 32
    bg_color: 0x262D33
    pad_all: 0
    on_click:
""" + ind(ha('script.turn_on', entity_id='script.musikanlage_neu_verbinden').rstrip('\n'), 6) + """
    widgets:
      - label:
          id: lbl_bt
          align: CENTER
          text: "Bluetooth …"
"""]
for i in SP:
    spk.append(f"""- button:
    id: btn_sp{i}
    x: {14 + i * 121}
    y: 36
    width: 112
    height: 60
    hidden: true
    on_click:
""" + ind(ha('script.display_musik_ausgabe',
             player=f"!lambda 'auto &v = disp::spieler_ids(); return v.size() > {i} ? v[{i}] : std::string(\"\");'").rstrip('\n'), 6) + f"""
    widgets:
      - label:
          id: lbl_sp{i}
          align: CENTER
          width: 104
          long_mode: DOT
          text_align: CENTER
          text: ""
""")
W.append(card(290, 284, 495, 108, spk))
pages.append(("musik", nav_onload('nav_musik', 'musik'), W))

# ----- Songtext (Karaoke: aktuelle Zeile gross, davor/danach klein)
W = [lbl(24, 14, '""', font='font_m', id='lbl_s_titel', extra="    width: 620\n    long_mode: DOT\n"),
     lbl(24, 46, '""', color=GRAY, id='lbl_s_kuenstler', extra="    width: 620\n    long_mode: DOT\n"),
     f"""- button:
    x: 665
    y: 12
    width: 120
    height: 52
    on_click:
      - lvgl.page.show: musik
    widgets:
      - label:
          align: CENTER
          text_font: font_m
          text: "Zurück"
"""]
for k, (y, font, col, h) in enumerate(((92, 'font_m', DIM, 34), (134, 'font_m', GRAY, 34), (178, 'font_l', WHITE, 100),
                                        (290, 'font_m', LIGHT, 34), (332, 'font_m', DIM, 34))):
    mode = 'WRAP' if k == 2 else 'DOT'
    W.append(lbl(15, y, '""', font=font, color=col, id=f'ly_{k}',
                 extra=f"    width: 770\n    height: {h}\n    text_align: CENTER\n    long_mode: {mode}\n"))
W.append(f"""- obj:
    id: cont_s_frei
    x: 15
    y: 84
    width: 770
    height: 308
    hidden: true
    bg_color: {CARD}
    radius: 16
    border_width: 0
    pad_all: 16
    widgets:
      - label:
          id: lbl_s_frei
          width: 730
          long_mode: WRAP
          text_font: font_m
          text: ""
""")
pages.append(("songtext", nav_onload('nav_musik', 'songtext', "          id(lyr_idx) = -2;\n"), W))

# ----- Playlists (Schnellwahl, Liste kommt aus Home Assistant)
W = [lbl(24, 12, '"Playlist starten"', font='font_l'),
     lbl(26, 58, '""', color=GRAY, id='lbl_pl_ziel')]
for i in PL:
    x = 15 + (i % 4) * 196; y = 96 + (i // 4) * 152
    W.append(f"""- button:
    id: btn_pl{i}
    x: {x}
    y: {y}
    width: 182
    height: 140
    hidden: true
    on_click:
""" + ind(ha('script.display_musik_playlist_oeffnen',
             uri=f"!lambda 'auto &v = disp::playlist_uris(); return v.size() > {i} ? v[{i}] : std::string(\"\");'",
             name=f"!lambda 'auto &v = disp::playlist_namen(); return v.size() > {i} ? v[{i}] : std::string(\"\");'").rstrip('\n'), 6) + f"""
      - lvgl.page.show: playlist
    widgets:
      - label:
          align: TOP_MID
          y: 14
          text_font: icon_nav
          text_color: {ACCENT}
          text: "{'\\U000F02D1' if i == 0 else '\\U000F0CB8'}"
      - label:
          id: lbl_pl{i}
          align: CENTER
          y: 18
          width: 166
          long_mode: WRAP
          text_align: CENTER
          text_font: font_m
          text: ""
""")
pages.append(("playlists", nav_onload('nav_musik', 'playlists'), W))

# ----- Radio (Sender aus Home Assistant, spielen ueber Music Assistant)
W = [lbl(24, 12, '"Radio"', font='font_l'),
     lbl(26, 58, '"Sender antippen – läuft auf dem gewählten Lautsprecher"', color=GRAY)]
for i in PL:
    x = 15 + (i % 4) * 196; y = 96 + (i // 4) * 152
    W.append(f"""- button:
    id: btn_ra{i}
    x: {x}
    y: {y}
    width: 182
    height: 140
    hidden: true
    on_click:
""" + ind(ha('script.display_musik_radio_spielen',
             uri=f"!lambda 'auto &v = disp::radio_uris(); return v.size() > {i} ? v[{i}] : std::string(\"\");'").rstrip('\n'), 6) + f"""
      - lvgl.page.show: musik
    widgets:
      - label:
          align: TOP_MID
          y: 14
          text_font: icon_nav
          text_color: {ACCENT}
          text: "\\U000F0439"
      - label:
          id: lbl_ra{i}
          align: CENTER
          y: 18
          width: 166
          long_mode: WRAP
          text_align: CENTER
          text_font: font_m
          text: ""
""")
pages.append(("radio", nav_onload('nav_musik', 'radio'), W))

def text_btn(x, y, w, h, icon, text, click, style=''):
    """Taste mit Symbol und Text nebeneinander."""
    return f"""- button:
    x: {x}
    y: {y}
    width: {w}
    height: {h}
{style}    layout:
      type: FLEX
      flex_flow: ROW
      flex_align_main: CENTER
      flex_align_cross: CENTER
      flex_align_track: CENTER
      pad_column: 8
    on_click:
""" + ind(click.rstrip('\n'), 6) + f"""
    widgets:
      - label:
          text_font: icon_nav
          text: "\\U000{icon}"
      - label:
          text_font: font_m
          text: "{text}"
"""

# ----- Geoeffnete Playlist: Liederliste (Zeilen entstehen im Skript playlist_liste)
W = [lbl(24, 12, '""', font='font_l', id='lbl_pll_name', extra="    width: 470\n    long_mode: DOT\n"),
     lbl(26, 58, '""', color=GRAY, id='lbl_pll_info', extra="    width: 480\n    long_mode: DOT\n"),
     text_btn(510, 12, 132, 56, 'F049D', 'Zufall',
              ha('script.display_musik_playlist_spielen', zufall="'true'") + "- lvgl.page.show: musik\n"),
     text_btn(652, 12, 133, 56, 'F040A', 'Alle',
              ha('script.display_musik_playlist_spielen', zufall="'false'") + "- lvgl.page.show: musik\n",
              style=f"    bg_color: {ACCENT}\n    text_color: 0x10161A\n"),
     """- obj:
    id: cont_pll
    x: 15
    y: 84
    width: 770
    height: 308
    bg_opa: TRANSP
    border_width: 0
    pad_all: 0
    scrollbar_mode: ACTIVE
"""]
pages.append(("playlist", nav_onload('nav_musik', 'playlist'), W))

# ----- Diashow (Vollbild, Navigation ausgeblendet). Antippen -> Bedienleiste unten:
# Beenden, vorheriges Foto, Pause, naechstes Foto, Zeit pro Foto (30 s / 1 / 2 / 5 min)
W = ["""- obj:
    x: 0
    y: 0
    width: 800
    height: 480
    bg_color: 0x000000
    border_width: 0
    radius: 0
    on_click:
      - script.execute:
          id: dia_leiste_zeigen
          an: !lambda return lv_obj_has_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN);
""",
     lbl(0, 0, '"Fotos werden geladen …"', font='font_m', color=GRAY, id='lbl_dia_info', extra="    align: CENTER\n"),
     """- image:
    id: img_dia
    src: foto
    x: 0
    y: 0
    width: 800
    height: 480
    hidden: true
    clickable: true
    on_click:
      - script.execute:
          id: dia_leiste_zeigen
          an: !lambda return lv_obj_has_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN);
""",
     """- label:
    id: lbl_dia_uhr
    align: BOTTOM_RIGHT
    x: -16
    y: -14
    text_font: font_l
    text_color: 0xFFFFFF
    bg_color: 0x000000
    bg_opa: 45%
    radius: 12
    pad_left: 14
    pad_right: 14
    pad_top: 4
    pad_bottom: 4
    text: ""
""", """- obj:
    id: dia_leiste
    x: 0
    y: 380
    width: 800
    height: 100
    bg_color: 0x000000
    bg_opa: 70%
    border_width: 0
    radius: 0
    pad_all: 0
    scrollbar_mode: "off"
    hidden: true
    widgets:
      - button:
          id: btn_dia_ende
          x: 16
          y: 14
          width: 150
          height: 72
          layout:
            type: FLEX
            flex_flow: ROW
            flex_align_main: CENTER
            flex_align_cross: CENTER
            flex_align_track: CENTER
            pad_column: 8
          on_click:
            - lvgl.page.show: home
          widgets:
            - label:
                text_font: icon_nav
                text: "\U000F02DC"
            - label:
                text: "Beenden"
      - button:
          id: btn_dia_zurueck
          x: 186
          y: 14
          width: 92
          height: 72
          on_click:
            - script.execute:
                id: dia_weiter
                richtung: -1
          widgets:
            - label:
                align: CENTER
                text_font: icon_ctl
                text: "\U000F04AE"
      - button:
          id: btn_dia_pause
          x: 290
          y: 14
          width: 92
          height: 72
          on_click:
            - lambda: |-
                id(dia_pause) = !id(dia_pause);
                id(dia_seit) = millis() | 1;
                lv_label_set_text(id(lbl_dia_pause), id(dia_pause) ? "\U000F040A" : "\U000F03E4");
          widgets:
            - label:
                id: lbl_dia_pause
                align: CENTER
                text_font: icon_ctl
                text: "\U000F03E4"
      - button:
          id: btn_dia_vor
          x: 394
          y: 14
          width: 92
          height: 72
          on_click:
            - script.execute:
                id: dia_weiter
                richtung: 1
          widgets:
            - label:
                align: CENTER
                text_font: icon_ctl
                text: "\U000F04AD"
      - button:
          id: btn_dt0
          x: 500
          y: 14
          width: 68
          height: 72
          checkable: true
          on_click:
            - lvgl.widget.update:
                id: [btn_dt0, btn_dt1, btn_dt2, btn_dt3]
                state:
                  checked: false
            - lvgl.widget.update:
                id: btn_dt0
                state:
                  checked: true
            - homeassistant.action:
                action: input_number.set_value
                data:
                  entity_id: input_number.diashow_sekunden
                  value: "30"
          widgets:
            - label:
                align: CENTER
                text: "30 s"
      - button:
          id: btn_dt1
          x: 572
          y: 14
          width: 68
          height: 72
          checkable: true
          on_click:
            - lvgl.widget.update:
                id: [btn_dt0, btn_dt1, btn_dt2, btn_dt3]
                state:
                  checked: false
            - lvgl.widget.update:
                id: btn_dt1
                state:
                  checked: true
            - homeassistant.action:
                action: input_number.set_value
                data:
                  entity_id: input_number.diashow_sekunden
                  value: "60"
          widgets:
            - label:
                align: CENTER
                text: "1 min"
      - button:
          id: btn_dt2
          x: 644
          y: 14
          width: 68
          height: 72
          checkable: true
          on_click:
            - lvgl.widget.update:
                id: [btn_dt0, btn_dt1, btn_dt2, btn_dt3]
                state:
                  checked: false
            - lvgl.widget.update:
                id: btn_dt2
                state:
                  checked: true
            - homeassistant.action:
                action: input_number.set_value
                data:
                  entity_id: input_number.diashow_sekunden
                  value: "120"
          widgets:
            - label:
                align: CENTER
                text: "2 min"
      - button:
          id: btn_dt3
          x: 716
          y: 14
          width: 68
          height: 72
          checkable: true
          on_click:
            - lvgl.widget.update:
                id: [btn_dt0, btn_dt1, btn_dt2, btn_dt3]
                state:
                  checked: false
            - lvgl.widget.update:
                id: btn_dt3
                state:
                  checked: true
            - homeassistant.action:
                action: input_number.set_value
                data:
                  entity_id: input_number.diashow_sekunden
                  value: "300"
          widgets:
            - label:
                align: CENTER
                text: "5 min"
"""]
# Navigationstasten einzeln aus-/einblenden: die ganze Ebene (lv_layer_top) wieder einzublenden
# laesst LVGL abstuerzen (Ebene ohne Eltern-Objekt -> Nullzeiger in lv_obj_mark_layout_as_dirty)
NAV_LISTE = ', '.join(f'id({n.strip()})' for n in NAV_IDS.split(','))
DIA_LOAD = ("          id(dia_seit) = 0;\n"
            "          id(dia_pause) = false;\n"
            f"          for (lv_obj_t *o : {{{NAV_LISTE}}}) lv_obj_add_flag(o, LV_OBJ_FLAG_HIDDEN);\n"
            "          lv_obj_add_flag(id(dia_leiste), LV_OBJ_FLAG_HIDDEN);\n"
            "          lv_obj_remove_flag(id(lbl_dia_uhr), LV_OBJ_FLAG_HIDDEN);\n")
pages.append(("diashow", nav_onload('nav_home', 'diashow', DIA_LOAD) +
              "    on_unload:\n      - lambda: |-\n"
              f"          for (lv_obj_t *o : {{{NAV_LISTE}}}) lv_obj_remove_flag(o, LV_OBJ_FLAG_HIDDEN);\n", W))

# ----- Gast-WLAN: Schalter + QR-Code der FRITZ!Box
W = [lbl(24, 12, '"Gast-WLAN"', font='font_l'),
     card(15, 80, 400, 312, [
         lbl(20, 18, '""', font='font_m', id='lbl_gast_status'),
         lbl(20, 60, '""', color=GRAY, id='lbl_gast_hinweis', extra="    width: 360\n    long_mode: WRAP\n"),
         f"""- switch:
    id: sw_gast
    x: 20
    y: 220
    width: 110
    height: 56
    indicator:
      checked:
        bg_color: {GREEN}
    on_change:
      - if:
          condition:
            lambda: return x;
          then:
""" + ind(ha('switch.turn_on', entity_id='switch.fritzbox_wlan_gast').rstrip('\n'), 12) + """
          else:
""" + ind(ha('switch.turn_off', entity_id='switch.fritzbox_wlan_gast').rstrip('\n'), 12) + "\n"]),
     card(430, 12, 355, 380, [
         lbl(0, 0, '"Gast-WLAN ist aus"', font='font_m', color=DIM, id='lbl_qr_aus', extra="    align: CENTER\n"),
         "- image:\n    id: img_qr\n    src: qr\n    align: TOP_MID\n    y: 30\n    width: 264\n    height: 264\n    hidden: true\n",
         lbl(0, 316, '"Mit der Handy-Kamera scannen"', color=GRAY, id='lbl_qr_hinweis',
             extra="    width: 355\n    text_align: CENTER\n    hidden: true\n")])]
pages.append(("gast", nav_onload('nav_display', 'gast', "") + "      - script.execute: gast_anzeigen\n", W))

# ----- Haus: Internet, Drucker, Server, wer ist zuhause, Licht/Steckdose/Gast-WLAN, Hinweise
def balken(id, x, y, w, h, farbe):
    return f"""- bar:
    id: {id}
    x: {x}
    y: {y}
    width: {w}
    height: {h}
    min_value: 0
    max_value: 100
    value: 0
    bg_color: 0x2C343C
    radius: 4
    indicator:
      bg_color: {farbe}
      radius: 4
"""
W = []
W.append(card(15, 12, 377, 120, [
    lbl(14, 10, '"\\U000F070D"', font='icon_nav', color=GRAY, id='lbl_srk_icon'),
    lbl(52, 14, '"Saugroboter"', color=GRAY),
    f"- label:\n    id: lbl_srk_akku\n    align: TOP_RIGHT\n    x: -14\n    y: 14\n    text_color: {GRAY}\n    text: \"\"\n",
    lbl(16, 46, '"--"', font='font_m', id='lbl_srk_status', extra="    width: 345\n    height: 30\n    long_mode: DOT\n"),
    lbl(16, 84, '""', color=GRAY, id='lbl_srk_info', extra="    width: 345\n    long_mode: DOT\n")],
    click="- lvgl.page.show: saugroboter"))
dr = [lbl(14, 10, '"\\U000F042A"', font='icon_nav', color=GRAY),
      lbl(52, 14, '"Drucker"', color=GRAY, id='lbl_h_drucker')]
for i, (n, farbe) in enumerate(TONER):
    x = 18 + i * 89
    dr += [balken(f'bar_toner{i}', x, 50, 20, 56, farbe),
           lbl(x + 28, 52, f'"{n}"', color=GRAY),
           lbl(x + 28, 78, '"--"', id=f'lbl_toner{i}')]
W.append(card(408, 12, 377, 120, dr))
sv = [lbl(14, 10, '"\\U000F048B"', font='icon_nav', color=GRAY),
      lbl(52, 14, '"Homeserver"', color=GRAY),
      lbl(170, 14, '"--"', color=GRAY, id='lbl_h_srv_w'),
      f"- label:\n    id: lbl_h_akku\n    align: TOP_RIGHT\n    x: -14\n    y: 14\n    text_color: {GRAY}\n    text: \"\"\n"]
for i, n in enumerate(('CPU', 'RAM', 'Platte')):
    y = 46 + i * 24
    sv += [lbl(16, y, f'"{n}"', color=GRAY), balken(f'bar_srv{i}', 90, y + 6, 200, 10, BLUE),
           lbl(300, y, '"--"', id=f'lbl_srv{i}')]
W.append(card(15, 144, 377, 120, sv))
ps = [lbl(14, 10, '"Wer ist zuhause"', color=GRAY)]
for i in PERS:
    x = 16 + i * 71
    ps += [f"""- obj:
    id: obj_p{i}
    x: {x + 6}
    y: 36
    width: 52
    height: 52
    radius: 26
    border_width: 0
    pad_all: 0
    bg_color: 0x262D33
    clickable: false
    scrollbar_mode: "off"
    widgets:
      - label:
          id: lbl_p{i}_i
          align: CENTER
          text_font: font_m
          text: ""
""", lbl(x, 92, '""', color=GRAY, id=f'lbl_p{i}_n', extra="    width: 64\n    text_align: CENTER\n    long_mode: DOT\n")]
W.append(card(408, 144, 377, 120, ps))
for x, (icon, iid, titel, sid, click) in zip((15, 210, 405), (
        ('F0336', 'lbl_h_licht_icon', 'Licht Lukas', 'lbl_h_licht', ha('light.toggle', entity_id='light.wohnzimmer')),   # Hue-Raum "Wohnzimmer" = Lukas' Zimmer
        ('F072A', 'lbl_h_sd_icon', 'Wäsche', 'lbl_h_sd', "- lvgl.page.show: waesche"),   # nur ansehen: Steckdose ist am Display nicht schaltbar
        ('F05A9', 'lbl_h_gast_icon', 'Gast-WLAN', 'lbl_h_gast', "- lvgl.page.show: gast"))):
    W.append(card(x, 276, 180, 116, [
        lbl(14, 12, f'"\\U000{icon}"', font='icon_nav', color=GRAY, id=iid),
        lbl(14, 52, f'"{titel}"', font='font_m', extra="    width: 156\n    height: 30\n    long_mode: DOT\n"),
        lbl(14, 84, '"--"', color=GRAY, id=sid, extra="    width: 156\n    long_mode: DOT\n")], click=click))
W.append(card(600, 276, 185, 116, [
    lbl(14, 12, '"Hinweise"', color=GRAY),
    lbl(14, 38, '""', id='lbl_h_hinweise', extra="    width: 160\n    long_mode: WRAP\n")]))
pages.append(("haus", nav_onload('nav_home', 'haus'), W))

# ----- Waschmaschine: Waschgänge (10 Tage) und Strom pro Tag (30 Tage). Bewusst ohne Schalter:
# die Steckdose lässt sich am Display nicht ausschalten (Daten: sensor.display_waesche in balkonkraftwerk.yaml)
W = [lbl(24, 12, '"Waschmaschine"', font='font_l'),
     f"- label:\n    id: lbl_ws_status\n    align: TOP_RIGHT\n    x: -24\n    y: 24\n    text_font: font_m\n    text_color: {GRAY}\n    text: \"--\"\n"]
W.append(card(15, 64, 770, 178, [
    lbl(13, 5, '"Waschgänge, letzte 10 Tage"', color=ORANGE, id='lbl_ws_l_titel'), rng('lbl_ws_l_range', 5),
    "- canvas:\n    id: cv_ws_l\n    x: 13\n    y: 30\n    width: 744\n    height: 140\n"]))
W.append(card(15, 254, 770, 138, [
    lbl(13, 5, '"Strom pro Tag, letzte 30 Tage"', color=ACCENT), rng('lbl_ws_k_range', 5),
    "- canvas:\n    id: cv_ws_k\n    x: 13\n    y: 30\n    width: 744\n    height: 100\n"]))
pages.append(("waesche", nav_onload('nav_home', 'waesche') + "      - script.execute: waesche_zeigen\n", W))

PH_SCRIPTS += """  # Waschmaschine – Seite "waesche" (Daten: sensor.display_waesche)
  - id: waesche_zeigen
    then:
      - lambda: |-
          if (id(seite) != 14) return;  // nur sichtbar zeichnen; beim Oeffnen zeichnet on_load
          auto lf = disp::liste(id(ws_laeufe).state), mi = disp::liste(id(ws_minuten).state);
          auto tg = disp::teile(id(ws_tage).state, ',');
          std::vector<std::string> o1, o2;
          int summe = 0;
          for (size_t i = 0; i < mi.size(); i++) {
            int a = i < lf.size() && !std::isnan(lf[i]) ? (int) lf[i] : 0, m = std::isnan(mi[i]) ? 0 : (int) mi[i];
            summe += a;
            o1.push_back(a > 0 ? str_sprintf("%d×", a) : std::string(""));
            o2.push_back(a > 0 ? (m >= 60 ? str_sprintf("%d h %02d", m / 60, m % 60) : str_sprintf("%d min", m)) : std::string(""));
          }
          if (tg.size() != mi.size()) tg.clear();
          disp::zeichne_tage(id(cv_ws_l), 744, 140, id(font_s)->get_lv_font(), mi, o1, o2, tg, """ + ORANGE + """, """ + CARD + """, 60.0f, 0);
          lv_label_set_text(id(lbl_ws_l_titel), mi.empty() ? "Waschgänge, letzte 10 Tage" : str_sprintf("Waschgänge, letzte 10 Tage: %d", summe).c_str());
          auto le = disp::teile(id(ws_letzte).state, ';');
          std::string zl = "noch keine Daten";
          if (le.size() >= 2 && !le[0].empty()) {
            int m = atoi(le[1].c_str());
            zl = "zuletzt " + le[0] + " · " + (m >= 60 ? str_sprintf("%d h %02d min", m / 60, m % 60) : str_sprintf("%d min", m));
          }
          lv_label_set_text(id(lbl_ws_l_range), zl.c_str());
          // Strom pro Tag: Tageszahl unter jedem 2. Balken (heute immer)
          auto kw = disp::liste(id(ws_kwh).state);
          auto t30 = disp::teile(id(ws_tage30).state, ',');
          std::vector<std::string> un, leer;
          for (size_t i = 0; i < t30.size(); i++)
            un.push_back((t30.size() - 1 - i) % 2 == 0 ? t30[i] : std::string(""));
          if (t30.size() != kw.size()) un.clear();
          disp::zeichne_tage(id(cv_ws_k), 744, 100, id(font_s)->get_lv_font(), kw, leer, leer, un, """ + ACCENT + """, """ + CARD + """, 0.5f, 1);
          float ges = 0, mx = 0;
          for (float x : kw) if (!std::isnan(x)) { ges += x; mx = fmaxf(mx, x); }
          lv_label_set_text(id(lbl_ws_k_range), kw.empty() ? "noch keine Daten" : str_sprintf("gesamt %.1f kWh · max %.2f kWh/Tag", ges, mx).c_str());
"""

# ----- Saugroboter (Roborock Saros 20): Status, Was (Saugen/Wischen/beides), Etage, Räume, Start/Pause/Station
SAUGER = 'vacuum.wohnzimmer_saros_20'
def sr_btn(id, x, y, w, h, text, click, icon=None, lbl_id=None, font=None):
    s = f"- button:\n    id: {id}\n    x: {x}\n    y: {y}\n    width: {w}\n    height: {h}\n    bg_color: 0x262D33\n    pad_all: 0\n"
    s += "    on_click:\n" + ind(click.rstrip('\n'), 6) + "\n    widgets:\n"
    lid = f"\n          id: {lbl_id}" if lbl_id else ""
    fnt = f"\n          text_font: {font}" if font else ""
    if icon:
        s += f"      - label:\n          align: TOP_MID\n          y: 8\n          text_font: icon_nav\n          text: \"\\U000{icon}\"\n"
        s += f"      - label:{lid}\n          align: BOTTOM_MID\n          y: -8\n          text: \"{text}\"\n"
    else:
        s += f"      - label:{lid}{fnt}\n          align: CENTER\n          text: \"{text}\"\n"
    return s
W = []
W.append(card(15, 12, 770, 112, [
    lbl(14, 10, '"\\U000F070D"', font='icon_nav', color=ACCENT, id='lbl_sr_icon'),
    lbl(52, 14, '"Saugroboter · Saros 20"', color=GRAY),
    f"- label:\n    id: lbl_sr_akku\n    align: TOP_RIGHT\n    x: -14\n    y: 14\n    text_color: {GRAY}\n    text: \"\"\n",
    lbl(16, 44, '"--"', font='font_m', id='lbl_sr_status', extra="    width: 560\n    height: 30\n    long_mode: DOT\n"),
    lbl(16, 82, '""', color=GRAY, id='lbl_sr_info', extra="    width: 560\n    long_mode: DOT\n"),
    balken('bar_sr_akku', 610, 50, 144, 14, GREEN),
    balken('bar_sr_fort', 610, 88, 144, 8, BLUE)]))
mk = [lbl(14, 6, '"Was soll er machen?"', color=GRAY)]
for i, (m, t, ic) in enumerate((('vacuum', 'Saugen', 'F19A1'), ('mop', 'Wischen', 'F058C'), ('vac_and_mop', 'Saugen + Wischen', 'F0908'))):
    mk.append(sr_btn(f'btn_srm{i}', 14 + i * 148, 30, 142, 68, t,
                     ha('select.select_option', entity_id='select.wohnzimmer_saros_20_reinigungsmodus', option=m), icon=ic))
W.append(card(15, 136, 470, 108, mk))
ek = [lbl(14, 6, '"Etage"', color=GRAY)]
for i, (t, ic) in enumerate((('Erdgeschoss', 'F0DD2'), ('1. Stock', 'F0D80'))):
    ek.append(sr_btn(f'btn_sre{i}', 14 + i * 132, 30, 126, 68, t, ha('script.saugroboter_bereich', karte=f"'{i}'"), icon=ic))
W.append(card(497, 136, 288, 108, ek))
rk = [lbl(14, 6, '"Räume"', color=GRAY),
      f"- label:\n    align: TOP_RIGHT\n    x: -14\n    y: 6\n    text_color: {DIM}\n    text: \"keine Auswahl = ganze Etage\"\n"]
for i in range(9):   # 3 x 3, wichtige Räume zuerst (Reihenfolge in custom_templates/saugroboter.jinja)
    rk.append(sr_btn(f'btn_srr{i}', 14 + (i % 3) * 148, 32 + (i // 3) * 34, 142, 30, '', ha('script.saugroboter_raum', platz=f"'{i}'"), lbl_id=f'lbl_srr{i}'))
W.append(card(15, 256, 470, 136, rk))
W.append(card(497, 256, 288, 136, [
    sr_btn('btn_sr_start', 14, 14, 260, 60, 'Starten', ha('script.turn_on', entity_id='script.saugroboter_start_pause'), lbl_id='lbl_sr_start', font='font_m'),
    sr_btn('btn_sr_station', 14, 82, 82, 44, '\\U000F02DC', ha('vacuum.return_to_base', entity_id=SAUGER), font='icon_nav'),
    sr_btn('btn_sr_stop', 103, 82, 82, 44, '\\U000F04DB', ha('vacuum.stop', entity_id=SAUGER), font='icon_nav'),
    sr_btn('btn_sr_mehr', 192, 82, 82, 44, '\\U000F05B7', "- lvgl.page.show: saugroboter_mehr", font='icon_nav')]))
pages.append(("saugroboter", nav_onload('nav_home', 'saugroboter') + "      - script.execute: sauger_anzeigen\n", W))

# ----- Saugroboter – mehr: Saugstärke, Wischstärke, Station, Wartung
W = [lbl(24, 12, '"Saugroboter – mehr"', font='font_l'),
     sr_btn('btn_sr_zurueck', 645, 12, 140, 44, 'Zurück', "- lvgl.page.show: saugroboter")]
fk = [lbl(14, 6, '"Saugstärke"', color=GRAY)]
for i, (m, t) in enumerate((('quiet', 'Leise'), ('balanced', 'Normal'), ('turbo', 'Turbo'), ('max', 'Max'), ('max_plus', 'Max+'))):
    fk.append(sr_btn(f'btn_srf{i}', 14 + i * 70, 34, 64, 56, t, ha('vacuum.set_fan_speed', entity_id=SAUGER, fan_speed=m)))
W.append(card(15, 68, 377, 108, fk))
wk = [lbl(14, 6, '"Wischstärke"', color=GRAY)]
for i, (m, t) in enumerate((('low', 'Niedrig'), ('medium', 'Mittel'), ('high', 'Hoch'), ('extreme', 'Extrem'))):
    wk.append(sr_btn(f'btn_srw{i}', 14 + i * 87, 34, 81, 56, t,
                     ha('select.select_option', entity_id='select.wohnzimmer_saros_20_wisch_intensitat', option=m)))
W.append(card(408, 68, 377, 108, wk))
st = [lbl(14, 6, '"Station"', color=GRAY)]
for i, (e, t, ic) in enumerate((('switch.wohnzimmer_saros_20_dock_staubentleerung', 'Absaugen', 'F06CC'),
                                ('switch.wohnzimmer_saros_20_dock_moppwasche', 'Mopp waschen', 'F072A'),
                                ('switch.wohnzimmer_saros_20_dock_mopp_trocknung', 'Trocknen', 'F0917'))):
    st.append(sr_btn(f'btn_srd{i}', 14 + i * 117, 30, 111, 68, t, ha('switch.turn_on', entity_id=e), icon=ic))
st.append(sr_btn('btn_sr_suchen', 14, 106, 170, 44, 'Roboter suchen', ha('vacuum.locate', entity_id=SAUGER)))
st.append(sr_btn('btn_sr_dnd', 192, 106, 171, 44, 'Nicht stören', ha('switch.toggle', entity_id='switch.wohnzimmer_saros_20_bitte_nicht_storen')))
st.append(lbl(16, 164, '""', color=GRAY, id='lbl_sr_tanks', extra="    width: 345\n    long_mode: DOT\n"))
W.append(card(15, 188, 377, 204, st))
wt = [lbl(14, 6, '"Wartung"', color=GRAY)]
for i in range(5):
    wt += [lbl(16, 34 + i * 28, '""', id=f'lbl_srt{i}_n'),
           f"- label:\n    id: lbl_srt{i}_w\n    align: TOP_RIGHT\n    x: -14\n    y: {34 + i * 28}\n    text: \"\"\n"]
wt.append(lbl(16, 178, '""', color=GRAY, id='lbl_sr_stat', extra="    width: 345\n    long_mode: DOT\n"))
W.append(card(408, 188, 377, 204, wt))
pages.append(("saugroboter_mehr", nav_onload('nav_home', 'saugroboter_mehr') + "      - script.execute: sauger_anzeigen\n", W))

PH_SCRIPTS += """  # Saugroboter: Kachel auf der Seite Haus, Seiten saugroboter + saugroboter_mehr
  - id: sauger_anzeigen
    then:
      - lambda: |-
          auto f = disp::teile(id(sr_daten).state, ';');
          bool ok = f.size() >= 10;
          auto g = [&](int i) -> std::string { return ok ? f[i] : std::string(""); };
          std::string art = ok ? f[0] : std::string("offline");
          uint32_t farbe = art == "reinigt" ? """ + BLUE + """ : art == "pause" ? """ + ORANGE + """ : art == "fehler" || art == "offline" ? 0xEF5350
                         : art == "zurueck" ? """ + LIGHT + """ : """ + WHITE + """;
          int akku = atoi(g(2).c_str());
          std::string akku_t = ok ? g(2) + " %" : std::string("");
          std::string status = ok ? g(1) : std::string("Nicht erreichbar");
          // Kachel auf der Seite Haus
          lv_label_set_text(id(lbl_srk_status), status.c_str());
          lv_obj_set_style_text_color(id(lbl_srk_status), lv_color_hex(farbe), 0);
          lv_obj_set_style_text_color(id(lbl_srk_icon), lv_color_hex(art == "reinigt" ? """ + BLUE + """ : art == "fehler" ? 0xEF5350 : """ + GRAY + """), 0);
          lv_label_set_text(id(lbl_srk_akku), akku_t.c_str());
          lv_label_set_text(id(lbl_srk_info), g(5).c_str());
          // Seite Saugroboter
          lv_label_set_text(id(lbl_sr_status), status.c_str());
          lv_obj_set_style_text_color(id(lbl_sr_status), lv_color_hex(farbe), 0);
          lv_label_set_text(id(lbl_sr_info), g(5).c_str());
          lv_label_set_text(id(lbl_sr_akku), (ok ? "Akku " + akku_t : std::string("")).c_str());
          lv_bar_set_value(id(bar_sr_akku), akku, LV_ANIM_OFF);
          lv_obj_set_style_bg_color(id(bar_sr_akku), lv_color_hex(akku <= 20 ? 0xEF5350 : """ + GREEN + """), LV_PART_INDICATOR);
          bool laeuft = art == "reinigt" || art == "pause";
          lv_bar_set_value(id(bar_sr_fort), laeuft ? atoi(g(9).c_str()) : 0, LV_ANIM_OFF);
          if (laeuft) { """ + show('bar_sr_fort') + """} else { """ + hide('bar_sr_fort') + """}
          static const char *mods[] = {"vacuum", "mop", "vac_and_mop"};
          lv_obj_t *mb[] = {id(btn_srm0), id(btn_srm1), id(btn_srm2)};
          for (int i = 0; i < 3; i++) lv_obj_set_style_bg_color(mb[i], lv_color_hex(g(3) == mods[i] ? """ + ACCENT + """ : 0x262D33), 0);
          lv_obj_t *eb[] = {id(btn_sre0), id(btn_sre1)};
          for (int i = 0; i < 2; i++) lv_obj_set_style_bg_color(eb[i], lv_color_hex(g(4) == std::to_string(i) ? """ + ACCENT + """ : 0x262D33), 0);
          // Räume der aktuellen Etage
          auto r = disp::teile(id(sr_raeume).state, '|');
          lv_obj_t *rb[] = {""" + ', '.join(f'id(btn_srr{i})' for i in range(9)) + """};
          lv_obj_t *rl[] = {""" + ', '.join(f'id(lbl_srr{i})' for i in range(9)) + """};
          int gewaehlt = 0;
          for (int i = 0; i < 9; i++) {
            auto x = i < (int) r.size() ? disp::teile(r[i], ';') : std::vector<std::string>{};
            if (x.size() < 2 || x[0].empty()) { lv_obj_add_flag(rb[i], LV_OBJ_FLAG_HIDDEN); continue; }
            lv_obj_remove_flag(rb[i], LV_OBJ_FLAG_HIDDEN);
            lv_label_set_text(rl[i], x[0].c_str());
            bool an = x[1] == "1";
            if (an) gewaehlt++;
            lv_obj_set_style_bg_color(rb[i], lv_color_hex(an ? """ + ACCENT + """ : 0x262D33), 0);
          }
          // Start/Pause
          std::string st = art == "reinigt" ? std::string("Pause") : art == "pause" ? std::string("Fortsetzen")
                          : gewaehlt == 0 ? std::string("Ganze Etage starten")
                          : gewaehlt == 1 ? std::string("1 Raum starten") : str_sprintf("%d Räume starten", gewaehlt);
          lv_label_set_text(id(lbl_sr_start), st.c_str());
          lv_obj_set_style_bg_color(id(btn_sr_start), lv_color_hex(art == "reinigt" ? """ + ORANGE + """ : 0x2E7D32), 0);
          // Seite mehr: Saugstärke, Wischstärke, Nicht stören
          static const char *fans[] = {"quiet", "balanced", "turbo", "max", "max_plus"};
          lv_obj_t *fb[] = {""" + ', '.join(f'id(btn_srf{i})' for i in range(5)) + """};
          for (int i = 0; i < 5; i++) lv_obj_set_style_bg_color(fb[i], lv_color_hex(g(6) == fans[i] ? """ + ACCENT + """ : 0x262D33), 0);
          static const char *wis[] = {"low", "medium", "high", "extreme"};
          lv_obj_t *wb[] = {""" + ', '.join(f'id(btn_srw{i})' for i in range(4)) + """};
          for (int i = 0; i < 4; i++) lv_obj_set_style_bg_color(wb[i], lv_color_hex(g(7) == wis[i] ? """ + ACCENT + """ : 0x262D33), 0);
          lv_obj_set_style_bg_color(id(btn_sr_dnd), lv_color_hex(g(8) == "on" ? """ + GREEN + """ : 0x262D33), 0);
          // Station: Tanks
          auto t = disp::teile(id(sr_station).state, ';');
          bool frisch = t.size() > 0 && t[0] == "1", schmutz = t.size() > 1 && t[1] == "1", mittel = t.size() > 2 && t[2] == "1";
          std::string tanks = std::string(frisch ? "Frischwasser LEER" : "Frischwasser ok") + " · " + (schmutz ? "Schmutzwasser VOLL" : "Schmutzwasser ok")
                            + (mittel ? " · Reiniger leer" : "");
          lv_label_set_text(id(lbl_sr_tanks), tanks.c_str());
          lv_obj_set_style_text_color(id(lbl_sr_tanks), lv_color_hex(frisch || schmutz || mittel ? 0xFF7043 : """ + GRAY + """), 0);
          // Wartung
          auto w = disp::teile(id(sr_wartung).state, '|');
          lv_obj_t *wn[] = {""" + ', '.join(f'id(lbl_srt{i}_n)' for i in range(5)) + """};
          lv_obj_t *ww[] = {""" + ', '.join(f'id(lbl_srt{i}_w)' for i in range(5)) + """};
          for (int i = 0; i < 5; i++) {
            auto x = i < (int) w.size() ? disp::teile(w[i], ';') : std::vector<std::string>{};
            bool da = x.size() >= 3;
            lv_label_set_text(wn[i], da ? x[0].c_str() : "");
            lv_label_set_text(ww[i], da ? x[1].c_str() : "");
            lv_obj_set_style_text_color(ww[i], lv_color_hex(da && x[2] == "1" ? 0xFF7043 : """ + WHITE + """), 0);
          }
          auto s = disp::teile(id(sr_statistik).state, ';');
          lv_label_set_text(id(lbl_sr_stat), s.size() >= 3 ? (s[0] + " Reinigungen · " + s[1] + " m² · " + s[2] + " h").c_str() : "");
"""

# ----- Sprit: Avia Diesenbach gross, 24-h-Verlauf, Tankstellen in der Naehe
W = []
kopf = [lbl(14, 10, '"\\U000F0298"', font='icon_nav', color=ACCENT),
        lbl(52, 14, '"Avia Diesenbach · An der Hasler Zell 3"', color=GRAY),
        f"- label:\n    id: lbl_sp_status\n    align: TOP_RIGHT\n    x: -14\n    y: 14\n    text_color: {GRAY}\n    text: \"\"\n"]
for i, (n, x) in enumerate((('Diesel', 16), ('Super E5', 272), ('Super E10', 528))):
    kopf += [lbl(x, 50, f'"{n}"', color=GRAY),
             lbl(x, 72, '"--"', font='font_l', id=f'lbl_sp_p{i}'),
             lbl(x, 118, '""', color=GRAY, id=f'lbl_sp_s{i}', extra="    width: 220\n    height: 22\n    long_mode: DOT\n")]
W.append(card(15, 12, 770, 150, kopf))
vl = [lbl(14, 10, '"Verlauf 24 h"', color=GRAY)]
for i, (n, cid, farbe, y) in enumerate((('Diesel', 'cv_sp_d', '0xFFD54F', 38), ('Super E5', 'cv_sp_e', GREEN, 112))):
    vl += [lbl(14, y + 8, f'"{n}"', color=farbe),
           lbl(14, y + 32, '""', color=GRAY, id=f'lbl_sp_tief{i}'),
           f"- canvas:\n    id: {cid}\n    x: 108\n    y: {y}\n    width: 255\n    height: 64\n"]
vl += [lbl(108, 186, '"-24 h"', color=DIM), lbl(323, 186, '"jetzt"', color=DIM)]
W.append(card(15, 174, 377, 218, vl, click="- script.execute: sprit_verlauf"))
nl = [lbl(14, 10, '"In der Nähe"', color=GRAY)] + [lbl(x, 10, f'"{n}"', color=GRAY) for n, x in (('Diesel', 170), ('E5', 240), ('E10', 306))]
for i in range(5):
    y = 42 + i * 34
    nl += [lbl(14, y, '""', id=f'lbl_spl{i}_n', extra="    width: 150\n    long_mode: DOT\n")]
    nl += [lbl(x, y, '""', id=f'lbl_spl{i}_{k}') for k, x in enumerate((170, 240, 306))]
W.append(card(408, 174, 377, 218, nl))
pages.append(("sprit", nav_onload('nav_home', 'sprit') + "      - script.execute: sprit_verlauf\n", W))

# ----- Raum-Detail
W = []
W.append(lbl(24, 12, '""', font='font_l', id='lbl_r_name'))
W += zeit_buttons('')
for key, title, y, col in (('t', 'Temperatur, letzte 24 h', 68, TEMP), ('h', 'Luftfeuchte, letzte 24 h', 230, BLUE)):
    W.append(card(15, y, 770, 156, [
        lbl(13, 8, f'"{title}"', color=col, id=f'lbl_r_{key}_titel'),
        f"- label:\n    id: lbl_r_{key}_range\n    align: TOP_RIGHT\n    x: -13\n    y: 8\n    text_color: {GRAY}\n    text: \"\"\n",
        f"- canvas:\n    id: cv_r_{key}\n    x: 13\n    y: 34\n    width: 744\n    height: 92\n"] + axis(130, 744, ids=(f'ax_{key}0', f'ax_{key}1'))))
pages.append(("raum", nav_onload('nav_klima', 'raum') + "      - script.execute: raum_zeigen\n", W))

# ----- Wetter
W = []
W.append(card(15, 12, 300, 170, [
    lbl(14, 14, '""', font='icon_l', color='0xFFD54F', id='lbl_w_icon'),
    lbl(130, 18, '"--°"', font='font_l', id='lbl_w_temp'),
    lbl(132, 66, '""', font='font_m', id='lbl_w_text'),
    lbl(18, 128, '""', color=BLUE, id='lbl_w_feuchte'),
    lbl(160, 128, '""', color=GRAY, id='lbl_w_wind')], click="- lvgl.page.show: wetter"))
hw = [lbl(14, 8, '"Nächste 24 Stunden"', color=GRAY)]
for i in range(8):
    x = 11 + i * 54; ex = "    width: 54\n    text_align: CENTER\n"
    hw += [lbl(x, 34, '""', color=GRAY, id=f'wh{i}_zeit', extra=ex),
           lbl(x, 58, '""', font='icon_s', color='0xFFD54F', id=f'wh{i}_icon', extra=ex),
           lbl(x, 100, '""', font='font_m', id=f'wh{i}_temp', extra=ex),
           lbl(x, 134, '""', color=BLUE, id=f'wh{i}_regen', extra=ex)]
W.append(card(330, 12, 455, 170, hw))
for i in range(5):
    ex = "    width: 145\n    text_align: CENTER\n"
    W.append(card(15 + i * 156, 194, 145, 198, [
        lbl(0, 8, '""', font='font_m', id=f'wd{i}_tag', extra=ex),
        lbl(0, 40, '""', font='icon_m', color='0xFFD54F', id=f'wd{i}_icon', extra=ex),
        lbl(0, 100, '""', font='font_l', id=f'wd{i}_max', extra=ex),
        lbl(0, 142, '""', font='font_m', color=GRAY, id=f'wd{i}_min', extra=ex),
        lbl(0, 172, '""', color=BLUE, id=f'wd{i}_regen', extra=ex)]))
pages.append(("wetter", nav_onload('nav_wetter'), W))

# ----- Optionen: links Schalter, rechts Tasten, unten Info
W = []
def option(y, titel, text, sw_id, farbe, on_change, text_id=None):
    """Kompakte Zeile: Titel, kurzer grauer Text darunter, Schalter rechts."""
    return card(15, y, 500, 66, [
        lbl(18, 7, f'"{titel}"', font='font_m'),
        lbl(18, 38, f'"{text}"', color=GRAY, id=text_id, extra="    width: 380\n    long_mode: DOT\n"),
        f"""- switch:
    id: {sw_id}
    align: RIGHT_MID
    x: -18
    width: 80
    height: 42
    state:
      checked: true
    indicator:
      checked:
        bg_color: {farbe}
    on_change:
""" + ind(on_change, 6) + "\n"])

def an_aus(an, aus):
    return "- if:\n    condition:\n      lambda: return x;\n    then:\n" + ind(an.rstrip('\n'), 6) + "\n    else:\n" + ind(aus.rstrip('\n'), 6)

W.append(option(12, 'Nachtmodus', 'Von 22 bis 6 Uhr Bildschirm aus', 'sw_nacht', ACCENT,
                an_aus("- switch.turn_on: nachtmodus", "- switch.turn_off: nachtmodus")))
# Werbeblocker (AdGuard Home): Aus = 30 Minuten Pause (Skript in HA), danach geht er von selbst wieder an
W.append(option(86, 'Werbeblocker', '...', 'sw_adguard', GREEN,
                an_aus(ha('switch.turn_on', entity_id='switch.adguard_home_schutz'),
                       ha('script.werbeblocker_pausieren', minuten="'30'")), text_id='lbl_adguard'))
# Music Assistant (Musik-Server auf dem Homeserver) an/aus, spart RAM
W.append(option(160, 'Music Assistant', '...', 'sw_musik', ACCENT,
                an_aus(ha('switch.turn_on', entity_id='switch.music_assistant'),
                       ha('switch.turn_off', entity_id='switch.music_assistant')), text_id='lbl_musik_opt'))
W.append(option(234, 'Diashow als Bildschirmschoner', 'Nach 5 Minuten ohne Berührung Fotos zeigen', 'sw_dia', BLUE,
                an_aus("- switch.turn_on: diashow_schoner", "- switch.turn_off: diashow_schoner")))
for y, icon, text, click in ((12, 'F05A9', 'Gast-WLAN', "- lvgl.page.show: gast"),
                             (112, 'F02F9', 'Diashow', "- lvgl.page.show: diashow"),
                             (212, 'F0D90', 'Bildschirm aus', "- switch.turn_off: backlight")):
    W.append(text_btn(530, y, 255, 88, icon, text, click))
W.append(card(15, 310, 770, 82, [
    lbl(20, 14, '"..."', color=GRAY, id='lbl_info'),
    lbl(400, 14, '""', color=GRAY, id='lbl_info2')]))
pages.append(("einstellungen", nav_onload('nav_display', 'einstellungen',
    "          lv_obj_set_state(id(sw_musik), LV_STATE_CHECKED, id(ma_an).state);\n"
    "          lv_obj_set_state(id(sw_adguard), LV_STATE_CHECKED, id(adguard_schutz).state);\n"), W))

for pid, onload, widgets in pages:
    L.append(f"    - id: {pid}\n      scrollbar_mode: \"off\"\n" + ind(onload, 2) + "      widgets:\n")
    L.append(ind(''.join(widgets).rstrip('\n'), 8) + '\n')
P(''.join(L))

txt = ''.join(out)
# Phasen-Skripte ans Ende des script-Blocks (vor binary_sensor) einfuegen
txt = txt.replace("\nbinary_sensor:\n", PH_SCRIPTS + "\nbinary_sensor:\n", 1).replace("  # Phasen: Strom und Spannung in einer Zeile\n\ntext_sensor", "\ntext_sensor")
open(sys.argv[1], 'w').write(txt)
