#!/usr/bin/env python3
"""Erzeugt das Grafana-Dashboard „Wärmepumpe Vorher/Nachher“ (dashboards/waermepumpe-vergleich.json).

Idee: Aus den Tagen der Ausgangslage (vor der ersten Änderung, bis Variable basis_bis) wird eine Gerade
„kWh pro Tag in Abhängigkeit vom Tagesmittel der Außentemperatur“ gerechnet. Für jeden Tag danach wird
verglichen: tatsächlicher Verbrauch gegen den, den die Wärmepumpe mit den alten Einstellungen bei
diesem Wetter gebraucht hätte. So sieht man den Effekt einer Änderung, obwohl das Wetter wechselt.
Gemeinsamer Flux-Teil: waermepumpe_vergleich_basis.flux. Aufruf: python3 waermepumpe_vergleich_erzeugen.py
"""
import json, pathlib

HIER = pathlib.Path(__file__).resolve().parent
BASIS = (HIER / "waermepumpe_vergleich_basis.flux").read_text()
DS = {"type": "influxdb", "uid": "influxdb"}
BASIS_BIS = "2026-11-25T23:00:00Z"   # = 26.11.2026 00:00 Ortszeit: Tage davor sind die Ausgangslage
PREIS = "0.265"                       # €/kWh (ca. 26–27 ct laut Papa)


def ziel(flux, ref="A"):
    return {"refId": ref, "datasource": DS, "query": BASIS + "\n" + flux}


panels = []


def panel(**p):
    p.setdefault("datasource", DS)
    p["id"] = len(panels) + 1
    panels.append(p)


# 1 Seit der Änderung
panel(type="stat", title="Seit den Änderungen (wetterbereinigt)", gridPos={"x": 0, "y": 0, "w": 12, "h": 5},
      targets=[ziel('''vergleich |> filter(fn: (r) => r.nachher)
    |> reduce(identity: {tage: 0.0, ist: 0.0, erw: 0.0},
        fn: (r, accumulator) => ({tage: accumulator.tage + 1.0, ist: accumulator.ist + r.kwh, erw: accumulator.erw + r.erw}))
    |> map(fn: (r) => ({"Tage": r.tage, "Abweichung": (r.ist / r.erw - 1.0) * 100.0,
        "Gespart": r.erw - r.ist, "Gespart €": (r.erw - r.ist) * ${preis}}))''')],
      fieldConfig={"defaults": {"decimals": 0, "noValue": "noch keine Tage", "color": {"mode": "thresholds"},
                                "thresholds": {"mode": "absolute", "steps": [{"color": "text", "value": None}]}},
                   "overrides": [
                       {"matcher": {"id": "byName", "options": "Abweichung"},
                        "properties": [{"id": "unit", "value": "percent"}, {"id": "decimals", "value": 1},
                                       {"id": "thresholds", "value": {"mode": "absolute", "steps": [
                                           {"color": "green", "value": None}, {"color": "orange", "value": 0.5}, {"color": "red", "value": 5}]}}]},
                       {"matcher": {"id": "byName", "options": "Gespart"},
                        "properties": [{"id": "unit", "value": "kwatth"}, {"id": "decimals", "value": 1}]},
                       {"matcher": {"id": "byName", "options": "Gespart €"},
                        "properties": [{"id": "unit", "value": "currencyEUR"}, {"id": "decimals", "value": 2}]}]},
      options={"reduceOptions": {"calcs": ["lastNotNull"], "fields": "/.*/"}, "colorMode": "value",
               "graphMode": "none", "textMode": "value_and_name", "justifyMode": "center"})

# 2 Letzte 7 Tage
panel(type="stat", title="Letzte 7 Tage gegen Ausgangslage", gridPos={"x": 12, "y": 0, "w": 6, "h": 5},
      targets=[ziel('''vergleich |> tail(n: 7)
    |> reduce(identity: {ist: 0.0, erw: 0.0}, fn: (r, accumulator) => ({ist: accumulator.ist + r.kwh, erw: accumulator.erw + r.erw}))
    |> map(fn: (r) => ({"Abweichung": (r.ist / r.erw - 1.0) * 100.0, "Verbrauch": r.ist}))''')],
      fieldConfig={"defaults": {"decimals": 1}, "overrides": [
          {"matcher": {"id": "byName", "options": "Abweichung"},
           "properties": [{"id": "unit", "value": "percent"}, {"id": "color", "value": {"mode": "thresholds"}},
                          {"id": "thresholds", "value": {"mode": "absolute", "steps": [
                              {"color": "green", "value": None}, {"color": "orange", "value": 0.5}, {"color": "red", "value": 5}]}}]},
          {"matcher": {"id": "byName", "options": "Verbrauch"},
           "properties": [{"id": "unit", "value": "kwatth"}, {"id": "decimals", "value": 0}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "text"}}]}]},
      options={"reduceOptions": {"calcs": ["lastNotNull"], "fields": "/.*/"}, "colorMode": "value",
               "graphMode": "none", "textMode": "value_and_name", "justifyMode": "center"})

# 3 Ausgangslage
panel(type="stat", title="Ausgangslage (Formel)", gridPos={"x": 18, "y": 0, "w": 6, "h": 5},
      targets=[ziel('''array.from(rows: [{"Tage": st.n, "bei 0 °C": achse, "je Grad kälter": -steigung}])''')],
      fieldConfig={"defaults": {"decimals": 1, "unit": "kwatth", "color": {"mode": "fixed", "fixedColor": "text"}},
                   "overrides": [{"matcher": {"id": "byName", "options": "Tage"},
                                  "properties": [{"id": "unit", "value": "none"}, {"id": "decimals", "value": 0}]}]},
      options={"reduceOptions": {"calcs": ["lastNotNull"], "fields": "/.*/"}, "colorMode": "value",
               "graphMode": "none", "textMode": "value_and_name", "justifyMode": "center"},
      description="Gerade aus den Tagen vor basis_bis: kWh/Tag = (bei 0 °C) − (je Grad kälter) × Außentemperatur. Mindestens 4 kWh (Warmwasser).")

# 4 Balken tatsächlich vs. erwartet
balken = {"drawStyle": "bars", "fillOpacity": 70, "barAlignment": 0, "lineWidth": 1, "showPoints": "never"}
panel(type="timeseries", title="Strom pro Tag: tatsächlich und erwartet (alte Einstellungen, gleiches Wetter)",
      gridPos={"x": 0, "y": 5, "w": 24, "h": 9},
      targets=[ziel('''vergleich |> map(fn: (r) => ({_time: r._time, "Tatsächlich": r.kwh, "Erwartet": r.erw}))''')],
      fieldConfig={"defaults": {"unit": "kwatth", "decimals": 1, "min": 0, "custom": balken},
                   "overrides": [
                       {"matcher": {"id": "byName", "options": "Tatsächlich"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "orange"}}]},
                       {"matcher": {"id": "byName", "options": "Erwartet"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "#8ab8ff"}},
                                                                                            {"id": "custom.fillOpacity", "value": 25}]}]},
      options={"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}, "tooltip": {"mode": "multi"}})

# 5 Abweichung je Tag
panel(type="timeseries", title="Abweichung je Tag (unter 0 = gespart; einzelne Tage schwanken stark, auf Wochen achten)",
      gridPos={"x": 0, "y": 14, "w": 12, "h": 8},
      targets=[ziel('''vergleich |> map(fn: (r) => ({_time: r._time, "Abweichung": r.abw}))''')],
      fieldConfig={"defaults": {"unit": "percent", "decimals": 0, "custom": dict(balken, gradientMode="scheme"),
                                "color": {"mode": "thresholds"},
                                "thresholds": {"mode": "absolute", "steps": [{"color": "green", "value": None}, {"color": "red", "value": 0}]}},
                   "overrides": []},
      options={"legend": {"showLegend": False}, "tooltip": {"mode": "single"}})

# 6 Streudiagramm Außentemperatur gegen Verbrauch
panel(type="xychart", title="Verbrauch je Außentemperatur (jeder Punkt = ein Tag)",
      gridPos={"x": 12, "y": 14, "w": 12, "h": 8},
      targets=[ziel('''vergleich |> sort(columns: ["t"])
    |> map(fn: (r) => ({"Außen": r.t,
        "Ausgangslage": if r.nachher then debug.null(type: "float") else r.kwh,
        "Nach Änderung": if r.nachher then r.kwh else debug.null(type: "float"),
        "Erwartet": r.erw}))
    |> group()''')],
      fieldConfig={"defaults": {"unit": "kwatth", "decimals": 1, "custom": {"show": "points", "pointSize": {"fixed": 8}}},
                   "overrides": [
                       {"matcher": {"id": "byName", "options": "Außen"}, "properties": [{"id": "unit", "value": "celsius"}]},
                       {"matcher": {"id": "byName", "options": "Ausgangslage"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "#8ab8ff"}}]},
                       {"matcher": {"id": "byName", "options": "Nach Änderung"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "orange"}}]},
                       {"matcher": {"id": "byName", "options": "Erwartet"}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": "text"}},
                                                                                            {"id": "custom.pointSize", "value": {"fixed": 3}}]}]},
      transformations=[{"id": "organize", "options": {"indexByName": {"Außen": 0, "Ausgangslage": 1, "Nach Änderung": 2, "Erwartet": 3}}}],
      options={"mapping": "auto", "series": [{}], "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"},
               "tooltip": {"mode": "single"}})

# 7 Komfort: Raumtemperaturen
panel(type="timeseries", title="Komfort: Tagesmittel Räume (darf nicht zu weit sinken)",
      gridPos={"x": 0, "y": 22, "w": 24, "h": 8},
      targets=[ziel('''union(tables: [
    tage(ent: "wohnzimmer_temperatur") |> set(key: "_field", value: "Wohnzimmer (EG, Fußbodenheizung)"),
    tage(ent: "bad_temperatur") |> set(key: "_field", value: "Bad (1. OG, Heizkörper)"),
    temp |> set(key: "_field", value: "Außen")])
    |> group(columns: ["_field"])''')],
      fieldConfig={"defaults": {"unit": "celsius", "decimals": 1,
                                "custom": {"drawStyle": "line", "lineWidth": 2, "showPoints": "always", "pointSize": 6, "spanNulls": True}},
                   "overrides": [{"matcher": {"id": "byName", "options": "Außen"},
                                  "properties": [{"id": "custom.axisPlacement", "value": "right"}, {"id": "color", "value": {"mode": "fixed", "fixedColor": "#8ab8ff"}},
                                                 {"id": "custom.lineStyle", "value": {"fill": "dash", "dash": [6, 4]}}]}]},
      options={"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}, "tooltip": {"mode": "multi"}})

annotation = {
    "name": "Einstellungen geändert", "enable": True, "iconColor": "purple", "datasource": DS,
    "target": {"refId": "Anno", "query": '''import "strings"
from(bucket: "ha_langzeit")
  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)
  |> filter(fn: (r) => r._field == "value" and r.domain == "number" and r.entity_id =~ /^waermepumpe_/)
  |> duplicate(column: "_value", as: "neu")
  |> difference(columns: ["_value"])
  |> filter(fn: (r) => r._value != 0.0)
  |> map(fn: (r) => ({_time: r._time, text: strings.replaceAll(v: strings.replaceAll(v: strings.replaceAll(v: strings.replaceAll(v:
        strings.trimPrefix(v: r.entity_id, prefix: "waermepumpe_"), t: "heizkoerper_", u: "Heizkörper: "),
        t: "fussbodenheizung_", u: "Fußboden: "), t: "ww_", u: "Warmwasser: "), t: "_", u: " ")
        + " " + string(v: r.neu - r._value) + " → " + string(v: r.neu)}))
  |> group()'''},
}

dashboard = {
    "uid": "waermepumpe-vergleich", "title": "Wärmepumpe Vorher/Nachher", "tags": ["wärmepumpe"],
    "timezone": "browser", "schemaVersion": 41, "editable": True, "refresh": "1h",
    "time": {"from": "2026-11-14T00:00:00.000Z", "to": "now"},
    "templating": {"list": [
        {"type": "constant", "name": "basis_bis", "query": BASIS_BIS, "hide": 2,
         "description": "Ende der Ausgangslage (UTC). Tage davor bilden die Vergleichs-Formel."},
        {"type": "constant", "name": "preis", "query": PREIS, "hide": 2, "description": "Strompreis €/kWh"}]},
    "annotations": {"list": [annotation]},
    "panels": panels,
}
ziel_datei = HIER.parent / "dashboards" / "waermepumpe-vergleich.json"
ziel_datei.write_text(json.dumps(dashboard, ensure_ascii=False, indent=1))
print("geschrieben:", ziel_datei)
