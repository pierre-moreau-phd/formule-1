# Pronostic avant les qualifs et fin de saison 2026 — fiche pré-enregistrée

Écrite le 23/11/2026, **avant tout calcul**. Rien n'a été regardé au-delà de la structure : calendrier (Qatar le 29/11, Abou Dabi le 06/12, pas de sprint), classements après Las Vegas (pilotes : Antonelli 402, champion ; Verstappen 304, Hamilton 267, Russell 264, Norris 264, Leclerc 250 ; constructeurs : Red Bull 440, McLaren 431 aux 3e et 4e places). Aucun seuil ne bouge après résultats ; tout changement passe par un amendement daté, en fin de fiche.

## Questions
1. Sans connaître la grille, quelles chances de victoire, de podium et de points pour chaque pilote au Qatar ? Le pronostic est committé avant les qualifs du 28/11, puis comparé à celui d'après les qualifs (modèle P2 de `analyses/pred-grille/`).
2. Probabilités du classement final 2026, pilotes et constructeurs, en simulant Qatar et Abou Dabi.

## Données
Celles de `analyses/pred-grille/` (F1DB, Grands Prix 2014–2026, sprints exclus, mêmes exclusions), chargées par `pred_proba.charger()`. Cible : rang d'arrivée parmi les partants. Unité de groupe : la course.

## Variantes (Plackett–Luce à coefficients par étape, classe `PLParEtape` du tour 2, mêmes groupes d'étapes)
| Nom | Log-force | Rôle |
|---|---|---|
| U « uniforme » | aucune : victoire 1/n, podium 3/n, points 10/n | témoin non informatif |
| S0 « forme d'équipe » | forme_equipe | référence |
| S1 « forme d'équipe + qualif du pilote » | forme_equipe + forme_qualif | candidate |

- forme_equipe : celle du tour 2 (place moyenne d'arrivée des voitures classées de la lignée d'écurie, 5 dernières courses).
- forme_qualif : place moyenne en qualif du pilote (`race_qualification_position_number`) sur ses 5 dernières courses, strictement antérieures. K = 5 fixé, comme pour la forme d'équipe, sans sélection. Valeur manquante (débutant) → moyenne de l'ajustement.
- La grille de la course prédite n'entre dans aucune variante.

## Sélection, puis test
- **Sélection, origine glissante 2022–2024** (comme le tour 2) : pour chaque saison s, ajustement sur les saisons < s, évaluation sur s.
- Métrique : Brier3 par course (moyenne des Brier de victoire, podium, points ; `pred_proba.evaluer`), 4 000 tirages.
- **Règle : S1 est RETENUE si la borne haute de l'IC à 95 % du ΔBrier3 apparié (S1 − S0), bootstrap de 10 000 tirages par course, est < 0. Sinon S0.** Décision committée avant le test.
- **Test 2025–2026** (ajustement sur 2014–2024, touché une fois), rapporté sans décision : Brier3 du modèle retenu contre U, et contre P2 (avec la grille, connue après coup) pour mesurer ce que la grille apporte ; calibration de la probabilité de victoire par tranches.
- Si le modèle retenu ne bat pas U au test (borne haute du Δ ≥ 0), le pronostic et la simulation sont publiés avec cet avertissement en tête.

## Pronostic du Qatar avant les qualifs
Modèle retenu, ajusté sur toutes les courses jusqu'à Las Vegas 2026. Plateau : les 22 pilotes de Las Vegas, chacun dans son écurie (aucun remplacement connu au 23/11). 20 000 tirages. Noté après la course avec les mêmes scores que `pronostic.py noter`, à côté du pronostic P2 d'après les qualifs.

## Fin de saison (Monte Carlo)
- 20 000 saisons simulées ; chaque course est un tirage du modèle retenu (ordre complet d'arrivée).
- Points : 25, 18, 15, 12, 10, 8, 6, 4, 2, 1 (pas de point du meilleur tour depuis 2025). Constructeurs : somme des deux voitures.
- Départ : classements officiels de F1DB après Las Vegas.
- Égalité de points : départage aux résultats des Grands Prix de la saison (nombre de victoires, puis de 2es places, etc.), puis au hasard.
- **Simplification** : les formes ne bougent pas entre Qatar et Abou Dabi (pas de qualif simulée pour les recalculer), et les deux courses sont indépendantes sachant les forces. Les probabilités de fin de saison sont donc un peu trop resserrées si la forme réelle d'une écurie change.
- Rapporté : probabilité de chaque place finale pour les pilotes et écuries encore en lutte (au moins 1 % d'une place différente de leur place actuelle), points moyens.

## Amendements
(aucun)
