# Effet du règlement 2026 : 2025 contre 2026, même circuit — fiche pré-enregistrée

Écrite le 24/11/2026, **avant tout calcul**. Seule la structure a été regardée : liste des qualifs archivées (19 circuits ont des qualifs de Grand Prix en 2025 et en 2026), colonnes de `session_result`, `laps` et `car_data` (≈ 5 mesures/s : vitesse, accélérateur, frein, rapport, régime). Aucun temps ni aucune vitesse n'a été comparé. Tout changement après résultats passe par un amendement daté, en fin de fiche.

## Question
Sur un même circuit, qu'est-ce que le règlement 2026 (nouveaux moteurs à 50 % électrique, aéro active, fin du DRS, voitures plus petites, pneus plus étroits) a changé en qualif ?
1. **Temps de la pole.**
2. **Vitesse de pointe** au piège de vitesse.
3. **Perte de vitesse à pleins gaz** : la voiture ralentit-elle en bout de ligne droite, pied au plancher, quand la batterie ne suit plus ?

Plus un tableau descriptif des gommes Pirelli nommées par Grand Prix (C1–C6 en 2025, C1–C5 en 2026), recueilli sur le web, sans test.

## Données
- Archive OpenF1 figée (`data/openf1/`), **qualifs des Grands Prix** (pas les qualifs sprint) des circuits courus en 2025 et en 2026 : `session_result`, `laps`, `stints`, `car_data`.
- Unité de groupe : le circuit (une paire 2025–2026 par circuit).

## Exclusions (effectifs rapportés)
1. **Qualif humide** : un relais INTERMEDIATE ou WET dans la séance, l'une ou l'autre année → circuit exclu.
2. **Tracé modifié** : longueur du tour (intégrale de la vitesse sur le tour de pole) différente de plus de 1,5 % entre les deux années → circuit exclu.
3. Tour d'un pilote introuvable dans la télémétrie (voir M3) → ce pilote est ignoré pour M3 ; métrique M3 du circuit calculée s'il reste au moins 5 pilotes.

## Mesures (par circuit et par année)
- **M1, temps de la pole** : meilleur temps de la séance, toutes phases (Q1, Q2, Q3), lu dans `session_result.duration`. Écart en % : 100 × (t2026 / t2025 − 1).
- **M2, vitesse de pointe** : pour chacun des 10 premiers du classement, sa vitesse maximale au piège (`laps.st_speed`) sur la séance ; médiane de ces 10 valeurs. Écart en km/h.
- **M3, perte à pleins gaz** : pour chacun des 10 premiers, télémétrie de son meilleur tour (le tour de `laps` dont la durée égale à 0,005 s près son meilleur temps officiel ; fenêtre `date_start` → `date_start + lap_duration`). Sur les paires de mesures consécutives où l'accélérateur est ≥ 98 % et le frein à 0 dans les deux mesures, somme des baisses de vitesse (km/h). Médiane sur les pilotes. Écart en km/h par tour.

## Règle de lecture
- Pour chaque mesure : écart moyen sur les circuits (chaque circuit pèse autant), IC par bootstrap de 10 000 tirages des circuits. Trois mesures : **IC à 98,3 % (Bonferroni)**.
- **« Le règlement 2026 a changé la mesure » seulement si l'IC exclut 0** ; sinon « pas de différence détectée ».
- C'est une comparaison avant/après, pas une expérience : tout ce qui change entre deux années sur un circuit (météo sèche mais différente, asphalte refait, évolution des voitures au fil de la saison) y entre aussi. On parle d'écart 2026 − 2025, pas d'effet causal démontré.

## Rapporté pour décrire
- Tableau par circuit des trois mesures et des écarts ; figures.
- M3 en 2025 seul : niveau de référence (les baisses de vitesse à pleins gaz y existent déjà un peu : passages de rapports, montées, bruit de mesure au km/h près).
- Gommes Pirelli 2025 et 2026 par Grand Prix, et pour les circuits de la question Q2 de `analyses/degradation-pneus/`, si la gomme dure a changé de numéro C (en gardant en tête que la gamme 2026 est nouvelle : même numéro ne veut pas dire même pneu).

## Verdict (24/11/2026, relu par `relecteur-methodo` : réserves)
Version principale (fiche + A1) : 14 circuits secs comparables ; exclus : Interlagos 2026 et Las Vegas 2025 (qualifs humides), Bakou (pas de tours en 2025), Monza et Suzuka (longueur du tour de pole hors tolérance, en fait faussée par une télémétrie figée en 2026). Version A2 : 16 circuits (15 pour M3). IC à 98,3 %, bootstrap des circuits. Figures : `results/fig_*.png` (version principale).

| Mesure | Fiche + A1 (14 circuits) | A2 (16 / 15 circuits) | Lecture |
|---|---|---|---|
| M1, temps de la pole | +2,9 % [+2,3 ; +3,6] | +2,9 % [+2,3 ; +3,5] | **plus lent en 2026**, sur chacun des 14 circuits (de +1,2 % à Mexico à +4,6 % à Melbourne) |
| M2, vitesse au piège | −6,4 km/h [−14,4 ; +1,6] | −7,6 km/h [−14,6 ; −0,4] | **pas de différence robuste** : la règle bascule avec A2, mais l'IC de Student contient 0 ; très variable selon le circuit (−32 à Melbourne, +20 au Hungaroring) |
| M3, vitesse perdue pied au plancher | +47 km/h/tour [+26 ; +75] | +46 [+25 ; +72] | **nettement plus en 2026** ; 13 circuits sur 14 en hausse, rien à Monaco ni à Singapour, jusqu'à +148 à Spa |

- **M3 en 2025** : 7 à 8 km/h par tour en moyenne (virages à fond, montées) ; Silverstone (44) et Spa (32) en avaient déjà.
- **Ce que M3 ne dit pas** : pied au plancher ne veut plus dire pleine puissance en 2026. La vitesse perdue mélange la recharge de la batterie pied au plancher (« super clipping », un choix d'écurie), la baisse réglementaire de l'aide électrique à haute vitesse et la batterie vide ; « la batterie ne suit plus » reste une hypothèse. M3 est un minorant : la gestion d'énergie à mi-pédale et les levers de pied lui échappent.
- **Sensibilité de M3** (relecture) : seuil d'accélérateur 95 à 100 % → +46 à +47 ; sans la condition de frein +50 ; au-dessus de 250 km/h seulement +45 ; sans Spa +40 [+22 ; +59].
- **Avant et après Miami 2026** (règles d'énergie modifiées), descriptif : +62 km/h sur 2 circuits (Melbourne, Shanghai) contre +44 sur 13. Trop peu de circuits avant Miami pour conclure.
- **Confondants** : écart avant/après, pas un effet isolé du règlement. M1 mêle le règlement (voitures et pneus plus petits) et l'immaturité de voitures de première année face aux voitures 2025 abouties ; le top 10 n'est pas le même d'une année à l'autre ; les 14 circuits partagent le même plateau, l'IC décrit la dispersion entre circuits pour cette paire de saisons.
- **Télémétrie** : OpenF1 a des blocs de mesures figées, surtout en 2026 (18 tours écartés par A2, contre 3 en 2025). Ils sous-estiment M3 ; leur retrait (A2) ne change pas la lecture.

**Gommes Pirelli** (`donnees/pirelli_nominations.csv`, recueilli sur le web le 24/11, source par ligne ; `src/pirelli.py`, `results/pirelli_2025_2026.csv`). Sur 21 circuits nommés les deux années, la dure garde le même numéro C 12 fois, passe à plus tendre 5 fois, à plus dur 4 fois ; la gamme 2026 est nouvelle (C1–C5, pneus plus étroits) et Pirelli ne donne pas d'équivalence avec 2025. Conséquence pour `analyses/degradation-pneus/` (Q2, dur) : le plus gros écart vient d'Austin, où la dure est passée du C1 au C2. Sur les 7 circuits où elle garde son numéro, l'écart de dégradation 2026 − 2025 tombe à +0,010 s/tour [−0,002 ; +0,023] (IC 95 %, descriptif) : compatible avec zéro.

**Pistes ouvertes** : vérifier l'emplacement du piège de vitesse chaque année ; séparer M3 entre lignes droites et virages passés à fond (courbure tirée de `location`) ; M3 en course.

## Amendements
**A1 — 24/11/2026, écrit avant tout calcul de mesure** (seul l'inventaire des données a tourné : tours retrouvés, séances humides).
- **Données manquantes** : OpenF1 n'a aucun tour pour les qualifs de Bakou 2025 (`laps` vide). M2, M3 et la longueur du tour y sont incalculables. Sans longueur, le contrôle du tracé (exclusion 2) est impossible : **un circuit dont la longueur manque une année est exclu de toutes les mesures**, Bakou compris.
- **Classement** : une position non numérique dans `session_result` (« RT » à Singapour 2026) vaut « non classé ».
- Inventaire constaté : 19 circuits communs ; humides : Interlagos 2026, Las Vegas 2025 ; les 10 meilleurs tours sont retrouvés dans la télémétrie partout ailleurs. Il resterait donc 16 circuits, sous réserve du contrôle du tracé.
- **Correctif après calcul (24/11)** : le code n'excluait pas Bakou du temps de pole (une longueur manquante comparée au seuil donnait « faux »). Corrigé pour suivre A1 ; avec Bakou, M1 donnait +2,81 % [2,16 ; 3,45], même lecture.

**A2 — 24/11/2026, écrit après les résultats et la relecture (`relecteur-methodo`), qui a déjà chiffré l'effet de ces corrections : amendement non aveugle.** La version de la fiche (+ A1) reste la version principale ; A2 est publiée à côté (`results/a2/`).
- **Télémétrie figée** : en 2026 surtout, des blocs de mesures restent identiques (vitesse, régime, rapport, accélérateur) pendant plusieurs secondes. Ils raccourcissent ou allongent la longueur intégrée (Suzuka 2026 : 24,5 s figées sur le tour de pole, −6,6 % ; Monza 2026 : 3,6 s, +1,8 %) et cachent des baisses de vitesse (M3 sous-estimé). Un tour est écarté s'il contient au moins 5 mesures identiques de suite sur ces quatre canaux, ou si sa vitesse maximale est nulle (Miami 2025, un tour tout à zéro). La règle des 5 pilotes minimum reste.
- **Contrôle du tracé** : sur la médiane des longueurs des tours gardés, au lieu du seul tour de pole.
- **Meilleur tour** : le tour dont la durée est la plus proche du temps officiel (la version de la fiche prenait le premier à 0,005 s près ; 2 mauvais choix sur 370 tours).
- **Descriptif** : M3 avant et après Miami 2026, date à laquelle la recharge autorisée pied au plancher est passée de 250 à 350 kW et l'énergie récupérable en qualif de 8 à 7 MJ (selon The Race, non vérifié dans le règlement FIA).
