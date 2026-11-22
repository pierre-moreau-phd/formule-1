# Résultat de course depuis la grille — fiche pré-enregistrée

Écrite le 22/11/2026, **avant tout calcul de métrique**. Seule la structure des données a été regardée (effectifs par saison, 46 DNS, 18 DSQ, 146 départs des stands, 15 grilles vides). Aucun des seuils ci-dessous ne bouge après résultats ; tout changement passe par un amendement daté, en fin de fiche.

## Question
La grille connue, peut-on prédire l'ordre d'arrivée mieux que « arrivée = grille » ? Le modèle retenu sert ensuite aux pronostics du Qatar (29/11) et d'Abou Dabi (06/12) : probabilités de victoire, de podium et de points.

## Données
- F1DB, `race_data` de type `RACE_RESULT`, Grands Prix 2014–2026 (ère turbo-hybride), sprints exclus.
- Grille : `race_grid_position_number` ; départ des stands (`PL`) = rangé derrière toutes les voitures parties de la grille, dans l'ordre des qualifs.
- Exclus : pilotes non partants (`DNS`, ou grille vide). Effectif rapporté.
- Cible : rang dans `position_display_order` parmi les partants (abandons, DSQ et non classés compris, à leur place officielle).
- Unité de groupe : la course.

## Variantes
| Nom | Prédiction | Ajusté sur |
|---|---|---|
| R0 « grille » | ordre prédit = grille | rien (référence honnête) |
| R1 « grille probabilisée » | Plackett–Luce, log-force = a·log(grille) | `D_opt` |
| R2 « grille + forme » | Plackett–Luce, log-force = a·log(grille) + b·forme équipe + c·forme pilote | `D_opt`, K choisi sur `D_sel` |

- R1 donne le même ordre que R0 (fonction monotone de la grille) : il ne sert qu'aux probabilités.
- Forme équipe : place moyenne d'arrivée de l'écurie sur ses K dernières courses (toutes saisons, abandons exclus). Forme pilote : places gagnées en moyenne (grille − arrivée) sur ses K dernières courses terminées. Calculées seulement avec les courses antérieures (aucune fuite). Valeur manquante (débutant, nouvelle écurie) → moyenne du `D_opt`.
- K ∈ {3, 5, 10}, choisi sur `D_sel` à la métrique primaire.
- Ordre prédit de R2 : tri par log-force décroissante.

## Découpage par saison
| Bloc | Saisons | Rôle |
|---|---|---|
| `D_opt` | 2014–2023 | ajustement de a, b, c |
| `D_sel` | 2024 | choix de K |
| test gelé | 2025–2026 | touché une fois ; paramètres réajustés sur 2014–2024 à K figé, puis gelés |

Disjonction vérifiée par assertion sur les identifiants de course.

## Règle de décision
- Métrique primaire : ρ de Spearman moyen par course entre l'ordre prédit et l'ordre d'arrivée.
- **R2 est RETENUE si la borne basse de l'IC à 95 % du Δρ apparié (R2 − R0), bootstrap de 10 000 tirages par course sur le test, est > 0. ÉCARTÉE sinon**, et les pronostics se font alors avec R1.
- 2026 seule (nouveau règlement) est rapportée à part, sans décision séparée.
- On ne choisira pas après coup la métrique sur laquelle annoncer un gain.

## Rapporté pour décrire le profil (jamais pour désigner un gagnant)
- ρ sur les seuls arrivants ; ρ de R0 contre le témoin non informatif (ordre au hasard, ρ attendu = 0).
- Probabilités, R2 contre R1 : log-loss du vainqueur, Brier du podium, calibration de P(podium) et P(points) par tranche.
- Optimisme de sélection : Δρ atteint sur `D_sel` au K retenu contre Δρ réalisé sur le test.
- Plancher de bruit : modèles déterministes, sans graine ; l'incertitude est portée par l'IC bootstrap par course.

## Pronostics
Après les qualifs : grille d'OpenF1 (pénalités appliquées), modèle retenu réajusté sur 2014 → dernière course, 20 000 tirages Plackett–Luce. Pronostic écrit avant la course, noté après (ρ, vainqueur, podium).

## Verdict — tour 1 (22/11/2026)
Run unique (`uv run python analyses/pred-grille/src/banc.py`), chiffres dans `results/`. 5 521 lignes 2014–2026, 49 non-partants exclus ; `D_opt` 204 courses, `D_sel` 24, test 45 (24 en 2025, 21 en 2026, 929 lignes).

- K = 5, choisi sur 2024 (Δρ : +0,004 à K = 3, +0,006 à K = 5, +0,005 à K = 10).
- **R2 RETENUE.** Δρ (R2 − R0) = +0,027, IC à 95 % [+0,001 ; +0,056] sur 45 courses ; ρ moyen 0,678 contre 0,651. La borne basse dépasse à peine 0 : le gain est réel mais faible.
- Le gain vient de 2026 : +0,055 [+0,016 ; +0,103] ; 2025 : +0,002 [−0,029 ; +0,034]. Rapporté sans décision séparée.
- Optimisme de sélection : +0,006 sur `D_sel` contre +0,027 sur le test. Le choix de K n'a pas fabriqué le gain.
- Poids standardisés : grille −0,46, forme équipe −0,30, forme pilote −0,03. Le gain vient de la forme de l'équipe, presque rien de celle du pilote.
- **Les probabilités ne sont pas utilisables**, ni pour R1 ni pour R2 : elles sont beaucoup trop plates en tête. R1 donne 23 % de victoire au poleman, alors que la pole a gagné 53 % des courses de 2014–2023 et 69 % de celles de 2025–2026 (diagnostic calculé après le run). Calibration sur le test : un P(podium) annoncé entre 0,3 et 0,5 s'est réalisé 71 % (R1) et 76 % (R2) du temps ; entre 0,05 et 0,15, 1 à 2 %. R2 est même pire que R1 au log-loss du vainqueur : +0,114 [+0,048 ; +0,175]. Cause probable : un seul coefficient de grille règle tout l'ordre, de la lutte pour la victoire au fond du peloton, où dominent abandons et accrochages.
- Conséquence : l'ordre prédit par R2 est utilisable, pas ses pourcentages. Un tour 2 sur les probabilités est nécessaire avant le pronostic du Qatar. Le test y a déjà servi à repérer le défaut : il ne pourra que confirmer, pas découvrir.
