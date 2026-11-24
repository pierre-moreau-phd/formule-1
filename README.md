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
| Pronostics en direct sur les GP restants de 2026 | `analyses/pred-grille/pronostics/`, `analyses/pred-saison/pronostics/`, onglet Pronostics de la page de suivi | Qatar avant les qualifs écrit et committé (23/11). **Prochaine étape** : Qatar après les qualifs du 28/11 (`pronostic.py ecrire 1171 11424`), puis noter les deux après la course ; Abou Dabi après ses qualifs (05/12). Las Vegas refait après coup pour tester la chaîne |
| Pronostic avant les qualifs et fin de saison 2026 (Monte Carlo) | `analyses/pred-saison/` | Fait (23/11/2026), relu. Sans la grille, S1 (forme d'écurie + qualifs du pilote) bat le hasard pour le podium et les points, pas pour la victoire. Qatar : Antonelli ≈ 25 %. Fin de saison : Verstappen 2e à 95–98 %, 3e place ouverte (Russell 38–41 %, Norris 29 %, Hamilton 22–23 %), Red Bull 3e des constructeurs à 69–77 % |
| Rythme de course depuis les longs relais des essais libres | — | Idée |
| Stratégie : nombre d'arrêts et fenêtres | — | Idée |
| Simulation de course Monte Carlo | — | Idée |

### Jeu de simulation
Jeu original (pas un clone de F1 25), sur COTA d'abord, dans un dépôt dédié à créer (`~/Projets/simu-f1`). Cadrage : `~/reports/Cadrage simulation F1 2026.md` (Godot .NET + noyau C# à 1 kHz, 7 étapes, 9 décisions).

| Étape | Critère de sortie | Statut |
|---|---|---|
| Cadrage technique | Moteur, physique, circuit, données, risques | Fait (28/10/2026) |
| 0. Simulation de tour en Python | Pole (1:34.035) et pointe (341,9 km/h) dans la tolérance fixée | À faire |
| 1. COTA en maquette grise | 5,51 km, dénivelé ≈ 30 m, profil conforme à l'altitude d'OpenF1 | À faire |
| 2. Voiture conduisible à la manette | Tours stables, départ arrêté, stands ; tests verts | À faire |
| 3. Monoplace 2026 calibrée | Vitesses, freinages, pointes proches des médianes réelles | À faire |
| 4. Réel contre simulé | Fantôme de pole synchronisé, course rejouée de bout en bout | À faire |
| 5. Course et habillage | Course complète jouable, image stable | À faire |
| 6. Volant (optionnel) | Retour de force à 360 Hz ou plus | Idée |

Décision à prendre avant l'étape 0 : chiffrer le « réalisme » (tolérances sur le temps au tour, les vitesses aux pièges, les points de freinage). Les autres décisions ouvertes sont sur la page de suivi et dans Notion.
