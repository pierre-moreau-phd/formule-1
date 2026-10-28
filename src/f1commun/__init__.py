"""Réglages et accès aux données communs aux projets F1.

`import f1commun` active le cache partagé (`data/cache/`) pour FastF1 et OpenF1.
"""
import gzip
import json
import re
import sqlite3
import time
import unicodedata
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import quote

import fastf1
import pandas as pd
import requests
import requests_cache

RACINE = Path(__file__).resolve().parents[2]
CACHE = RACINE / "data" / "cache"
F1DB = RACINE / "data" / "f1db" / "f1db.db"
ARCHIVE = RACINE / "data" / "openf1"

CACHE.mkdir(parents=True, exist_ok=True)
fastf1.Cache.configure(cache_dir=str(CACHE))

# Palette validée (skill dataviz, fond clair) : séries dans cet ordre, jamais en boucle.
COULEURS = {
    "surface": "#fcfcfb", "texte": "#0b0b0b", "texte2": "#52514e",
    "discret": "#898781", "grille": "#e1e0d9", "axe": "#c3c2b7",
}
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
# Gommes (fond, texte, nom) : conventions Pirelli, sauf le dur (blanc illisible) en violet.
PNEUS = {
    "SOFT": ("#e34948", "#ffffff", "Tendre"), "MEDIUM": ("#eda100", "#0b0b0b", "Médium"),
    "HARD": ("#6250d6", "#ffffff", "Dur"), "INTERMEDIATE": ("#008300", "#ffffff", "Intermédiaire"),
    "WET": ("#1baf7a", "#ffffff", "Pluie"),
}

OPENF1 = "https://api.openf1.org/v1"
_session = requests_cache.CachedSession(str(CACHE / "openf1"), allowable_codes=(200,))
_dernier_appel = 0.0


def openf1(endpoint, *conditions, **filtres):
    """Interroge OpenF1 (historique gratuit depuis 2023) et renvoie un DataFrame.

    openf1("laps", session_key=11388, driver_number=1)
    openf1("car_data", "speed>=300", session_key=11388)  # comparaisons en texte brut

    Les réponses sont gardées en cache, sauf avec session_key="latest" ; le débit
    est limité à 3 requêtes/s, avec reprise automatique en cas de refus (429).
    """
    global _dernier_appel
    params = [f"{k}={quote(str(v))}" for k, v in filtres.items()]
    params += [c.replace("+", "%2B") for c in conditions]
    url = f"{OPENF1}/{endpoint}?{'&'.join(params)}"
    rafraichir = "latest" in url
    for essai in range(6):
        if rafraichir or not _session.cache.contains(url=url):
            time.sleep(max(0.0, 0.4 - (time.monotonic() - _dernier_appel)))
            _dernier_appel = time.monotonic()
        r = _session.get(url, timeout=60, force_refresh=rafraichir)
        if r.status_code != 429:
            break
        time.sleep(2 ** essai)
    if r.status_code == 404:
        return pd.DataFrame()
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    for col in [c for c in df.columns if c.startswith("date")]:
        df[col] = pd.to_datetime(df[col], format="ISO8601", utc=True)
    return df


# Archive brute : points d'accès par séance (les trois derniers en course seulement), puis par pilote.
PAR_SEANCE = ["session_result", "laps", "stints", "pit", "position", "race_control", "weather",
              "team_radio", "intervals", "starting_grid", "overtakes"]
COURSE_SEULEMENT = {"intervals", "starting_grid", "overtakes"}
PAR_PILOTE = ["car_data", "location"]


def archiver_openf1(annees=(2026, 2025, 2024, 2023), seances=None, pause=2.1):
    """Copie brute d'OpenF1 dans data/openf1/<année>/<séance>/, en JSON compressé.

    Séances terminées, des plus récentes aux plus anciennes ; `seances` restreint à
    certaines session_key. Les fichiers présents sont sautés : relancer reprend une
    copie interrompue et ajoute les nouveaux Grands Prix. Une requête toutes les
    `pause` secondes tient la limite gratuite (30 requêtes/min). Lecture :
    pd.read_json("data/openf1/2026/11396-austin-race/laps.json.gz")
    """
    fin = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=3)
    echecs = 0
    for annee in annees:
        dossier = ARCHIVE / str(annee)
        liste = _brut(f"{OPENF1}/sessions?year={annee}", pause)
        _ecrire(dossier / "sessions.json.gz", liste)
        _ecrire(dossier / "meetings.json.gz", _brut(f"{OPENF1}/meetings?year={annee}", pause))
        liste = sorted((s for s in liste if s.get("date_end") and pd.Timestamp(s["date_end"]) < fin
                        and not s.get("is_cancelled") and (seances is None or s["session_key"] in seances)),
                       key=lambda s: s["date_start"], reverse=True)
        for i, s in enumerate(liste, 1):
            k, debut = s["session_key"], time.monotonic()
            ici = dossier / _slug(f"{k} {s['circuit_short_name']} {s['session_name']}")
            course = s["session_type"] == "Race"
            for e in ["drivers"] + [e for e in PAR_SEANCE if course or e not in COURSE_SEULEMENT]:
                echecs = _copier(ici / f"{e}.json.gz", f"{e}?session_key={k}", pause, echecs)
            numeros = {p["driver_number"] for p in _lire(ici / "drivers.json.gz") or _lire(ici / "laps.json.gz")}
            for e in PAR_PILOTE:
                for n in sorted(numeros):
                    echecs = _copier(ici / e / f"{n:02d}.json.gz", f"{e}?session_key={k}&driver_number={n}",
                                     pause, echecs)
            taille = sum(f.stat().st_size for f in ici.rglob("*.gz")) / 1e6
            print(f"{annee} {i}/{len(liste)} {ici.name} : {taille:.1f} Mo, "
                  f"{(time.monotonic() - debut) / 60:.1f} min", flush=True)


def _copier(chemin, requete, pause, echecs):
    """Télécharge la requête dans `chemin` s'il manque ; renvoie le nombre d'échecs de suite."""
    if chemin.exists():
        return echecs
    url = f"{OPENF1}/{requete}"
    try:
        lignes = _brut(url, pause)
    except RuntimeError as erreur:
        print(f"  échec : {erreur}", flush=True)
        if echecs + 1 >= 5:
            raise RuntimeError("arrêt après 5 échecs de suite : OpenF1 ne répond plus") from erreur
        return echecs + 1
    _ecrire(chemin, lignes)
    with open(ARCHIVE / "manifeste.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"fichier": str(chemin.relative_to(ARCHIVE)), "url": url, "lignes": len(lignes),
                            "le": pd.Timestamp.now(tz="UTC").isoformat()}) + "\n")
    return 0


def _brut(url, pause):
    """Appel hors cache, une requête toutes les `pause` s ; [] si aucun résultat.

    Refus (429), pannes et réponses tronquées : nouvel essai, jusqu'à ~30 min.
    Accès refusé (401/403) : arrêt, la source a sans doute fermé.
    """
    global _dernier_appel
    for essai in range(8):
        time.sleep(max(0.0, pause - (time.monotonic() - _dernier_appel)))
        _dernier_appel = time.monotonic()
        try:
            with _session.cache_disabled():
                r = _session.get(url, timeout=300)
            if r.status_code == 404:
                return []
            if r.status_code in (401, 403):
                raise PermissionError(f"OpenF1 refuse l'accès ({r.status_code}) : {url}")
            if r.status_code not in (429, 500, 502, 503, 504):
                if r.status_code >= 400:
                    raise RuntimeError(f"OpenF1 {r.status_code} : {url}")
                return r.json()
        except (requests.RequestException, ValueError):
            pass
        time.sleep(min(600, 10 * 2 ** essai))
    raise RuntimeError(f"OpenF1 ne répond pas : {url}")


def _ecrire(chemin, donnees):
    """JSON compressé, écrit via un fichier temporaire : jamais de fichier tronqué."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_name(chemin.name + ".tmp")
    with gzip.open(temporaire, "wt", encoding="utf-8") as f:
        json.dump(donnees, f)
    temporaire.replace(chemin)


def _lire(chemin):
    if not chemin.exists():
        return []
    with gzip.open(chemin, "rt", encoding="utf-8") as f:
        return json.load(f)


def _slug(texte):
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", texte.lower()).strip("-")


def f1db(maj=False):
    """Connexion SQLite à F1DB (historique depuis 1950), téléchargée au premier appel.

    maj=True récupère la dernière version publiée (une par course).
    """
    if maj or not F1DB.exists():
        F1DB.parent.mkdir(parents=True, exist_ok=True)
        archive = F1DB.with_suffix(".zip")
        urllib.request.urlretrieve(
            "https://github.com/f1db/f1db/releases/latest/download/f1db-sqlite.zip", archive
        )
        with zipfile.ZipFile(archive) as z:
            F1DB.write_bytes(z.read(next(n for n in z.namelist() if n.endswith(".db"))))
        archive.unlink()
    return sqlite3.connect(F1DB)


def style():
    """Applique le style graphique commun à matplotlib : fond clair, grille discrète, traits de 2 px."""
    import matplotlib as mpl
    from cycler import cycler

    c = COULEURS
    mpl.rcParams.update({
        "figure.facecolor": c["surface"], "axes.facecolor": c["surface"],
        "savefig.facecolor": c["surface"], "figure.dpi": 110,
        "text.color": c["texte"], "axes.labelcolor": c["texte2"],
        "axes.edgecolor": c["axe"], "axes.linewidth": 1,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.axisbelow": True,
        "grid.color": c["grille"], "grid.linewidth": 0.8, "grid.linestyle": "-",
        "xtick.color": c["axe"], "ytick.color": c["axe"],
        "xtick.labelcolor": c["texte2"], "ytick.labelcolor": c["texte2"],
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlecolor": c["texte"], "axes.prop_cycle": cycler(color=SERIES),
        "lines.linewidth": 2, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "legend.frameon": False, "legend.labelcolor": c["texte2"],
    })
