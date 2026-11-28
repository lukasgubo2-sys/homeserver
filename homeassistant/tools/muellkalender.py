#!/usr/bin/env python3
"""Müllabfuhr-Termine (Landkreis Regensburg, AWIDO) in den HA-Kalender calendar.mullabfuhr eintragen.

Der Landkreis bietet nur einen ICS-Export pro Jahr mit allen Sammlungen (auch Ferien,
Großcontainer, Umweltmobil). Dieses Skript holt den Export, behält nur die Tonnen des
Haushalts (und das Umweltmobil mit Ort und Uhrzeit) und trägt fehlende Termine ein. Bereits vorhandene Termine werden übersprungen,
das Skript kann also gefahrlos mehrfach laufen.

Aufruf (z. B. jedes Jahr im Dezember, sobald der Landkreis das neue Jahr veröffentlicht):
    python3 ~/homeserver/homeassistant/tools/muellkalender.py 2027 2028
"""
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

HA = "http://127.0.0.1:8123"
TOKEN = (pathlib.Path(__file__).resolve().parent.parent / ".ha-token").read_text().strip()
KALENDER = "calendar.mullabfuhr"
# AWIDO-ID der eigenen Straße (steht in tools/.awido-oid, nicht im Repo; zu finden auf
# awido.cubefour.de/Customer/lra-regensburg → Straße wählen → ICS-Link, Parameter oid=...)
OID = (pathlib.Path(__file__).resolve().parent / ".awido-oid").read_text().strip()
AWIDO = "https://awido.cubefour.de/Customer/lra-regensburg/KalenderICS.aspx?oid=" + OID + "&jahr={jahr}"
# AWIDO-Bezeichnung -> Titel im Kalender (alles andere wird ignoriert)
TONNEN = {
    "Restmüll": "Restmüll",
    "Papiertonne": "Papiertonne",
    "Gelbe Tonne": "Gelbe Tonne",
}
# Umweltmobil (Problemmüll: Altöl, Farben, Batterien, Chemikalien ...): mit Ort und Uhrzeit
UMWELTMOBIL = "Umweltmobil"
UMWELTMOBIL_TITEL = "Umweltmobil (Problemmüll)"
UMWELTMOBIL_ORT = "Regenstauf"   # nur Haltestellen in diesem Ort (nicht Zeitlarn, Diesenbach ...)


def ha(pfad, daten):
    req = urllib.request.Request(
        HA + pfad, json.dumps(daten).encode(), method="POST",
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def termine_awido(jahr):
    """Liefert (Tag, Titel, Ort, Beginn, Ende); Beginn/Ende nur beim Umweltmobil (sonst None)."""
    with urllib.request.urlopen(AWIDO.format(jahr=jahr), timeout=30) as r:
        text = r.read().decode("utf-8")
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", text, re.S):
        art = re.search(r"^SUMMARY:(.*?) in ", ev, re.M)
        tag = re.search(r"^DTSTART[^:]*:(\d{8})", ev, re.M)
        if not (art and tag):
            continue
        tag = dt.datetime.strptime(tag.group(1), "%Y%m%d").date()
        if art.group(1) in TONNEN:
            yield tag, TONNEN[art.group(1)], "", None, None
        elif art.group(1) == UMWELTMOBIL:
            ort = re.search(r"^LOCATION:(.*)$", ev, re.M)
            ort = ort.group(1).strip().replace("\\;", ",").replace("\\,", ",") if ort else ""
            zeit = re.search(r"^DESCRIPTION:(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", ev, re.M)
            von, bis = (zeit.group(1), zeit.group(2)) if zeit else (None, None)
            if not ort.startswith(UMWELTMOBIL_ORT):
                continue
            yield tag, UMWELTMOBIL_TITEL, ort, von, bis


def vorhandene(von, bis):
    res = ha("/api/services/calendar/get_events?return_response", {
        "entity_id": KALENDER, "start_date_time": f"{von}T00:00:00", "end_date_time": f"{bis}T23:59:59"})
    events = res["service_response"][KALENDER]["events"]
    return {(e["start"][:16], e["summary"], e.get("location") or "") for e in events}


def main(jahre):
    heute = dt.date.today()
    for jahr in jahre:
        da = vorhandene(f"{jahr}-01-01", f"{jahr}-12-31")
        neu = 0
        for tag, titel, ort, von, bis in sorted(set(termine_awido(jahr)), key=lambda t: (t[0], t[3] or "")):
            if von:
                beginn = dt.datetime.combine(tag, dt.time.fromisoformat(von.zfill(5)))
                ende = dt.datetime.combine(tag, dt.time.fromisoformat(bis.zfill(5)))
                schluessel = (beginn.isoformat()[:16], titel, ort)
                zeit = {"start_date_time": beginn.isoformat(), "end_date_time": ende.isoformat()}
            else:
                schluessel = (tag.isoformat(), titel, ort)
                zeit = {"start_date": tag.isoformat(), "end_date": (tag + dt.timedelta(days=1)).isoformat()}
            if tag < heute or schluessel in da:
                continue
            daten = {"entity_id": KALENDER, "summary": titel, **zeit}
            if ort:
                daten["location"] = ort
            ha("/api/services/calendar/create_event", daten)
            neu += 1
        print(f"{jahr}: {neu} Termine eingetragen")


if __name__ == "__main__":
    main([int(j) for j in sys.argv[1:]] or [dt.date.today().year, dt.date.today().year + 1])
