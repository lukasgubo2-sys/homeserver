// Hilfsfunktionen fuer das Wohnzimmer-Display: Verlaufsgraphen auf LVGL-Canvas zeichnen,
// Listen aus Home Assistant zerlegen, Wetterzustand -> Symbol/Text.
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <string>
#include <vector>
#include "lvgl.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/application.h"

namespace disp {

using esphome::millis;
using esphome::str_sprintf;

// "19.5,19.6,,19.8" -> {19.5, 19.6, NAN, 19.8}  (leer = kein Wert)
inline std::vector<float> liste(const std::string &s) {
  std::vector<float> v;
  if (s.empty() || s == "unknown" || s == "unavailable") return v;
  size_t i = 0;
  while (true) {
    size_t j = s.find(',', i);
    std::string t = s.substr(i, j == std::string::npos ? std::string::npos : j - i);
    v.push_back(t.empty() ? NAN : strtof(t.c_str(), nullptr));
    if (j == std::string::npos) break;
    i = j + 1;
  }
  return v;
}

inline std::vector<std::string> teile(const std::string &s, char sep) {
  std::vector<std::string> v;
  size_t i = 0;
  while (true) {
    size_t j = s.find(sep, i);
    v.push_back(s.substr(i, j == std::string::npos ? std::string::npos : j - i));
    if (j == std::string::npos) break;
    i = j + 1;
  }
  return v;
}

struct Spanne {
  float lo = NAN, hi = NAN;
  bool ok() const { return !std::isnan(lo); }
};

inline Spanne min_max(const std::vector<float> &v) {
  Spanne s;
  for (float x : v) {
    if (std::isnan(x)) continue;
    if (std::isnan(s.lo) || x < s.lo) s.lo = x;
    if (std::isnan(s.hi) || x > s.hi) s.hi = x;
  }
  return s;
}

// LVGL arbeitet offene Zeichenbefehle einer Ebene mit quadratischem Aufwand ab (jeder neue Befehl
// wird gegen alle offenen geprueft). Ein 744-px-Graph hat ~850 Befehle -> mehrere Sekunden; kommen
// viele Updates gleichzeitig (volle Stunde, HA-Neustart), schlug der Task-Watchdog (5 s) zu und das
// Display startete neu. Deshalb: nach je 32 Befehlen zeichnen lassen und den Watchdog fuettern.
inline lv_obj_t *&akt_canvas() { static lv_obj_t *c = nullptr; return c; }
inline int &offene_befehle() { static int n = 0; return n; }
inline void ebene_start(lv_obj_t *cv, lv_layer_t *L) {
  akt_canvas() = cv;
  offene_befehle() = 0;
  lv_canvas_init_layer(cv, L);
}
inline void ebene_ende(lv_obj_t *cv, lv_layer_t *L) {
  lv_canvas_finish_layer(cv, L);
  akt_canvas() = nullptr;
  esphome::App.feed_wdt();
}
inline void paket(lv_layer_t *L) {
  if (akt_canvas() == nullptr || ++offene_befehle() < 32) return;
  offene_befehle() = 0;
  lv_canvas_finish_layer(akt_canvas(), L);
  lv_canvas_init_layer(akt_canvas(), L);
  esphome::App.feed_wdt();
}

inline void linie(lv_layer_t *L, float x1, float y1, float x2, float y2, uint32_t farbe, int breite,
                  lv_opa_t opa = LV_OPA_COVER, int strich = 0) {
  lv_draw_line_dsc_t d;
  lv_draw_line_dsc_init(&d);
  d.color = lv_color_hex(farbe);
  d.width = breite;
  d.opa = opa;
  d.round_start = d.round_end = breite > 1;
  d.dash_width = strich;
  d.dash_gap = strich;
  d.p1.x = x1; d.p1.y = y1; d.p2.x = x2; d.p2.y = y2;
  lv_draw_line(L, &d);
  paket(L);
}

inline void raster(lv_layer_t *L, int W, int H, int teile_y) {
  for (int k = 1; k < teile_y; k++) {
    int y = H * k / teile_y;
    linie(L, 0, y, W - 1, y, 0x2C343C, 1, LV_OPA_COVER, 4);
  }
}

// Verlauf als Linie mit zarter Flaeche darunter, rechtsbuendig (letzter Wert = rechter Rand).
// n = Anzahl Werte fuer die volle Breite, min_spanne = kleinste y-Spanne (sonst wirkt Rauschen riesig).
// ab_null = y-Achse beginnt bei 0 (fuer Leistungen), sonst automatisch um min..max.
inline Spanne zeichne_linie(lv_obj_t *cv, int W, int H, const std::vector<float> &alle, int n, uint32_t farbe,
                            uint32_t bg, float min_spanne, int raster_y, bool ab_null = false) {
  std::vector<float> v(alle.size() > (size_t) n ? alle.end() - n : alle.begin(), alle.end());
  lv_canvas_fill_bg(cv, lv_color_hex(bg), LV_OPA_COVER);
  Spanne s = min_max(v);
  lv_layer_t L;
  ebene_start(cv, &L);
  if (raster_y > 1) raster(&L, W, H, raster_y);
  if (s.ok()) {
    float lo = s.lo, hi = s.hi;
    if (ab_null) {
      lo = 0;
      hi = fmaxf(hi, min_spanne) * 1.1f;
    } else {
      if (hi - lo < min_spanne) {
        float m = (hi + lo) / 2;
        lo = m - min_spanne / 2;
        hi = m + min_spanne / 2;
      }
      float pad = (hi - lo) * 0.12f;
      lo -= pad;
      hi += pad;
    }
    int off = n - (int) v.size();
    auto X = [&](int k) { return (float) (k + off) * (W - 1) / (n - 1); };
    auto Y = [&](float w) { return (H - 1) - (w - lo) / (hi - lo) * (H - 3) - 1; };
    for (size_t k = 0; k + 1 < v.size(); k++) {
      if (std::isnan(v[k]) || std::isnan(v[k + 1])) continue;
      float xa = X(k), xb = X(k + 1), ya = Y(v[k]), yb = Y(v[k + 1]);
      for (int x = (int) ceilf(xa); x < (int) ceilf(xb); x++) {  // Flaeche spaltenweise
        float y = ya + (yb - ya) * (x - xa) / (xb - xa);
        linie(&L, x, y, x, H - 1, farbe, 1, LV_OPA_20);
      }
    }
    for (size_t k = 0; k + 1 < v.size(); k++) {
      if (std::isnan(v[k]) || std::isnan(v[k + 1])) continue;
      linie(&L, X(k), Y(v[k]), X(k + 1), Y(v[k + 1]), farbe, 3);
    }
    if (!v.empty() && !std::isnan(v.back())) {  // Punkt am aktuellen Wert
      lv_draw_arc_dsc_t a;
      lv_draw_arc_dsc_init(&a);
      a.color = lv_color_hex(farbe);
      a.center.x = (int32_t) X(v.size() - 1);
      a.center.y = (int32_t) Y(v.back());
      a.radius = 4;
      a.width = 4;
      a.start_angle = 0;
      a.end_angle = 360;
      lv_draw_arc(&L, &a);
      paket(&L);
    }
  }
  ebene_ende(cv, &L);
  return s;
}

// die letzten n Werte einer Liste
inline std::vector<float> letzte(const std::vector<float> &v, int n) {
  return std::vector<float>(v.size() > (size_t) n ? v.end() - n : v.begin(), v.end());
}

// Leistungswerte (W, je Wert ein Zeitabschnitt von h Stunden) -> Energie in kWh, getrennt nach
// positiv (Bezug) und negativ (Einspeisung)
struct Energie {
  float bezug = 0, einsp = 0;
  bool ok = false;
};
inline Energie energie(const std::vector<float> &v, float h) {
  Energie e;
  for (float x : v) {
    if (std::isnan(x)) continue;
    e.ok = true;
    if (x > 0) e.bezug += x * h / 1000.0f;
    else e.einsp -= x * h / 1000.0f;
  }
  return e;
}

// Netzleistung als Balken: positiv (Bezug) nach oben, negativ (Einspeisung) nach unten.
inline Spanne zeichne_balken(lv_obj_t *cv, int W, int H, const std::vector<float> &alle, int n, uint32_t c_pos,
                             uint32_t c_neg, uint32_t bg) {
  std::vector<float> v(alle.size() > (size_t) n ? alle.end() - n : alle.begin(), alle.end());
  lv_canvas_fill_bg(cv, lv_color_hex(bg), LV_OPA_COVER);
  Spanne s = min_max(v);
  lv_layer_t L;
  ebene_start(cv, &L);
  raster(&L, W, H, 4);
  float hi = s.ok() ? fmaxf(s.hi, 300.0f) : 1000.0f;
  float lo = s.ok() ? fminf(s.lo, 0.0f) : 0.0f;
  hi += (hi - lo) * 0.06f;
  auto Y = [&](float w) { return (int) ((H - 1) - (w - lo) / (hi - lo) * (H - 1)); };
  int y0 = Y(0);
  int off = n - (int) v.size();
  lv_draw_rect_dsc_t r;
  lv_draw_rect_dsc_init(&r);
  r.radius = 1;
  for (size_t k = 0; k < v.size(); k++) {
    if (std::isnan(v[k])) continue;
    int x1 = (int) ((k + off) * W / n), x2 = (int) ((k + off + 1) * W / n) - 2;
    if (x2 < x1) x2 = x1;
    int y = Y(v[k]);
    lv_area_t a;
    a.x1 = x1; a.x2 = x2;
    a.y1 = y < y0 ? y : y0;
    a.y2 = y < y0 ? y0 : y;
    if (a.y2 - a.y1 < 1) a.y1 = a.y2 - 1;
    r.bg_color = lv_color_hex(v[k] >= 0 ? c_pos : c_neg);
    lv_draw_rect(&L, &r, &a);
    paket(&L);
  }
  linie(&L, 0, y0, W - 1, y0, 0x56616B, 1);
  ebene_ende(cv, &L);
  return s;
}

// Tagesbalken (aeltester Tag links): je Balken bis zu zwei Textzeilen darueber (oben1 hell, oben2 grau)
// und eine darunter (unten, leer = keine). NAN = kein Wert (kein Balken). min_hi = kleinste Skala.
// slot: jede Grafik eigener Textspeicher, weil LVGL die Texte erst spaeter zeichnet.
inline void zeichne_tage(lv_obj_t *cv, int W, int H, const lv_font_t *font, const std::vector<float> &v,
                         const std::vector<std::string> &oben1, const std::vector<std::string> &oben2,
                         const std::vector<std::string> &unten, uint32_t farbe, uint32_t bg, float min_hi, int slot) {
  static std::vector<std::string> speicher[4][3];
  if (slot < 0 || slot > 3) return;
  speicher[slot][0] = oben1;
  speicher[slot][1] = oben2;
  speicher[slot][2] = unten;
  auto &o1 = speicher[slot][0], &o2 = speicher[slot][1], &un = speicher[slot][2];
  lv_canvas_fill_bg(cv, lv_color_hex(bg), LV_OPA_COVER);
  int n = v.size();
  if (n == 0) return;
  int zeilen_oben = (o1.empty() ? 0 : 1) + (o2.empty() ? 0 : 1);
  int top = zeilen_oben * 20 + 2, bottom = un.empty() ? H - 1 : H - 24;
  Spanne s = min_max(v);
  float hi = s.ok() ? fmaxf(s.hi, min_hi) : min_hi;
  lv_layer_t L;
  ebene_start(cv, &L);
  lv_draw_rect_dsc_t r;
  lv_draw_rect_dsc_init(&r);
  r.radius = 2;
  r.bg_color = lv_color_hex(farbe);
  for (int k = 0; k < n; k++) {
    int x1 = k * W / n, x2 = (k + 1) * W / n - 1;
    int gap = (x2 - x1) / 6 + 1;
    int y = bottom;
    if (!std::isnan(v[k]) && v[k] > 0) {
      y = bottom - (int) (v[k] / hi * (bottom - top));
      if (y > bottom - 2) y = bottom - 2;
      lv_area_t a = {x1 + gap, y, x2 - gap, bottom};
      lv_draw_rect(&L, &r, &a);
      paket(&L);
    }
    auto text = [&](const std::string &t, int ty, uint32_t c) {
      if (t.empty()) return;
      lv_draw_label_dsc_t d;
      lv_draw_label_dsc_init(&d);
      d.font = font;
      d.align = LV_TEXT_ALIGN_CENTER;
      d.color = lv_color_hex(c);
      d.text = t.c_str();
      lv_area_t ta = {x1 - 6, ty, x2 + 6, ty + 20};
      lv_draw_label(&L, &d, &ta);
      paket(&L);
    };
    int ty = y - zeilen_oben * 20 - 1;
    if (k < (int) o1.size()) text(o1[k], ty, 0xE8EAED);
    if (k < (int) o2.size()) text(o2[k], ty + (o1.empty() ? 0 : 20), 0x9AA4AD);
    if (k < (int) un.size()) text(un[k], bottom + 3, k == n - 1 ? 0xF9A825 : 0x9AA4AD);
  }
  linie(&L, 0, bottom, W - 1, bottom, 0x56616B, 1);
  ebene_ende(cv, &L);
}

// Kompressor der Waermepumpe: je Abschnitt ein Balken mit dem Anteil "an" (0..100 %, feste Skala)
// und oben eine Marke fuer jeden Abschnitt mit Kompressorstart (starts > 0).
inline void zeichne_kompressor(lv_obj_t *cv, int W, int H, const std::vector<float> &anteil_alle,
                               const std::vector<float> &starts_alle, int n, uint32_t farbe, uint32_t c_start,
                               uint32_t bg) {
  auto anteil = letzte(anteil_alle, n), starts = letzte(starts_alle, n);
  lv_canvas_fill_bg(cv, lv_color_hex(bg), LV_OPA_COVER);
  lv_layer_t L;
  ebene_start(cv, &L);
  const int top = 7;  // Platz fuer die Start-Marken
  linie(&L, 0, top, W - 1, top, 0x2C343C, 1, LV_OPA_COVER, 4);  // 100 %
  lv_draw_rect_dsc_t r;
  lv_draw_rect_dsc_init(&r);
  r.radius = 1;
  int off = n - (int) anteil.size();
  for (size_t k = 0; k < anteil.size(); k++) {
    float a = anteil[k];
    if (std::isnan(a) || a <= 0) continue;
    lv_area_t ar;
    ar.x1 = (int) ((k + off) * W / n);
    ar.x2 = (int) ((k + off + 1) * W / n) - 1;
    ar.y2 = H - 1;
    ar.y1 = H - 1 - (int) (fminf(a, 100.0f) / 100.0f * (H - 1 - top));
    if (ar.y2 - ar.y1 < 1) ar.y1 = ar.y2 - 1;
    r.bg_color = lv_color_hex(farbe);
    lv_draw_rect(&L, &r, &ar);
    paket(&L);
  }
  off = n - (int) starts.size();
  r.radius = 2;
  r.bg_color = lv_color_hex(c_start);
  for (size_t k = 0; k < starts.size(); k++) {
    if (std::isnan(starts[k]) || starts[k] < 1) continue;
    int xm = (int) ((k + off + 0.5f) * W / n);
    lv_area_t ar;
    ar.x1 = xm - 2; ar.x2 = xm + 2;
    ar.y1 = 0; ar.y2 = top - 2;
    lv_draw_rect(&L, &r, &ar);
    paket(&L);
  }
  ebene_ende(cv, &L);
}

// Summe ohne fehlende Werte
inline float summe(const std::vector<float> &v) {
  float s = 0;
  for (float x : v)
    if (!std::isnan(x)) s += x;
  return s;
}

inline const char *wetter_icon(const std::string &c) {
  if (c == "sunny") return "\U000F0599";
  if (c == "clear-night") return "\U000F0594";
  if (c == "partlycloudy") return "\U000F0595";
  if (c == "cloudy") return "\U000F0590";
  if (c == "fog") return "\U000F0591";
  if (c == "hail") return "\U000F0592";
  if (c == "lightning") return "\U000F0593";
  if (c == "lightning-rainy") return "\U000F067E";
  if (c == "pouring") return "\U000F0596";
  if (c == "rainy") return "\U000F0597";
  if (c == "snowy") return "\U000F0598";
  if (c == "snowy-rainy") return "\U000F067F";
  if (c == "windy") return "\U000F059D";
  if (c == "windy-variant") return "\U000F059E";
  return "\U000F05D6";
}

// ---------- Musik

// Sekunden mit Nachkommastellen: Uhrzeit von Home Assistant (nur ganze Sekunden) + millis() seit
// dem letzten Sekundenwechsel -> fuer Fortschrittsbalken und Songtext genau genug.
inline double jetzt_s(time_t ts) {
  static time_t letzte = 0;
  static uint32_t ms = 0;
  if (ts != letzte) {
    letzte = ts;
    ms = millis();
  }
  return (double) letzte + (millis() - ms) / 1000.0;
}

// Position im Titel in Sekunden: beim Abspielen aus dem Startzeitpunkt (Text, Unix-Sekunden),
// sonst die zuletzt gemeldete Position.
inline double musik_position(const std::string &status, const std::string &start, float pos, time_t ts) {
  if (status == "playing" && !start.empty() && ts > 0) {
    double s = strtod(start.c_str(), nullptr);
    if (s > 0) return jetzt_s(ts) - s;
  }
  return std::isnan(pos) ? 0.0 : pos;
}

inline std::string mmss(double s) {
  if (s < 0 || std::isnan(s)) s = 0;
  int x = (int) s;
  return str_sprintf("%d:%02d", x / 60, x % 60);
}

// Listen aus Home Assistant, die Tasten brauchen (Lautsprecher, Playlists)
inline std::vector<std::string> &spieler_ids() { static std::vector<std::string> v; return v; }
inline std::vector<std::string> &playlist_uris() { static std::vector<std::string> v; return v; }
inline std::vector<std::string> &playlist_namen() { static std::vector<std::string> v; return v; }
inline std::vector<std::string> &radio_uris() { static std::vector<std::string> v; return v; }

// Songtext: "[mm:ss.xx] Zeile" (synchron) oder reiner Text
struct LyrZeile {
  int ms;
  std::string text;
};
inline std::vector<LyrZeile> &songtext() { static std::vector<LyrZeile> v; return v; }

inline void songtext_laden(const std::string &s) {
  auto &v = songtext();
  v.clear();
  for (auto &zeile : teile(s, '\n')) {
    int mm, ss, cs = 0, n = 0;
    if (zeile.size() > 6 && zeile[0] == '[' && sscanf(zeile.c_str(), "[%d:%d.%d]%n", &mm, &ss, &cs, &n) >= 2 && n > 0) {
      std::string t = zeile.substr(n);
      while (!t.empty() && t[0] == ' ') t.erase(0, 1);
      while (!t.empty() && (t.back() == '\r' || t.back() == ' ')) t.pop_back();
      // Hundertstel oder Tausendstel
      int bruch = cs < 100 ? cs * 10 : cs;
      v.push_back({(mm * 60 + ss) * 1000 + bruch, t.empty() ? std::string("…") : t});
    }
  }
}

// Index der aktuellen Zeile (-1 = vor der ersten Zeile)
inline int songtext_index(double pos_s) {
  auto &v = songtext();
  int ms = (int) (pos_s * 1000) + 250;  // minimal vorauseilen, wirkt natuerlicher
  int i = -1;
  for (size_t k = 0; k < v.size() && v[k].ms <= ms; k++) i = k;
  return i;
}

inline const char *songtext_zeile(int i) {
  auto &v = songtext();
  return (i >= 0 && i < (int) v.size()) ? v[i].text.c_str() : "";
}

// ---------- Kalender (Kategorien: m Muell, g Geburtstag, s Sport, f Formel 1, r MotoGP,
// b FC Bayern, h Feiertag, k Familie)

inline uint32_t kat_farbe(char k) {
  switch (k) {
    case 'm': return 0xA1887F;
    case 'g': return 0xF06292;
    case 's': return 0x64B5F6;
    case 'f': return 0xE0E0E0;
    case 'r': return 0xFFA726;
    case 'b': return 0xEF5350;
    case 'h': return 0xFFD54F;
    default: return 0x81C784;
  }
}

inline const char *kat_icon(char k) {
  switch (k) {
    case 'm': return "\U000F0A7A";  // Muelltonne
    case 'g': return "\U000F00EB";  // Kuchen
    case 's': return "\U000F0538";  // Pokal
    case 'f': return "\U000F023C";  // Zielflagge
    case 'r': return "\U000F037C";  // Motorrad
    case 'b': return "\U000F04B8";  // Fussball
    case 'h': return "\U000F1056";  // Party
    default: return "\U000F00ED";   // Kalender
  }
}

// Monatsansicht: 7 Spalten (Mo-So), Tageszahl, heute als Kreis, darunter je Termin-Kategorie ein Punkt.
// monat = "Jahr;Monat;Wochentag des 1. (0 = Mo);Tage im Monat;heute", tage = "kats,kats,..." je Tag.
inline void zeichne_monat(lv_obj_t *cv, int W, int H, const lv_font_t *font, const std::string &monat,
                          const std::string &tage, uint32_t bg) {
  static char zahl[31][3];
  lv_canvas_fill_bg(cv, lv_color_hex(bg), LV_OPA_COVER);
  auto m = teile(monat, ';');
  if (m.size() < 5) return;
  int wd1 = atoi(m[2].c_str()), n = atoi(m[3].c_str()), heute = atoi(m[4].c_str());
  auto kats = teile(tage, ',');
  int cw = W / 7, ch = H / 6;
  lv_layer_t L;
  ebene_start(cv, &L);
  for (int d = 1; d <= n && d <= 31; d++) {
    int zelle = wd1 + d - 1, sx = (zelle % 7) * cw, sy = (zelle / 7) * ch;
    if (d == heute) {
      lv_draw_rect_dsc_t r;
      lv_draw_rect_dsc_init(&r);
      r.bg_color = lv_color_hex(0xF9A825);
      r.radius = LV_RADIUS_CIRCLE;
      lv_area_t a = {sx + cw / 2 - 16, sy + 2, sx + cw / 2 + 15, sy + 33};
      lv_draw_rect(&L, &r, &a);
      paket(&L);
    }
    snprintf(zahl[d - 1], sizeof(zahl[0]), "%d", d);
    lv_draw_label_dsc_t t;
    lv_draw_label_dsc_init(&t);
    t.font = font;
    t.align = LV_TEXT_ALIGN_CENTER;
    t.text = zahl[d - 1];
    bool wochenende = zelle % 7 >= 5;
    t.color = lv_color_hex(d == heute ? 0x10161A : d < heute ? 0x5F6B75 : wochenende ? 0xFFB74D : 0xE8EAED);
    lv_area_t ta = {sx, sy + 7, sx + cw - 1, sy + 31};
    lv_draw_label(&L, &t, &ta);
    paket(&L);
    std::string k = d - 1 < (int) kats.size() ? kats[d - 1] : "";
    int anzahl = k.size() > 3 ? 3 : k.size();
    for (int i = 0; i < anzahl; i++) {
      lv_draw_rect_dsc_t p;
      lv_draw_rect_dsc_init(&p);
      p.bg_color = lv_color_hex(kat_farbe(k[i]));
      p.bg_opa = d < heute ? LV_OPA_40 : LV_OPA_COVER;
      p.radius = LV_RADIUS_CIRCLE;
      int px = sx + cw / 2 - (anzahl * 9 - 3) / 2 + i * 9;
      lv_area_t a = {px, sy + 38, px + 5, sy + 43};
      lv_draw_rect(&L, &p, &a);
      paket(&L);
    }
  }
  ebene_ende(cv, &L);
}

inline const char *wetter_text(const std::string &c) {
  if (c == "sunny") return "Sonnig";
  if (c == "clear-night") return "Klar";
  if (c == "partlycloudy") return "Teils bewölkt";
  if (c == "cloudy") return "Bewölkt";
  if (c == "fog") return "Nebel";
  if (c == "hail") return "Hagel";
  if (c == "lightning" || c == "lightning-rainy") return "Gewitter";
  if (c == "pouring") return "Starkregen";
  if (c == "rainy") return "Regen";
  if (c == "snowy") return "Schnee";
  if (c == "snowy-rainy") return "Schneeregen";
  if (c == "windy" || c == "windy-variant") return "Windig";
  if (c == "exceptional") return "Unwetter";
  return "--";
}

// Diashow: Reihenfolge gemischt, jedes Foto einmal pro Runde; merkt sich den Verlauf fuer "zurueck".
// richtung 1 = naechstes, -1 = vorheriges Foto. Gibt den Index ins Fotoverzeichnis zurueck (-1 = keins).
inline int dia_index(int n, int richtung) {
  static std::vector<int> folge;   // bisher gezeigte + geplante Fotos
  static int pos = -1, anzahl = -1;
  if (n <= 0) return -1;
  if (n != anzahl) { folge.clear(); pos = -1; anzahl = n; }   // Fotos geaendert -> neu mischen
  if (richtung < 0) {
    if (pos > 0) pos--;
    return pos >= 0 ? folge[pos] : 0;
  }
  if (pos + 1 >= (int) folge.size()) {
    // neue Runde mischen; nicht mit dem gerade gezeigten Foto beginnen
    std::vector<int> runde(n);
    for (int i = 0; i < n; i++) runde[i] = i;
    for (int i = n - 1; i > 0; i--) std::swap(runde[i], runde[random_uint32() % (i + 1)]);
    if (n > 1 && !folge.empty() && runde[0] == folge.back()) std::swap(runde[0], runde[1]);
    folge.insert(folge.end(), runde.begin(), runde.end());
    // Verlauf begrenzen (Speicher): hoechstens 2 Runden bzw. 400 Eintraege behalten
    size_t grenze = std::max<size_t>(2 * n, 400);
    if (folge.size() > grenze) {
      size_t weg = folge.size() - grenze;
      folge.erase(folge.begin(), folge.begin() + weg);
      pos -= (int) weg;
      if (pos < -1) pos = -1;
    }
  }
  return folge[++pos];
}

// Rauchalarm: wo = "aus" oder Ort(e) aus sensor.display_rauchalarm
inline bool rauch_aktiv(const std::string &wo) {
  return !wo.empty() && wo != "aus" && wo != "unknown" && wo != "unavailable";
}

// Roter Vollbild-Alarm auf der System-Ebene (liegt ueber allem, auch ueber Diashow und Navigation).
// Antippen blendet ihn aus; ein neuer Alarm zeigt ihn wieder.
inline void rauchalarm(const std::string &wo, const lv_font_t *gross, const lv_font_t *klein) {
  static lv_obj_t *box = nullptr, *ort = nullptr;
  bool an = rauch_aktiv(wo);
  if (box == nullptr) {
    if (!an) return;
    box = lv_obj_create(lv_layer_sys());
    lv_obj_remove_style_all(box);
    lv_obj_set_size(box, LV_PCT(100), LV_PCT(100));
    lv_obj_set_style_bg_color(box, lv_color_hex(0xC62828), 0);
    lv_obj_set_style_bg_opa(box, LV_OPA_COVER, 0);
    lv_obj_add_flag(box, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_event_cb(box, [](lv_event_t *e) {
      lv_obj_add_flag((lv_obj_t *) lv_event_get_current_target(e), LV_OBJ_FLAG_HIDDEN);
    }, LV_EVENT_CLICKED, nullptr);
    lv_obj_t *t = lv_label_create(box);
    lv_obj_set_style_text_font(t, gross, 0);
    lv_obj_set_style_text_color(t, lv_color_white(), 0);
    lv_label_set_text(t, "RAUCHALARM");
    lv_obj_align(t, LV_ALIGN_CENTER, 0, -60);
    ort = lv_label_create(box);
    lv_obj_set_style_text_font(ort, gross, 0);
    lv_obj_set_style_text_color(ort, lv_color_white(), 0);
    lv_obj_set_width(ort, 760);
    lv_obj_set_style_text_align(ort, LV_TEXT_ALIGN_CENTER, 0);
    lv_label_set_long_mode(ort, LV_LABEL_LONG_WRAP);
    lv_obj_align(ort, LV_ALIGN_CENTER, 0, 20);
    lv_obj_t *h = lv_label_create(box);
    lv_obj_set_style_text_font(h, klein, 0);
    lv_obj_set_style_text_color(h, lv_color_hex(0xFFCDD2), 0);
    lv_label_set_text(h, "Antippen zum Ausblenden");
    lv_obj_align(h, LV_ALIGN_BOTTOM_MID, 0, -30);
  }
  if (an) {
    lv_label_set_text(ort, ("Rauchmelder " + wo).c_str());
    lv_obj_remove_flag(box, LV_OBJ_FLAG_HIDDEN);
  } else {
    lv_obj_add_flag(box, LV_OBJ_FLAG_HIDDEN);
  }
}

}  // namespace disp
