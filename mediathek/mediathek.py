"""Mediathek-Abos: lädt neue Folgen (z. B. Tatort, Hubert und Staller) aus der ARD-Mediathek
in die Jellyfin-Ordner. Quelle ist die Suche von MediathekViewWeb (öffentliche Filmliste).

Beim ersten Lauf eines Abos wird nur die neueste Folge geladen, danach jede neue.
Bereits geladene Folgen stehen in daten/geladen.json – auch gelöschte kommen nicht wieder.
"""
import os, re, sys, json, time, html, datetime, urllib.request, urllib.parse
from xml.sax.saxutils import escape

MEDIEN = os.environ.get("MEDIEN", "/medien")
DATEN = os.environ.get("DATEN", "/daten")
ABOS = os.environ.get("ABOS", "/app/abos.json")
INTERVALL = int(os.environ.get("INTERVALL", "7200"))
MIN_FREI_GB = float(os.environ.get("MIN_FREI_GB", "20"))
JELLYFIN = os.environ.get("JELLYFIN_URL", "http://127.0.0.1:8096")
JELLYFIN_KEY = os.environ.get("JELLYFIN_KEY", "")
UA = "homeserver-mediathek/1.0"
WEG = re.compile(r"(?i)audiodeskription|gebärdensprache|hörfassung|trailer|vorschau|originalversion|\(OV\)|extra:|making.of|klare sprache")
STAFFEL = re.compile(r"\(S(\d+)/E(\d+)\)")


def log(*a):
    print(time.strftime("%d.%m. %H:%M:%S"), *a, flush=True)


def suchen(begriff):
    q = {"queries": [{"fields": ["topic"], "query": begriff}], "sortBy": "timestamp",
         "sortOrder": "desc", "future": False, "offset": 0, "size": 200}
    req = urllib.request.Request("https://mediathekviewweb.de/api/query", data=json.dumps(q).encode(),
                                 headers={"Content-Type": "text/plain", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]["results"]


def sauberer_titel(t):
    t = re.sub(r"^Tatort:\s*", "", t)
    t = re.sub(r"\s*\((19|20)\d\d\)$", "", t)
    return t.strip()


def passende(abo):
    jetzt = time.time()
    ergebnis, gesehen = [], set()
    for r in suchen(abo["suche"]):
        if r["topic"] not in abo["themen"] or r["channel"] not in abo["sender"]:
            continue
        if r["timestamp"] > jetzt or r["duration"] < abo["min_minuten"] * 60 or WEG.search(r["title"]):
            continue
        if not (r.get("url_video_hd") or r.get("url_video")):
            continue
        t = datetime.datetime.fromtimestamp(r["timestamp"])
        if abo.get("nur_sonntag_2015") and not (t.weekday() == 6 and t.hour == 20 and t.minute <= 20):
            continue  # nur Erstausstrahlungen am Sonntag 20:15
        if abo["art"] == "staffel":
            m = STAFFEL.search(r["title"])
            if not m:
                continue
            r["_staffel"], r["_folge"] = int(m.group(1)), int(m.group(2))
            r["_schluessel"] = f"S{r['_staffel']:02d}E{r['_folge']:02d}"
            r["_titel"] = re.sub(r"^Folge \d+:\s*", "", STAFFEL.sub("", r["title"])).strip()
        else:
            r["_titel"] = sauberer_titel(r["title"])
            r["_schluessel"] = r["_titel"].casefold()
        if r["_schluessel"] in gesehen:
            continue
        gesehen.add(r["_schluessel"])
        ergebnis.append(r)
    return ergebnis  # neueste zuerst


def dateiname(s):
    return re.sub(r'[<>:"/\\|?*]', "", s).strip(" .")


def frei_gb():
    st = os.statvfs(MEDIEN)
    return st.f_bavail * st.f_frsize / 2**30


def laden(url, ziel):
    tmp = ziel + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        soll = int(r.headers.get("Content-Length") or 0)
        if soll and frei_gb() - soll / 2**30 < MIN_FREI_GB:
            raise RuntimeError(f"zu wenig Platz ({frei_gb():.0f} GB frei, Grenze {MIN_FREI_GB:.0f} GB)")
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
    if soll and os.path.getsize(tmp) != soll:
        os.remove(tmp)
        raise RuntimeError("Download unvollständig")
    os.rename(tmp, ziel)


def vorschaubild(r, ziel):
    """og:image der ARD-Mediathek-Seite als Vorschaubild."""
    try:
        req = urllib.request.Request(r["url_website"], headers={"User-Agent": UA})
        seite = urllib.request.urlopen(req, timeout=30).read(400000).decode("utf-8", "replace")
        m = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', seite)
        if m:
            bild = html.unescape(m.group(1)).replace("{width}", "1280")
            laden(bild, ziel)
    except Exception as e:
        log("  kein Vorschaubild:", e)


def nfo_schreiben(pfad, r, staffel, folge):
    t = datetime.datetime.fromtimestamp(r["timestamp"])
    with open(pfad, "w", encoding="utf-8") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8" standalone="yes"?>
<episodedetails>
  <title>{escape(r['_titel'])}</title>
  <showtitle>{escape(r['topic'])}</showtitle>
  <season>{staffel}</season>
  <episode>{folge}</episode>
  <aired>{t:%Y-%m-%d}</aired>
  <plot>{escape(r['description'])}</plot>
  <studio>{escape(r['channel'])}</studio>
  <runtime>{r['duration'] // 60}</runtime>
  <lockdata>true</lockdata>
</episodedetails>
""")


def folge_laden(abo, r):
    basis = os.path.join(MEDIEN, abo["ziel"])
    url = r.get("url_video_hd") or r["url_video"]
    endung = os.path.splitext(urllib.parse.urlparse(url).path)[1] or ".mp4"
    datum = datetime.datetime.fromtimestamp(r["timestamp"])
    if abo["art"] == "staffel":
        ordner = os.path.join(basis, f"Season {r['_staffel']:02d}")
        name = dateiname(f"{os.path.basename(basis).split(' (')[0]} {r['_schluessel']} - {r['_titel']}")
    else:
        ordner = os.path.join(basis, f"Season {datum.year}")
        if not os.path.exists(os.path.join(basis, "tvshow.nfo")):
            os.makedirs(basis, exist_ok=True)
            with open(os.path.join(basis, "tvshow.nfo"), "w", encoding="utf-8") as f:
                f.write(f'<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n<tvshow>\n'
                        f'  <title>{escape(abo["name"])}</title>\n  <lockdata>true</lockdata>\n</tvshow>\n')
        name = dateiname(f"{abo['name']} {datum:%Y-%m-%d} - {r['_titel']}")
    os.makedirs(ordner, exist_ok=True)
    ziel = os.path.join(ordner, name + endung)
    log(f"Lade {abo['name']}: {r['_titel']} ({r['channel']}, {datum:%d.%m.%Y}) …")
    laden(url, ziel)
    vorschaubild(r, os.path.join(ordner, name + "-thumb.jpg"))
    if abo["art"] == "datum":
        # Folgennummer = Platz nach Sendedatum innerhalb des Jahres
        vorher = [d for d in os.listdir(ordner) if d.endswith(".nfo") and d < name + ".nfo"]
        nfo_schreiben(os.path.join(ordner, name + ".nfo"), r, datum.year, len(vorher) + 1)
    log(f"  fertig: {os.path.relpath(ziel, MEDIEN)} ({os.path.getsize(ziel) / 2**30:.1f} GB)")


def zustand_laden():
    try:
        with open(os.path.join(DATEN, "geladen.json")) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def zustand_speichern(z):
    tmp = os.path.join(DATEN, "geladen.json.tmp")
    with open(tmp, "w") as f:
        json.dump(z, f, indent=1, ensure_ascii=False)
    os.replace(tmp, os.path.join(DATEN, "geladen.json"))


def jellyfin_neu_einlesen():
    if not JELLYFIN_KEY:
        return
    req = urllib.request.Request(f"{JELLYFIN}/Library/Refresh", method="POST", data=b"",
                                 headers={"Authorization": f'MediaBrowser Token="{JELLYFIN_KEY}"'})
    try:
        urllib.request.urlopen(req, timeout=20)
        log("Jellyfin liest die Bibliotheken neu ein")
    except Exception as e:
        log("Jellyfin nicht erreichbar:", e)


def durchlauf():
    with open(ABOS) as f:
        abos = json.load(f)["abos"]
    zustand = zustand_laden()
    neu = False
    for abo in abos:
        try:
            folgen = passende(abo)
        except Exception as e:
            log(f"{abo['name']}: Suche fehlgeschlagen: {e}")
            continue
        z = zustand.get(abo["name"])
        if z is None:  # erster Lauf: alles bis auf die neueste Folge als bekannt merken
            z = {"bekannt": [r["_schluessel"] for r in folgen[1:]], "geladen": []}
            if abo.get("nur_neue_staffeln") and folgen:
                z["ab_staffel"] = folgen[0]["_staffel"]
            zustand[abo["name"]] = z
            zustand_speichern(zustand)
            log(f"{abo['name']}: Abo neu – starte mit der neuesten Folge")
        erledigt = set(z["bekannt"]) | set(z["geladen"])
        for r in reversed(folgen):  # älteste zuerst
            if r["_schluessel"] in erledigt:
                continue
            if "ab_staffel" in z and r["_staffel"] < z["ab_staffel"]:
                continue  # Wiederholung alter Staffeln
            try:
                folge_laden(abo, r)
            except Exception as e:
                log(f"  FEHLER: {e}")
                break
            z["geladen"].append(r["_schluessel"])
            zustand_speichern(zustand)
            neu = True
    if neu:
        jellyfin_neu_einlesen()


if __name__ == "__main__":
    if "--zeigen" in sys.argv:  # nur anzeigen, was die Abos finden
        with open(ABOS) as f:
            for abo in json.load(f)["abos"]:
                print("==", abo["name"])
                for r in passende(abo)[:10]:
                    print(" ", datetime.datetime.fromtimestamp(r["timestamp"]).strftime("%d.%m.%Y"),
                          r["channel"], r["_schluessel"], "|", r["_titel"])
        sys.exit()
    os.makedirs(DATEN, exist_ok=True)
    log(f"Mediathek-Abos laufen (alle {INTERVALL // 60} min, mindestens {MIN_FREI_GB:.0f} GB frei lassen)")
    while True:
        durchlauf()
        time.sleep(INTERVALL)
