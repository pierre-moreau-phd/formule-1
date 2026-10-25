"""Réglages communs aux projets F1 : `import f1commun` active le cache FastF1 partagé."""
from pathlib import Path

import fastf1

RACINE = Path(__file__).resolve().parents[2]
CACHE = RACINE / "data" / "cache"

CACHE.mkdir(parents=True, exist_ok=True)
fastf1.Cache.enable_cache(str(CACHE))
