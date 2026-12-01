# Formule 1 — statistiques, prédictions et jeu de simulation

Contexte pour Claude. Lire `README.md` (sources, utilisation, projets) avant de commencer.

## Environnement
- Python géré par `uv` : `uv run …`, `uv add <paquet>` ; jamais `pip install`.
- Toujours `import f1commun as f1` (cache partagé dans `data/cache/`) et passer par ses fonctions plutôt qu'appeler les API directement.
- Exécuter un notebook avant de le committer : `uv run jupyter nbconvert --to notebook --execute --inplace <notebook>`.

## Données
- Tours, relais, arrêts, télémétrie (depuis 2023) : `f1.openf1(endpoint, …)`, qui gère le cache et la limite de 3 requêtes/s.
- Archive brute figée d'OpenF1 : `data/openf1/<année>/<session_key>-<circuit>-<séance>/` (`f1.archiver_openf1()`, à relancer après chaque GP). La lire avec `pd.read_json` pour la télémétrie et les positions en volume, et si l'API ferme.
- Historique (depuis 1950) : `f1.f1db()`. Résultats dans `race_data`, filtrés par `type` (`RACE_RESULT`, `QUALIFYING_RESULT`, `PIT_STOP`…) ; la table `race` contient aussi les courses à venir.
- FastF1 : calendrier et résultats seulement. Tours et télémétrie exigent un abonnement F1 TV (`F1_USERNAME`, `F1_PASSWORD`) ; sans, le live timing répond 401.
- Les numéros de pilotes changent d'une saison à l'autre (2026 : NOR n° 1, VER n° 3) : joindre `drivers` et travailler avec `name_acronym`.
- OpenF1 ne fournit pas la distance : l'obtenir en intégrant la vitesse. En 2026, le canal `drs` est vide (fin du DRS).
- Ne jamais versionner `data/` (cache, F1DB).

## Organisation
- `essais/NN-sujet.ipynb` pour les tests ; `analyses/<sujet>/` pour une analyse aboutie, avec ses conclusions.
- Le jeu (Tour Fantôme) a son propre dépôt, `~/Projets/simu-f1`, qui lit l'archive `data/openf1/` d'ici : ne pas la déplacer. Son tableau de chantier reste dans le README d'ici.
- Ajouter chaque nouveau projet au tableau de son chantier (socle, statistiques, prédictions, jeu), dans « Projets » du `README.md`.
- Le suivi vit à trois endroits, à tenir ensemble : le README ; la page de suivi https://claude.ai/artifact/PuijZvtwZo7kjZPRcAbrgh, dont les données (collections `taches`, `decisions`, `gp`, `journal`, `pronostics`, et le document `meta/pred` qui résume le modèle) se modifient avec l'outil ArtifactData, sans republier la page ; la page Notion « Formule 1 » (https://app.notion.com/p/408bd46694ae812c8a0adf21d5e1dcba). Après chaque avancée (analyse finie, étape du jeu, décision, archive relancée), mettre les trois à jour et ajouter une ligne au journal.

## Graphiques
- `f1.style()` en tête ; couleurs de `f1.SERIES` dans l'ordre (jamais en boucle), `f1.PNEUS` pour les gommes.
- Suivre le skill `dataviz` : toute nouvelle palette passe son validateur, jamais deux axes y, textes en couleurs de texte (pas celles des séries).
- Titres, axes et légendes en français.

## Méthode
- Expliciter les filtres (premier tour, tours aux stands, neutralisations) et la taille des échantillons.
- Modèles prédictifs : découpage temporel (par course ou saison), jamais aléatoire ; donner des intervalles de confiance. Faire relire une analyse aboutie par l'agent `relecteur-methodo`.
- Bancs pré-enregistrés : règles écrites et committées avant tout calcul, code committé avant le test, amendements datés (modèle : `analyses/pred-grille/README.md`).
- Pronostics : `analyses/pred-grille/src/pronostic.py` après les qualifs, committé avant la course, noté après ; pousser le `.page.json` dans la collection `pronostics` de la page de suivi (mode d'emploi dans `analyses/pred-grille/README.md`). Chaque pronostic écrit aussi T, test prospectif du tour 4 (rythme des essais libres et sprint), noté à côté de P2 jusqu'à la fin de 2027 ; ne pas l'afficher comme le modèle des pronostics. Le Qatar 2026 a aussi un pronostic d'avant les qualifs (`analyses/pred-saison/`, noté le 30/11).
- Fin de saison 2026 (`saison.py saison_a1`, mise à jour après le Qatar : `saison.py saison_abou_dabi`) : probabilités annoncées en fourchette entre la version sans choc et le choc d'écurie calibré ; ne pas afficher une probabilité de la version sans choc comme un chiffre ferme.

## Git
- Remote en SSH via l'alias `github.com-perso` (compte pierre-moreau-phd). Le compte gh actif est Pierre-mis : pour une commande `gh` sur ce repo, `gh auth switch --user pierre-moreau-phd`, puis revenir.
