# Formule 1 — analyses de données et essais

## Arborescence
- `analyses/` — un sous-dossier par analyse aboutie (notebook ou script + conclusions)
- `essais/` — tests rapides, prototypes, brouillons
- `data/cache/` — cache partagé des données téléchargées (FastF1, OpenF1), à ne pas versionner
- `data/f1db/` — base F1DB (SQLite), téléchargée au premier appel de `f1commun.f1db()`, à ne pas versionner

## Utilisation
- `uv run jupyter lab` — lance Jupyter dans l'environnement du dossier
- `uv add <paquet>` — ajoute une dépendance
- `import f1commun as f1` en tête de notebook ou de script — active le cache partagé, puis :
  - `f1.openf1("laps", session_key=…)` — requête OpenF1 → DataFrame (cache + limite de débit)
  - `f1.f1db()` — connexion SQLite à F1DB (`f1.f1db(maj=True)` pour la mettre à jour)
  - `f1.style()` — style graphique commun ; palettes `f1.SERIES` et `f1.PNEUS`
- Point de départ : `essais/01-prise-en-main.ipynb` (GP de Singapour 2026, les trois sources)

## Sources de données
- **OpenF1 API** — tours, relais, arrêts, télémétrie (~4 mesures/s), positions, météo, radios, depuis 2023 ; historique gratuit (3 requêtes/s), temps réel payant
- **F1DB** — historique complet depuis 1950 (résultats, qualifs, grilles, arrêts, classements), mis à jour à chaque course
- **FastF1** (Python) — calendrier et résultats sans compte ; tours et télémétrie (depuis 2018) seulement avec un abonnement F1 TV : variables `F1_USERNAME` et `F1_PASSWORD`
- **Jolpica-F1 API** — successeur d'Ergast : résultats et classements depuis 1950 (utilisé par FastF1)

À noter : en 2026 (nouvelle réglementation, fin du DRS), le canal `drs` de la télémétrie est vide.

## Projets
| Dossier | Sujet | Statut |
|---|---|---|
| `essais/01-prise-en-main.ipynb` | Prise en main des sources : rythme, pneus, télémétrie, historique | Fait |
