# Formule 1 — analyses de données et essais

## Arborescence
- `analyses/` — un sous-dossier par analyse aboutie (notebook ou script + conclusions)
- `essais/` — tests rapides, prototypes, brouillons
- `data/cache/` — cache partagé des données téléchargées (FastF1…), à ne pas versionner

## Utilisation
- `uv run jupyter lab` — lance Jupyter dans l'environnement du dossier
- `uv add <paquet>` — ajoute une dépendance
- `import f1commun` en tête de notebook ou de script — active le cache FastF1 partagé (`data/cache/`)

## Sources de données
- **FastF1** (Python) — timing, télémétrie, météo, depuis 2018
- **Jolpica-F1 API** — successeur d'Ergast : résultats et classements depuis 1950
- **OpenF1 API** — télémétrie et données en direct, depuis 2023

## Projets
| Dossier | Sujet | Statut |
|---|---|---|
