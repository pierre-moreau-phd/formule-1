# Formule 1 — statistiques, prédictions et jeu de simulation

## Arborescence
- `analyses/` — un sous-dossier par analyse aboutie (notebook ou script + conclusions)
- `essais/` — tests rapides, prototypes, brouillons
- `data/cache/` — cache partagé des données téléchargées (FastF1, OpenF1), à ne pas versionner
- `data/f1db/` — base F1DB (SQLite), téléchargée au premier appel de `f1commun.f1db()`, à ne pas versionner
- `data/openf1/` — archive brute figée d'OpenF1 (JSON compressé, un dossier par séance, `manifeste.jsonl`, `journal.log`), à ne pas versionner

## Utilisation
- `uv run jupyter lab` — lance Jupyter dans l'environnement du dossier
- `uv add <paquet>` — ajoute une dépendance
- `import f1commun as f1` en tête de notebook ou de script — active le cache partagé, puis :
  - `f1.openf1("laps", session_key=…)` — requête OpenF1 → DataFrame (cache + limite de débit)
  - `f1.archiver_openf1()` — copie toutes les séances terminées (2023 → 2026) dans `data/openf1/` ; reprend une copie interrompue, à relancer après chaque Grand Prix ; lecture : `pd.read_json("data/openf1/2026/11396-austin-race/laps.json.gz")`
  - `f1.f1db()` — connexion SQLite à F1DB (`f1.f1db(maj=True)` pour la mettre à jour)
  - `f1.style()` — style graphique commun ; palettes `f1.SERIES` et `f1.PNEUS`
- Point de départ : `essais/01-prise-en-main.ipynb` (GP de Singapour 2026, les trois sources)

## Sources de données
- **OpenF1 API** — tours, relais, arrêts, télémétrie (~4 mesures/s), positions, météo, radios, depuis 2023 ; historique gratuit (3 requêtes/s, 30/min), temps réel payant ; licence CC BY-NC-SA 4.0 (usage non commercial)
- **F1DB** — historique complet depuis 1950 (résultats, qualifs, grilles, arrêts, classements), mis à jour à chaque course
- **FastF1** (Python) — calendrier et résultats sans compte ; tours et télémétrie (depuis 2018) seulement avec un abonnement F1 TV : variables `F1_USERNAME` et `F1_PASSWORD`
- **Jolpica-F1 API** — successeur d'Ergast : résultats et classements depuis 1950 (utilisé par FastF1)

À noter : en 2026 (nouvelle réglementation, fin du DRS), le canal `drs` de la télémétrie est vide.

## Projets
Trois chantiers sur le même socle de données. Le jeu prendra des mois ; les analyses et les pronostics avancent à chaque Grand Prix et le nourrissent (usure des pneus, stratégie, simulation de tour).

Suivi : ces tableaux, la [page de suivi](https://claude.ai/artifact/PuijZvtwZo7kjZPRcAbrgh) (onglets : vue d'ensemble, pronostics, chantiers, décisions, calendrier, journal) et la [page Notion](https://app.notion.com/p/408bd46694ae812c8a0adf21d5e1dcba), à mettre à jour ensemble.

### Socle de données
| Sujet | Où | Statut |
|---|---|---|
| Accès aux données : OpenF1, F1DB, style graphique | `src/f1commun/` | Fait (26/10/2026) |
| Prise en main des sources : rythme, pneus, télémétrie, historique (GP de Singapour 2026) | `essais/01-prise-en-main.ipynb` | Fait (26/10/2026) |
| Archive brute OpenF1 2023–2026 : 455 séances, 3,3 Go | `data/openf1/` | Fait (29/10/2026) ; à relancer après chaque GP |

### Statistiques
| Sujet | Où | Statut |
|---|---|---|
| Dégradation des pneus par gomme et âge (OpenF1 2023–2026, fiche pré-enregistrée + amendement A1) | `analyses/degradation-pneus/` | Fait (23/11/2026), relu. Par tour d'âge : tendre 0,066 s, médium 0,059 s, dur 0,050 s ; en 2026 les trois ≈ 0,05 s. Dur 2026 contre 2025 : +0,017 s/tour selon la règle, signal fragile, qui tombe à +0,010 [−0,002 ; +0,023] sur les circuits où la dure garde son numéro Pirelli ; rien de détecté pour tendre et médium |
| Effet du règlement 2026 : qualifs 2025 contre 2026, même circuit (fiche pré-enregistrée + deux amendements) | `analyses/reglement-2026/` | Fait (24/11/2026), relu. Pole +2,9 % plus lente (14 circuits sur 14) ; vitesse au piège sans différence robuste ; vitesse perdue pied au plancher +47 km/h par tour (Spa +148, rien à Monaco). Gommes Pirelli 2025–2026 recueillies : le dur « plus dégradant » de 2026 tient surtout à Austin (C1 → C2) |
| Dépassements : mode Overtake contre DRS | — | Idée |
| Temps perdu aux stands par circuit | — | Idée |

### Prédictions
| Sujet | Où | Statut |
|---|---|---|
| Résultat de course depuis la grille (F1DB, découpage par saison, intervalles de confiance) | `analyses/pred-grille/` | Fait (22/11/2026), trois tours relus. Ordre : la forme d'équipe bat la grille de justesse, sans robustesse. Probabilités : Plackett–Luce par étape (P2), nettement meilleur que la grille seule. Pole : juste jusqu'en 2024 (54 % annoncés, 50 % réalisés), trop prudent en 2025–2026 (46–52 % contre 69 %) ; l'écart en qualif n'y change rien |
| Pronostics en direct sur les GP restants de 2026 | `analyses/pred-grille/pronostics/`, `analyses/pred-saison/pronostics/`, onglet Pronostics de la page de suivi | Qatar noté (30/11) : avant les qualifs (S1, committé le 23/11) Brier3 0,064, Antonelli vainqueur à 25 % ; après les qualifs (P2, écrit APRÈS la course, rétrospectif, sans rien de la course) Brier3 0,055, Antonelli à 18 %, Russell en pole à 50 %. Une seule course : rien à conclure. Abou Dabi avant les qualifs écrit le 01/12 (S1 : Antonelli ≈ 32 %, Russell ≈ 27 %). **Prochaine étape** : Abou Dabi après ses qualifs (05/12), committé avant le départ ; le pronostic écrit aussi T (test prospectif du tour 4). Las Vegas refait après coup pour tester la chaîne |
| Pronostic avant les qualifs et fin de saison 2026 (Monte Carlo) | `analyses/pred-saison/` | Fait (23/11/2026), relu. Sans la grille, S1 (forme d'écurie + qualifs du pilote) bat le hasard pour le podium et les points, pas pour la victoire. Qatar : Antonelli ≈ 25 %. Fin de saison : Verstappen 2e à 95–98 %, 3e place ouverte (Russell 38–41 %, Norris 29 %, Hamilton 22–23 %), Red Bull 3e des constructeurs à 69–77 %. Après le Qatar (01/12) : Russell 3e à 72–77 %, Norris 17–20 %, Hamilton 6–8 % ; 3e des constructeurs à pile ou face, Red Bull 51–52 % contre McLaren (456 points chacun) |
| Rythme de course depuis les longs relais des essais libres (tour 4 de la prédiction, avec le sprint) | `analyses/pred-grille/` (amendements 3 à 5) | Fait (30/11/2026), relu (« réserves », corrigées). **Écarté** : sur 2024, T − P2 −0,0002 [−0,0007 ; +0,0003] ; au contrôle 2025–2026, T un peu moins bon (+0,0006 [+0,0001 ; +0,0012]), surtout avec l'EL1 des week-ends sprint. P2 reste. Test prospectif : T écrit à côté de P2 d'Abou Dabi à fin 2027 |
| Stratégie : nombre d'arrêts et fenêtres | — | Idée |
| Simulation de course Monte Carlo | — | Idée |

### Jeu de simulation
[Tour Fantôme](https://claude.ai/artifact/D5S72rfiT4s2uKi2MocqPh), jeu navigateur sur Austin 2026, contre les vrais tours des qualifications et dans la course rejouée. Code, état et feuille de route : dépôt dédié `~/Projets/simu-f1` (privé, compte GitHub perso), section « Reprendre » de son README et `PLAN.md`. Né le 01/11/2026 comme essai de Claude sur la branche locale `essai/jeu-test`, gardée ici pour les empreintes de commits que citent ses comptes rendus. Devenu la base du jeu le 25/11/2026 ; le cadrage Godot (`~/reports/Cadrage simulation F1 2026.md`) est mis de côté. Le jeu lit l'archive `data/openf1/` de ce dépôt.

| Phase | Sortie | Statut |
|---|---|---|
| 0. Remettre au propre | Dépôt dédié, contrôles verts, physique v2 figée (tag `v2`) | Fait (25/11/2026) |
| 1. Premier roulage | Notes de Pierre au volant (G29), essai du retour de force | Clavier fait 25/11 (5/5/5 avec aides) ; volant prêt, **à tester chez Pierre** |
| 2. Physique v3 : une seule voiture | Tour valide du pilote automatique à ± 1,5 % de la pole ; test scellé ouvert une fois | À faire |
| 3. Course et stratégie | Trois gommes, usure calée sur `analyses/degradation-pneus/`, arrêts aux stands | À faire |
| 4. Nouveaux circuits | Chaîne OpenF1 → circuit jouable, d'abord Suzuka, Miami, Monza et Singapour | À faire |
