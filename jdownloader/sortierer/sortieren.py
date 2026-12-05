"""Sortiert fertige JDownloader-Downloads in die Jellyfin-Ordner.

Eingang:  /medien/downloads/<Paket>/...           (JDownloader-Zielordner)
Ziel:     /medien/filme/Titel (Jahr)/Titel (Jahr).mkv
          /medien/serien/Name/Season 01/Name S01E02.mkv
          /medien/anime/Name/...
          /medien/youtube/Kanal/Season 2025/2025-12-31 - Titel.mp4 (+ .nfo, Vorschaubild, Kanalbild)
Erkennung am Datei- bzw. Paketnamen: S01E02 / 1x02 → Serie, "[Gruppe] Name - 05" → Anime,
sonst Film. YouTube-Videos (JDownloader legt sie per Packagizer-Regel nach downloads/youtube,
Dateiname "Titel [VIDEO_ID].mp4") holen sich Kanal, Datum und Beschreibung von YouTube. Erzwingen: Paket in JDownloader nach downloads/filme, downloads/serien oder
downloads/anime speichern. Ein Paket wird erst angefasst, wenn RUHE Sekunden lang keine Datei
mehr geändert wurde und nichts mehr lädt (.part). Danach wird Jellyfin neu einlesen lassen.

Schutz vor Schadsoftware (vor dem Einsortieren, für jedes Paket im Download-Ordner):
- ClamAV-Scan (Signaturen holt freshclam 4x täglich). Fund in einem Video-Paket → ganzes Paket
  gelöscht, sonst nur die befallene Datei. Ohne Signaturen wird nichts einsortiert.
- In Video-Paketen werden ausführbare Dateien (.exe, .bat, .lnk, …) gelöscht – die gehören nie dazu.
- Jedes Video muss am Dateianfang wirklich ein Video sein (z. B. "film.mkv", das eigentlich ein
  Programm ist) – sonst wird das Paket gelöscht.
Jeder Fund kommt als Mitteilung über Home Assistant aufs iPhone.
"""
import os, re, sys, time, json, shutil, subprocess, urllib.request

MEDIEN = os.environ.get("MEDIEN", "/medien")
EINGANG = os.path.join(MEDIEN, "downloads")
RUHE = int(os.environ.get("RUHE", "300"))
INTERVALL = int(os.environ.get("INTERVALL", "60"))
JELLYFIN = os.environ.get("JELLYFIN_URL", "http://127.0.0.1:8096")
JELLYFIN_KEY = os.environ.get("JELLYFIN_KEY", "")

VIDEO = {".mkv", ".mp4", ".avi", ".m4v", ".mov", ".webm", ".ts", ".wmv", ".mpg", ".mpeg"}
UNTERTITEL = {".srt", ".ass", ".ssa", ".sub", ".idx", ".vtt", ".sup"}
LAEDT = re.compile(r"\.(part|jdtmp|tmp|crdownload)$", re.I)
ARCHIV = re.compile(r"\.(rar|zip|7z|r\d\d|\d{3}|tar|gz)$", re.I)
KRAM = {".nfo", ".txt", ".jpg", ".jpeg", ".png", ".sfv", ".md5", ".html", ".srr"}
KATEGORIEN = ("filme", "serien", "anime", "youtube")
GEFAEHRLICH = {".exe", ".scr", ".bat", ".cmd", ".com", ".msi", ".lnk", ".vbs", ".vbe", ".js", ".jse", ".wsf",
               ".wsh", ".ps1", ".psm1", ".jar", ".apk", ".dll", ".hta", ".pif", ".reg", ".cpl", ".msc", ".scf",
               ".sh", ".desktop", ".app", ".dmg", ".pkg", ".deb", ".rpm", ".appimage", ".iso", ".img", ".vhd",
               ".docm", ".xlsm", ".pptm", ".url"}
CLAMDB = os.environ.get("CLAMDB", "/clamdb")
HA_URL = os.environ.get("HA_URL", "http://127.0.0.1:8123")
HA_TOKEN = os.environ.get("HA_TOKEN", "")
HA_NOTIFY = os.environ.get("HA_NOTIFY", "mobile_app_iphone_lukas")
GEPRUEFT = {}  # Paketpfad → Stand (neueste Änderung), damit nicht jede Minute neu gescannt wird

TAGS = re.compile(r"(?i)\b(2160p|1080p|720p|576p|480p|4k|uhd|web[- ]?dl|webrip|web|bluray|blu[- ]?ray|bdrip|"
                  r"brrip|dvdrip|dvd|hdtv|remux|x264|x265|h ?26[45]|hevc|avc|german|deutsch|english|dl|ac3|dts|"
                  r"aac|eac3|ddp?5 ?1|atmos|multi|dubbed|subbed|proper|repack|internal|extended|uncut|"
                  r"remastered|hdr|hdr10|dv|10bit|ml|complete)\b")
JAHR = re.compile(r"\(?\b(19[2-9]\d|20[0-4]\d)\b\)?")
SERIE = re.compile(r"(?i)\bS(\d{1,2})[ ._-]?E(\d{1,3})\b|\b(\d{1,2})x(\d{2,3})\b")
ANIME = re.compile(r"^\s*\[[^\]]+\]\s*(.+?)\s+-\s+(\d{1,4})(?:v\d)?\b")


def log(*a):
    print(time.strftime("%d.%m. %H:%M:%S"), *a, flush=True)


def saeubern(s):
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = re.sub(r"[._]+", " ", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" -([")


def titel_jahr(s):
    """'The.Matrix.1999.1080p.BluRay' → ('The Matrix', '1999')"""
    s = saeubern(s)
    jahre = [m for m in JAHR.finditer(s) if m.start() > 0]
    if jahre:
        m = jahre[-1]
        return s[:m.start()].strip(" -(["), m.group(1)
    t = TAGS.search(s)
    return (s[:t.start()] if t else s).strip(" -(["), None


def dateiname_sicher(s):
    return re.sub(r'[<>:"/\\|?*]', "", s).strip(" .") or "Unbekannt"


def vorhandener_ordner(basis, name):
    """Gibt es den Serien-Ordner schon (z. B. mit Jahr dahinter)? Dann den nehmen."""
    schluessel = re.sub(r"\s*\(\d{4}\)$", "", name).casefold()
    try:
        for d in os.listdir(basis):
            if re.sub(r"\s*\(\d{4}\)$", "", d).casefold() == schluessel:
                return d
    except FileNotFoundError:
        pass
    return name


def ziel_fuer(video, paket, kategorie, einzeln=True):
    """Liefert (Zielordner relativ zu MEDIEN, neuer Dateiname ohne Endung)."""
    stamm, _ = os.path.splitext(os.path.basename(video))
    for name in (stamm, paket):
        a = ANIME.match(name)
        s = SERIE.search(name)
        if kategorie in (None, "anime") and a and not s:
            show = dateiname_sicher(saeubern(a.group(1)))
            return os.path.join("anime", vorhandener_ordner(os.path.join(MEDIEN, "anime"), show)), stamm
        if s and kategorie != "filme":
            staffel = int(s.group(1) or s.group(3))
            folge = int(s.group(2) or s.group(4))
            show, jahr = titel_jahr(name[:s.start()])
            if not show:  # Datei heißt nur "S01E02.mkv" → Name vom Paket
                show, jahr = titel_jahr(SERIE.split(paket)[0] if SERIE.search(paket) else paket)
            show = dateiname_sicher(f"{show} ({jahr})" if jahr else show)
            kat = kategorie or "serien"
            ordner = vorhandener_ordner(os.path.join(MEDIEN, kat), show)
            ohne_jahr = re.sub(r" \(\d{4}\)$", "", ordner)
            neu = f"{ohne_jahr} S{staffel:02d}E{folge:02d}"
            return os.path.join(kat, ordner, f"Season {staffel:02d}"), neu
    if kategorie in ("serien", "anime"):  # erzwungen, aber keine Folgennummer erkannt
        show, jahr = titel_jahr(paket)
        return os.path.join(kategorie, dateiname_sicher(show)), stamm
    # Film: bei nur einem Video im Paket zuerst den Paketnamen (Dateinamen sind oft abgekürzt)
    for name in ((paket, stamm) if einzeln else (stamm, paket)):
        titel, jahr = titel_jahr(name)
        if jahr and titel:
            film = dateiname_sicher(f"{titel} ({jahr})")
            return os.path.join("filme", film), film
    titel, _ = titel_jahr(paket if len(paket) > len(stamm) else stamm)
    film = dateiname_sicher(titel)
    return os.path.join("filme", film), film


# ---------------------------------------------------------------- YouTube

YT_ID = re.compile(r"\[([A-Za-z0-9_-]{11})\]")
YT_UA = "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"


def yt_infos(vid):
    """Titel, Kanal, Datum, Beschreibung, Kanalbild von der YouTube-Seite (ohne API-Schlüssel)."""
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}&hl=de", headers={
        "User-Agent": YT_UA, "Accept-Language": "de-DE,de;q=0.9", "Cookie": "SOCS=CAI; CONSENT=YES+"})
    h = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"ytInitialPlayerResponse\s*=\s*(\{.+?\})\s*;\s*(?:var\s|</script)", h, re.S)
    p = json.loads(m.group(1))
    vd = p["videoDetails"]
    mf = p.get("microformat", {}).get("playerMicroformatRenderer", {})
    a = re.search(r'"videoOwnerRenderer":\{"thumbnail":\{"thumbnails":\[(.*?)\]', h)
    return {"titel": vd.get("title", ""), "kanal": vd.get("author") or mf.get("ownerChannelName", "YouTube"),
            "datum": (mf.get("publishDate") or mf.get("uploadDate") or "")[:10],
            "text": vd.get("shortDescription", ""), "minuten": int(vd.get("lengthSeconds") or 0) // 60,
            "kanalbild": json.loads("[" + a.group(1) + "]")[-1]["url"] if a else None}


def bild_laden(url, ziel):
    if os.path.exists(ziel):
        return
    try:
        req = urllib.request.Request(url, headers={"User-Agent": YT_UA})
        with urllib.request.urlopen(req, timeout=30) as r, open(ziel + ".tmp", "wb") as f:
            f.write(r.read())
        os.rename(ziel + ".tmp", ziel)
    except Exception as e:
        log("  kein Bild:", url[:60], e)


def youtube_einsortieren(video, untertitel):
    stamm, endung = os.path.splitext(os.path.basename(video))
    m = YT_ID.search(stamm)
    if not m:
        return None
    vid = m.group(1)
    try:
        i = yt_infos(vid)
    except Exception as e:
        log("  YouTube-Infos nicht abrufbar:", e)
        i = {"titel": YT_ID.sub("", stamm).strip(), "kanal": "YouTube", "text": "", "minuten": 0, "kanalbild": None,
             "datum": time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(video)))}
    from xml.sax.saxutils import escape
    datum = i["datum"] or time.strftime("%Y-%m-%d")
    kanal_ordner = os.path.join(MEDIEN, "youtube", dateiname_sicher(i["kanal"]))
    ordner = os.path.join(kanal_ordner, f"Season {datum[:4]}")
    name = dateiname_sicher(f"{datum} - {i['titel']}")[:150]
    ziel = os.path.join(ordner, name + endung.lower())
    if not verschieben(video, ziel):
        return False
    for u in untertitel:
        if u.startswith(os.path.splitext(video)[0]):
            verschieben(u, os.path.join(ordner, name + u[len(os.path.splitext(video)[0]):]))
    # Folgennummer = Platz nach Datum im Jahr (Dateinamen beginnen mit dem Datum)
    nr = sorted(d for d in os.listdir(ordner) if os.path.splitext(d)[1].lower() in VIDEO).index(os.path.basename(ziel)) + 1
    with open(os.path.join(ordner, name + ".nfo"), "w", encoding="utf-8") as f:
        f.write(f"""<?xml version="1.0" encoding="utf-8" standalone="yes"?>
<episodedetails>
  <title>{escape(i['titel'])}</title>
  <showtitle>{escape(i['kanal'])}</showtitle>
  <season>{datum[:4]}</season>
  <episode>{nr}</episode>
  <aired>{datum}</aired>
  <plot>{escape(i['text'])}</plot>
  <runtime>{i['minuten']}</runtime>
  <uniqueid type="youtube">{vid}</uniqueid>
</episodedetails>
""")
    vorschau = os.path.join(ordner, name + "-thumb.jpg")
    bild_laden(f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", vorschau)
    if not os.path.exists(vorschau) or os.path.getsize(vorschau) < 2000:  # alte Videos: kein maxres
        loeschen(vorschau)
        bild_laden(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", vorschau)
    if not os.path.exists(os.path.join(kanal_ordner, "tvshow.nfo")):
        with open(os.path.join(kanal_ordner, "tvshow.nfo"), "w", encoding="utf-8") as f:
            f.write(f'<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n<tvshow>\n'
                    f'  <title>{escape(i["kanal"])}</title>\n  <studio>YouTube</studio>\n</tvshow>\n')
    if i.get("kanalbild"):
        bild_laden(re.sub(r"=s\d+-", "=s800-", i["kanalbild"]), os.path.join(kanal_ordner, "poster.jpg"))
    if os.path.exists(vorschau) and not os.path.exists(os.path.join(kanal_ordner, "fanart.jpg")):
        shutil.copyfile(vorschau, os.path.join(kanal_ordner, "fanart.jpg"))  # Hintergrund für den Kanal
    return True


def alle_dateien(ordner):
    for wurzel, _, dateien in os.walk(ordner):
        for d in dateien:
            yield os.path.join(wurzel, d)


def ist_ruhig(pfad):
    dateien = [pfad] if os.path.isfile(pfad) else list(alle_dateien(pfad))
    if not dateien:
        return False
    if any(LAEDT.search(d) for d in dateien):
        return False
    return time.time() - max(os.path.getmtime(d) for d in dateien) > RUHE


def ist_probe(d):
    return "sample" in os.path.basename(d).lower() and os.path.getsize(d) < 500 * 2**20


def verschieben(quelle, ziel):
    if os.path.exists(ziel):
        log("  übersprungen, gibt es schon:", ziel)
        return False
    os.makedirs(os.path.dirname(ziel), exist_ok=True)
    os.rename(quelle, ziel)
    log("  →", os.path.relpath(ziel, MEDIEN))
    return True


def paket_sortieren(pfad, kategorie):
    paket = os.path.splitext(os.path.basename(pfad))[0] if os.path.isfile(pfad) else os.path.basename(pfad)
    dateien = [pfad] if os.path.isfile(pfad) else sorted(alle_dateien(pfad))
    videos = [d for d in dateien if os.path.splitext(d)[1].lower() in VIDEO and not ist_probe(d)]
    if not videos:
        return False
    log("Paket:", paket, f"({kategorie or 'automatisch'})")
    untertitel = [d for d in dateien if os.path.splitext(d)[1].lower() in UNTERTITEL]
    bewegt = False
    for v in videos:
        if kategorie == "youtube":
            ok = youtube_einsortieren(v, untertitel)
            if ok is None:  # ohne Video-ID im Namen: nach youtube/Sonstiges
                ok = verschieben(v, os.path.join(MEDIEN, "youtube", "Sonstiges", os.path.basename(v)))
            bewegt |= ok
            continue
        ordner, neu = ziel_fuer(v, paket, kategorie, einzeln=len(videos) == 1)
        endung = os.path.splitext(v)[1].lower()
        if verschieben(v, os.path.join(MEDIEN, ordner, neu + endung)):
            bewegt = True
            stamm = os.path.splitext(v)[0]
            for u in untertitel:  # film.de.srt → Neuer Name.de.srt
                if u.startswith(stamm) or len(videos) == 1:
                    rest = u[len(stamm):] if u.startswith(stamm) else os.path.splitext(u)[1]
                    verschieben(u, os.path.join(MEDIEN, ordner, neu + rest))
    aufraeumen(pfad)
    return bewegt


def aufraeumen(pfad):
    """Paketordner löschen, wenn nur noch Archive, Proben und Beiwerk übrig sind."""
    if os.path.isfile(pfad) or not os.path.isdir(pfad):
        return
    rest = list(alle_dateien(pfad))
    for d in rest:
        endung = os.path.splitext(d)[1].lower()
        if not (ARCHIV.search(d) or endung in KRAM or ist_probe(d)):
            log("  Ordner bleibt (unbekannte Datei):", os.path.relpath(d, EINGANG))
            return
    shutil.rmtree(pfad)
    log("  aufgeräumt:", os.path.relpath(pfad, EINGANG))


# ---------------------------------------------------------------- Schutz vor Schadsoftware

def melden(titel, text):
    log(f"MELDUNG: {titel}: {text}")
    if not HA_TOKEN:
        return
    req = urllib.request.Request(f"{HA_URL}/api/services/notify/{HA_NOTIFY}", method="POST",
                                 data=json.dumps({"title": titel, "message": text}).encode(),
                                 headers={"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=20)
    except Exception as e:
        log("Home Assistant nicht erreichbar:", e)


def clamav_bereit():
    try:
        return any(f.endswith((".cvd", ".cld")) for f in os.listdir(CLAMDB))
    except FileNotFoundError:
        return False


def virenscan(pfad):
    """Liste befallener Dateien, oder None, wenn der Scan nicht geklappt hat."""
    r = subprocess.run(["clamscan", "-r", "--no-summary", "--infected", f"--database={CLAMDB}",
                        "--max-filesize=1000M", "--max-scansize=4000M", pfad],
                       capture_output=True, text=True)
    if r.returncode == 0:
        return []
    if r.returncode == 1:
        return [z.rsplit(": ", 1) for z in r.stdout.splitlines() if z.endswith(" FOUND")]
    log("  Virenscan fehlgeschlagen:", (r.stderr or r.stdout).strip()[-300:])
    return None


def ist_echtes_video(d):
    """Prüft die ersten Bytes: Matroska/WebM, MP4/MOV, AVI, MPEG-TS/PS, ASF/WMV."""
    with open(d, "rb") as f:
        k = f.read(400)
    if len(k) < 16:
        return False
    return (k[:4] == b"\x1a\x45\xdf\xa3"                     # mkv, webm
            or k[4:8] in (b"ftyp", b"moov", b"mdat", b"free", b"wide", b"skip")  # mp4, m4v, mov
            or (k[:4] == b"RIFF" and k[8:12] == b"AVI ")       # avi
            or (k[0] == 0x47 and len(k) > 376 and k[188] == 0x47)  # mpeg-ts
            or k[:4] in (b"\x00\x00\x01\xba", b"\x00\x00\x01\xb3")  # mpeg-ps
            or k[:16] == bytes.fromhex("3026b2758e66cf11a6d900aa0062ce6c"))  # asf/wmv


def loeschen(pfad):
    if os.path.isdir(pfad):
        shutil.rmtree(pfad, ignore_errors=True)
    elif os.path.exists(pfad):
        os.remove(pfad)


def pruefen(pfad, kategorie):
    """True, wenn das Paket (noch) existiert und sauber ist."""
    name = os.path.basename(pfad)
    dateien = [pfad] if os.path.isfile(pfad) else list(alle_dateien(pfad))
    hat_video = any(os.path.splitext(d)[1].lower() in VIDEO for d in dateien)
    log("Prüfe:", name)
    funde = virenscan(pfad)
    if funde is None:
        return False
    if funde:
        liste = ", ".join(f"{os.path.basename(d)} ({sig.removesuffix(' FOUND')})" for d, sig in funde)
        if hat_video:
            loeschen(pfad)
            melden("Download gelöscht: Virus", f"{name}: {liste}. Das ganze Paket wurde gelöscht.")
            return False
        for d, _ in funde:
            loeschen(d)
        melden("Virus im Download gelöscht", f"{name}: {liste}")
    if not hat_video:
        return os.path.exists(pfad)
    weg = []
    for d in dateien:
        endung = os.path.splitext(d)[1].lower()
        if endung in GEFAEHRLICH and os.path.exists(d):
            loeschen(d)
            weg.append(os.path.basename(d))
        elif endung in VIDEO and not ist_probe(d) and not ist_echtes_video(d):
            loeschen(pfad)
            melden("Download gelöscht: falsches Video",
                   f"{name}: {os.path.basename(d)} ist keine echte Videodatei (vermutlich Schadsoftware).")
            return False
    if weg:
        melden("Verdächtige Dateien gelöscht", f"{name}: {', '.join(weg)} (gehören nicht zu einem Video)")
    return True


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
    os.makedirs(EINGANG, exist_ok=True)
    pakete = []
    for name in sorted(os.listdir(EINGANG)):
        if name.startswith("."):
            continue
        pfad = os.path.join(EINGANG, name)
        if name in KATEGORIEN and os.path.isdir(pfad):
            pakete += [(os.path.join(pfad, n), name) for n in sorted(os.listdir(pfad)) if not n.startswith(".")]
        else:
            pakete.append((pfad, None))
    neu = False
    if pakete and not clamav_bereit():
        log("Noch keine Virensignaturen – warte mit dem Einsortieren")
        return
    for pfad, kat in pakete:
        try:
            if not ist_ruhig(pfad):
                continue
            stand = max(os.path.getmtime(d) for d in ([pfad] if os.path.isfile(pfad) else alle_dateien(pfad)))
            if GEPRUEFT.get(pfad) == stand:
                continue  # schon geprüft, keine Videos drin → liegen lassen
            if pruefen(pfad, kat):
                neu |= paket_sortieren(pfad, kat)
                if os.path.exists(pfad):
                    GEPRUEFT[pfad] = max((os.path.getmtime(d) for d in
                                          ([pfad] if os.path.isfile(pfad) else alle_dateien(pfad))), default=0)
        except Exception as e:
            log("FEHLER bei", pfad, e)
    if neu:
        jellyfin_neu_einlesen()


if __name__ == "__main__":
    if "--test" in sys.argv:  # nur anzeigen, was mit Namen passieren würde
        for n in sys.argv[sys.argv.index("--test") + 1:]:
            print(n, "→", ziel_fuer(n, os.path.splitext(n)[0], None))
        sys.exit()
    log(f"Sortierer läuft: {EINGANG} → filme/serien/anime (Ruhezeit {RUHE} s)")
    while True:
        durchlauf()
        time.sleep(INTERVALL)
