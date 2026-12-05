"""Sortiert fertige JDownloader-Downloads in die Jellyfin-Ordner.

Eingang:  /medien/downloads/<Paket>/...           (JDownloader-Zielordner)
Ziel:     /medien/filme/Titel (Jahr)/Titel (Jahr).mkv
          /medien/serien/Name/Season 01/Name S01E02.mkv
          /medien/anime/Name/...
Erkennung am Datei- bzw. Paketnamen: S01E02 / 1x02 → Serie, "[Gruppe] Name - 05" → Anime,
sonst Film. Erzwingen: Paket in JDownloader nach downloads/filme, downloads/serien oder
downloads/anime speichern. Ein Paket wird erst angefasst, wenn RUHE Sekunden lang keine Datei
mehr geändert wurde und nichts mehr lädt (.part). Danach wird Jellyfin neu einlesen lassen.
"""
import os, re, sys, time, json, shutil, urllib.request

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
KRAM = {".nfo", ".txt", ".jpg", ".jpeg", ".png", ".url", ".sfv", ".md5", ".exe", ".html", ".srr"}
KATEGORIEN = ("filme", "serien", "anime")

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
    for pfad, kat in pakete:
        try:
            if ist_ruhig(pfad):
                neu |= paket_sortieren(pfad, kat)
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
