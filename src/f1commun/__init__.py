"""Réglages et accès aux données communs aux projets F1.

`import f1commun` active le cache partagé (`data/cache/`) pour FastF1 et OpenF1.
"""
import sqlite3
import time
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import quote

import fastf1
import pandas as pd
import requests_cache

RACINE = Path(__file__).resolve().parents[2]
CACHE = RACINE / "data" / "cache"
F1DB = RACINE / "data" / "f1db" / "f1db.db"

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
