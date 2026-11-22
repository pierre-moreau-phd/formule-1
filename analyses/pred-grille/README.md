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

## Verdict
*(à compléter après le run)*
