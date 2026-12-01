# Résultat de course depuis la grille — fiche pré-enregistrée

> **En bref** (ajouté le 23/11/2026, après les trois tours ; complété le 01/12 après le tour 4) : le modèle des pronostics est P2, un Plackett–Luce par étape sur la grille et la forme d'équipe. L'ordre prédit ne bat la grille que de justesse ; les probabilités sont nettement meilleures que la grille seule, mais la chance du poleman est sous-estimée en 2025–2026. Détail dans les verdicts des tours 1 à 3 ci-dessous ; résultats affichés dans l'onglet Pronostics de la [page de suivi](https://claude.ai/artifact/PuijZvtwZo7kjZPRcAbrgh).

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
- **R2 RETENUE, de justesse et sans robustesse.** Δρ (R2 − R0) = +0,027, IC bootstrap à 95 % [+0,001 ; +0,056] sur 45 courses ; ρ moyen 0,678 contre 0,651. C'est l'issue que donne la règle. Mais le résultat bascule dès qu'on change une condition (vérifié après la relecture du 22/11, à titre descriptif) :
  - IC de Student [−0,002 ; +0,055], p = 0,068 ; permutation de signe p = 0,063 ; R2 bat R0 sur 26 courses sur 45 ;
  - K = 3 : borne basse −0,006 ; K = 10 : −0,002 (K = 5 a bien été choisi sur 2024, sans voir le test) ;
  - sans São Paulo 2026 (Δ = +0,41 à elle seule) : +0,018 [−0,004 ; +0,041].
  
  Lecture correcte : gain détecté de justesse, à confirmer, et non « gain réel ».
- Par saison : 2026 +0,055 [+0,016 ; +0,103], 2025 +0,002 [−0,029 ; +0,034]. Lecture de sous-groupe faite après coup : le gain se concentre sur quelques courses où des voitures de tête partent loin (São Paulo 2026, Las Vegas 2025, Monza 2026), plutôt qu'il ne « vient de 2026 ».
- Optimisme de sélection : +0,006 sur `D_sel` contre +0,027 sur le test. Le choix de K n'a pas fabriqué le gain.
- Poids standardisés : grille −0,46, forme équipe −0,30, forme pilote −0,03. Le gain vient de la forme de l'équipe, presque rien de celle du pilote.
- **Les probabilités ne sont pas utilisables**, ni pour R1 ni pour R2 : elles sont beaucoup trop plates en tête. R1 donne 23 % de victoire au poleman, alors que la pole a gagné 53 % des courses de 2014–2023 et 69 % de celles de 2025–2026 (diagnostic calculé après le run). Calibration sur le test : un P(podium) annoncé entre 0,3 et 0,5 s'est réalisé 71 % (R1) et 76 % (R2) du temps ; entre 0,05 et 0,15, 1 à 2 %. R2 est même pire que R1 au log-loss du vainqueur : +0,114 [+0,048 ; +0,175]. Cause, établie par la relecture : un seul coefficient de grille règle tout l'ordre, et c'est l'ordre du milieu de peloton qui l'aplatit. Ajusté sur la seule désignation du vainqueur, le modèle donne 60 % au poleman ; sur tout l'ordre, 23 % ; sur les seuls pilotes classés, encore 25 %. Les abandons n'y sont donc pas pour grand-chose (corrige la première version du verdict). S'y ajoute un changement d'époque : la pole a gagné 53 % des courses de 2014–2024, et 69 % de celles de 2025–2026.
- Conséquence : l'ordre prédit par R2 est utilisable, pas ses pourcentages. Un tour 2 sur les probabilités est nécessaire avant le pronostic du Qatar. Le test y a déjà servi à repérer le défaut : il ne pourra que confirmer, pas découvrir.

## Amendement 1 — tour 2 : les probabilités (22/11/2026)
Écrit après le tour 1 et sa relecture, avant tout calcul du tour 2. Déjà vu au moment de l'écrire : la calibration de R1 et R2 sur le test 2025–2026, le taux de victoire depuis la pole par période (test compris), et les P(victoire du poleman) d'un Plackett–Luce ajusté sur les premières étapes seulement (relecture, ajustement 2014–2024). Rien n'a été calculé sur les saisons de sélection ci-dessous pour les probabilités.

**Ce qui est tranché.** Les pourcentages des pronostics viennent du modèle retenu par ce tour, l'ordre affiché aussi (rang moyen simulé). R2 n'est plus utilisé pour les pronostics : son gain d'ordre n'est pas robuste et ses probabilités sont pires que celles de R1.

**Corrections de données** (toutes les variantes du tour 2, R1 compris) : départs des stands départagés par le numéro de voiture et non plus par l'ordre de la requête ; forme d'équipe suivie par filiation (Lotus → Renault → Alpine ; Sauber → Alfa Romeo → Kick Sauber → Audi ; Toro Rosso → AlphaTauri → RB → Racing Bulls ; Force India → Racing Point → Aston Martin ; Marussia → Manor). Forme pilote abandonnée (poids nul, et elle mesure surtout la place de départ habituelle).

**Variantes.**
| Nom | log-force à l'étape k (k = place attribuée) |
|---|---|
| R1 (référence) | a·log(grille), le même coefficient à toutes les étapes |
| P1 « par étape, grille » | a_g(k)·log(grille), groupes d'étapes {1}, {2}, {3}, {4–10}, {11 et au-delà} |
| P2 « par étape, grille + équipe » | a_g(k)·log(grille) + b_g(k)·forme équipe (K = 5, repris du tour 1), mêmes groupes |

**Sélection en origine glissante, dans 2014–2024 seulement.** Ajusté sur 2014–2021, noté sur 2022 ; 2014–2022 → 2023 ; 2014–2023 → 2024. Les 68 courses notées sont regroupées.

**Métrique primaire.** Score de Brier moyen de trois événements (victoire, podium, points), sur tous les partants, moyenné par course. Plus bas = mieux. P(victoire) exacte ; P(podium) et P(points) par 4 000 tirages à graine fixe (bruit ≈ 0,005 sur une probabilité).

**Règle de décision** (Δ apparié par course, bootstrap de 10 000 tirages, IC à 95 %, sur les 68 courses) :
- P1 est RETENUE si la borne haute de l'IC du Δ (P1 − R1) est < 0. Sinon, les pronostics ne donnent que l'ordre (R1 = la grille), sans pourcentages.
- P2 remplace P1 seulement si la borne haute de l'IC du Δ (P2 − P1) est < 0. Sinon, c'est la plus simple qui reste.
- On ne choisira pas après coup la métrique sur laquelle annoncer un gain.

**Rapporté sans décider.** Les trois Brier séparés, le log-loss du vainqueur, la calibration par tranche ; puis, réajusté sur 2014–2024, le test 2025–2026, déjà consommé pour les probabilités : il confirme ou infirme, sans rien découvrir. Optimisme : Δ en origine glissante contre Δ sur le test. Limite connue, non traitée : un modèle ajusté avant 2025 sous-estimera la domination du poleman de 2025–2026 (69 %).

**Ordre des opérations.** Fiche et code committés avant tout run ; run de sélection, commit ; puis seulement le test. Pronostics du Qatar et d'Abou Dabi écrits avant la course, notés après (n = 2, descriptif).

## Verdict — tour 2 (22/11/2026)
Sélection en origine glissante (68 courses, 2022–2024), committée avant le test (`banc2.py selection`, puis `banc2.py test`) :
- **P1 RETENUE** contre R1 : Δ Brier (3 événements) −0,0074, IC à 95 % [−0,0101 ; −0,0048].
- **P2 remplace P1** : Δ −0,0086 [−0,0127 ; −0,0043]. Selon la règle, **les pronostics se font avec P2**.

Test 2025–2026 (45 courses, déjà consommé pour les probabilités : il confirme ou infirme, sans rien découvrir) :
- Contre R1, le gain est confirmé : P1 −0,011 [−0,014 ; −0,008], P2 −0,011 [−0,016 ; −0,007].
- **P2 contre P1 n'est pas confirmé** : −0,0004 [−0,005 ; +0,005]. P2 est même un peu moins bon que P1 sur la victoire seule : +0,004 [+0,000 ; +0,009]. Optimisme de sélection : −0,0086 en sélection, −0,0004 au test. Le gain apporté par la forme d'équipe ne s'est pas transféré.
- P(victoire) moyenne donnée au poleman : R1 23 %, P1 60 %, P2 46 %, contre 69 % de victoires réelles. Tous les modèles restent trop prudents sur la pole, comme annoncé.
- Calibration de P2 sur le test : correcte pour le podium et les points (un podium annoncé entre 0,3 et 0,5 s'est réalisé 40 % du temps, entre 0,5 et 0,7, 64 %) ; plus lâche pour la victoire (annoncée entre 0,3 et 0,5, réalisée 56 % du temps, sur 25 pilotes).
- Conséquence : P2 fait les pronostics, comme le veut la règle. P1 est enregistré à côté en témoin et noté lui aussi. Le choix entre les deux reste ouvert, puisque le test ne les sépare pas.

Répétition à blanc sur Las Vegas 2026 (déjà courue, ce n'est pas un pronostic) : la chaîne OpenF1 → F1DB → modèle → note fonctionne. OpenF1 laisse à sa place de grille un pilote parti des stands (Lawson) : il faut le passer à la main.

## Amendement 2 — tour 3 : la pole (22/11/2026)
Demande de Pierre : améliorer la prédiction de la pole. Écrit avant tout calcul du tour 3. Déjà vu au moment de l'écrire : tout ce que publient les tours 1 et 2, dont la P(victoire) moyenne du poleman sur le test (P2 46 %, P1 60 %, réel 69 %) et la part de victoires depuis la pole par période (53 % en 2014–2023, 46 % en 2024, 69 % en 2025–2026). Des temps de qualif, seuls les effectifs par saison ont été regardés : moins de 2 % de lignes sans temps.

**Deux causes possibles.** La grille ne dit pas de combien le poleman est devant : une pole avec 0,4 s d'avance ne vaut pas une pole à 0,01 s. Et la domination du poleman change d'une époque à l'autre, alors que le modèle pèse 2014 autant que 2024.

**Variantes.** P2, le modèle actuel des pronostics, sert de référence.
| Nom | Ce qui change par rapport à P2 |
|---|---|
| Q1 « + écart en qualif » | variable ajoutée : écart du meilleur temps de qualif du pilote (Q1, Q2 ou Q3) au meilleur temps de la séance, en %, plafonné à 5 % ; sans temps → 5 % ; un coefficient par groupe d'étapes |
| Q2 « + écart, récent d'abord » | Q1, vraisemblance pondérée par saison : poids 0,5^(âge / 3), âge = saison notée − saison de la course (demi-vie de 3 saisons, fixée, non réglée) |

**Sélection en origine glissante 2018–2024** : 7 saisons, chacune notée avec un modèle ajusté sur toutes les saisons d'avant. 2018–2021 n'a jamais servi à noter des probabilités ; 2022–2024 a déjà servi au tour 2, donc l'optimisme de sélection s'y cumule (rapporté).

**Métrique primaire** : Brier de la victoire, sur tous les partants, moyenné par course. **Garde-fou** : le Brier des trois événements (victoire, podium, points) ne doit pas se dégrader.

**Règle** (Δ apparié par course, bootstrap de 10 000 tirages, IC à 95 %) :
- Q1 est RETENUE contre P2 si la borne haute de l'IC du Δ Brier de la victoire est < 0 et si le Δ moyen du Brier des trois événements est ≤ 0. Sinon, P2 reste le modèle des pronostics.
- Si Q1 est retenue, Q2 la remplace aux mêmes conditions, jugées contre Q1. Si Q1 est écartée, Q2 est seulement rapporté.
- On ne choisira pas après coup la métrique sur laquelle annoncer un gain.

**Rapporté sans décider** : P(victoire) moyenne du poleman contre la part réelle de victoires depuis la pole, par saison ; log-loss du vainqueur ; 2018–2021 seul ; test 2025–2026, déjà consommé, en confirmation.

**Ordre des opérations** : fiche, puis code, committés ; run de sélection, commit ; puis le test.

## Verdict — tour 3 (22/11/2026)
Sélection en origine glissante sur 149 courses (2018–2024), committée avant le test (`banc3.py selection`, puis `banc3.py test`) :
- **Q1 ÉCARTÉE.** Δ Brier de la victoire (Q1 − P2) +0,0001, IC à 95 % [−0,0004 ; +0,0007]. L'écart en qualif n'aide pas à désigner le vainqueur. Il aide un peu pour les points (−0,003 [−0,005 ; −0,001]), et le Brier des trois événements gagne −0,0011 [−0,0020 ; −0,0003]. Mais la règle juge sur la victoire. **P2 reste le modèle des pronostics.**
- Q2, rapporté seulement : rien de plus que Q1 (Δ victoire +0,0000 [−0,0002 ; +0,0002]).
- Test 2025–2026, en confirmation : même lecture. Victoire Q1 − P2 −0,0002 [−0,0007 ; +0,0003].

**Ce que le tour apprend sur la pole.** Sur 2018–2024, P2 n'est pas trop prudent : il donne en moyenne 54 % de victoire au poleman, qui a gagné 50 % des courses (de 38 % en 2019 à 64 % en 2023). Le défaut ne concerne que 2025–2026 : 44 à 48 % annoncés, 67 % puis 71 % réalisés.

Contrôle descriptif, non pré-enregistré (`glissant_descriptif.py`) : réajusté avant chaque course, comme pour un vrai pronostic, P2 annonce 46 % en 2025 et 52 % en 2026. Avec la pondération récente, 48 % et 56 %. L'écart se réduit sans se fermer.

**Lecture.** Rien, dans la grille, la forme d'équipe ou l'écart en qualif, n'explique la conversion des poles de 2025–2026. Soit le règlement rend les dépassements plus durs, soit c'est une série (31 victoires sur 45, p ≈ 0,02 si la vraie part était de 53 %). Corriger ce point demande des données que le banc n'a pas encore vues : la saison 2027. Le tour ne recale pas le modèle sur 2025–2026, faute de pouvoir vérifier le résultat sur plus de deux courses. Pour le Qatar et Abou Dabi, il faut lire la chance donnée au poleman comme probablement sous-estimée.

## Amendement 3 — tour 4 : le rythme connu avant la course (30/11/2026)
Demande de Pierre (30/11) : améliorer le modèle avec plus de données. Écrit avant tout calcul du tour 4. Déjà vu au moment de l'écrire : tout ce que publient les tours 1 à 3 et `pred-saison`, et les deux pronostics du Qatar 2026, notés (P2 après les qualifs, écrit après la course : Brier3 0,055 ; S1 avant les qualifs : 0,064). Des essais libres, seule la structure a été regardée : nombre de séances archivées par saison (EL2 : 16 en 2023, 18 en 2024 ; 6 week-ends sprint par saison) et une séance (EL2 de Suzuka 2024 : pluie, 17 relais en intermédiaires sur 30). Des sprints, seul le nombre par saison (3, 3, puis 6 par an depuis 2023). Aucun rythme n'a été calculé ; aucun sprint n'a été rapproché d'un résultat de course.

**Idée.** La grille dit qui va vite sur un tour. Elle ne dit pas qui va vite sur un relais de course. Deux mesures existent avant le départ : les longs relais des essais libres, et le résultat du sprint quand il y en a un.

**Nouvelles variables** (calculées seulement avec des séances du même week-end, antérieures à la course : aucune fuite).
- **Rythme des essais** (archive OpenF1, 2023 → ; jamais avant). Séance : EL2 ; EL1 les week-ends sprint (seule séance d'essais). Tours gardés : les filtres 2, 3, 5 et 6 de `degradation-pneus` (chrono et gomme sèche connus, hors tours de sortie et d'entrée des stands, ≤ 107 % de la médiane du pilote, relais d'au moins 5 tours gardés) ; filtre 4 réduit aux drapeaux rouges (pas de voiture de sécurité en essais) : les deux tours qui suivent un drapeau rouge sont ôtés. Les tours en intermédiaires ou pluie sont ignorés ; la séance n'est pas exclue pour autant. Ajustement par séance, régression de Huber : temps = α_pilote + δ_gomme + γ_gomme·âge du pneu + β·numéro du tour. Une gomme n'est estimée que si au moins 3 pilotes y ont un relais gardé. Si le plan est de rang incomplet, la gomme qui a le moins de tours est ôtée, puis la séance est laissée de côté si le rang reste incomplet. Rythme du pilote = 100 × (α_pilote − médiane des α) / médiane des tours gardés, en % (négatif = plus rapide). Pilote sans relais gardé : manquant. Séance où moins de 10 pilotes ont un rythme : manquant pour tous.
- **Sprint** (F1DB, `SPRINT_RACE_RESULT`, 2021 →) : log de la place au classement du sprint (`position_display_order`, abandons compris). Week-end sans sprint : manquant. *(Erratum du 30/11, voir l'amendement 5 : le code ne prend les sprints qu'à partir de 2023.)*
- **Valeur manquante** : remplacée par la moyenne d'ajustement, donc sans effet sur la prédiction. *(Corrigé le 30/11, voir l'amendement 5 : ce n'est vrai que si toute la course est manquante.)* Le coefficient d'une nouvelle variable n'est appris que sur les courses où elle existe ; ceux de P2 continuent d'apprendre sur toutes les courses depuis 2014.
- **Un seul coefficient par nouvelle variable**, commun à toutes les étapes (moins de paramètres, peu de courses pour les apprendre). La grille et la forme d'équipe gardent leurs coefficients par groupe d'étapes, comme dans P2.

**Variantes.** P2, le modèle des pronostics, est la référence, ajustée dans le même code et sur les mêmes courses.
| Nom | Ce qui change par rapport à P2 | Rôle |
|---|---|---|
| T « rythme connu » | + rythme des essais + sprint | jugée |
| T_r | + rythme des essais seulement | rapportée |
| T_s | + sprint seulement | rapportée |

**Blocs.**
| Bloc | Courses | Rôle |
|---|---|---|
| `D_opt` | 2014–2023 | ajustement (rythme : 2023 seulement ; sprint : 2021–2023, en fait 2023 seulement, voir l'amendement 5) |
| `D_sel` | 2024, 24 courses | décision |
| contrôle | 2025–2026 jusqu'au Qatar | déjà consommé par les tours 2 et 3 : confirme ou infirme, ne décide rien. Réajusté avant chaque saison (2014–2024 → 2025 ; 2014–2025 → 2026) |
| test gelé | Abou Dabi 2026, puis toute la saison 2027 | prospectif : pronostics écrits après les qualifs, avant la course |

Disjonction vérifiée par assertion sur les identifiants de course.

**Métrique primaire** : Brier des trois événements (victoire, podium, points), sur tous les partants, moyenné par course, celui qui note les pronostics. **Garde-fou** : le Δ moyen du Brier de la victoire ne doit pas être > 0. Probabilités : P(victoire) exacte ; P(podium) et P(points) par 20 000 tirages à graine fixe.

**Règle de sélection** (Δ apparié par course T − P2, bootstrap de 10 000 tirages, IC à 95 %, sur `D_sel`) :
- **T est RETENUE si la borne haute de l'IC du Δ Brier3 est < 0 et si le garde-fou tient.** Elle fait alors les pronostics à partir d'Abou Dabi, P2 restant noté à côté. **Sinon, P2 reste le modèle des pronostics.**
- T_r et T_s sont rapportées, jamais retenues par ce tour.
- On ne choisira pas après coup la métrique sur laquelle annoncer un gain.

**Puissance, écrite avant.** Au tour 2, sur 68 courses, l'IC du Δ P1 − R1 avait une demi-largeur de 0,0027. Sur 24 courses, il faut s'attendre à environ 0,0045 : seul un gain d'au moins 0,005 environ peut se voir. Un verdict « écartée » voudra donc dire « pas de gain de cette taille », pas « aucun gain ».

**Plancher de bruit** : P2 rejoué en ne changeant que la graine des tirages, Δ rapporté sur `D_sel`. Tout Δ T − P2 de cet ordre n'est pas un résultat. **Témoin non informatif** : Brier3 d'un tirage uniforme parmi les partants (f(1 − f) par événement, f = part des pilotes concernés), rapporté.

**Test gelé, prospectif.** À partir d'Abou Dabi 2026, chaque pronostic écrit T et P2 côte à côte (P1 toujours en témoin). À la fin de la saison 2027, sur toutes ces courses : T fait les pronostics de 2028 si la borne haute de l'IC du Δ Brier3 (T − P2) est < 0, garde-fou compris ; sinon P2. **Ce verdict prospectif fait foi, quelle que soit l'issue de la sélection.** Entre-temps, les notes course par course sont descriptives.

**Rapporté sans décider** : les trois Brier séparés ; le log-loss du vainqueur ; la P(victoire) moyenne du poleman contre la part réelle ; les coefficients des nouvelles variables ; le Δ sur les week-ends sprint et sans sprint séparément ; la couverture (pilotes et courses avec un rythme, par saison) ; l'optimisme de sélection (Δ sur `D_sel` contre Δ au contrôle).

**Ordre des opérations** : fiche, puis code (`banc4.py`, `rythme.py`), committés avant tout run ; relecture de la fiche par Pierre ; run de sélection, commit ; contrôle 2025–2026 ; relecture par `relecteur-methodo` ; puis le premier pronostic double, Abou Dabi.

## Amendement 4 — tour 4, avant le run : un rythme calculable (30/11/2026)
Écrit après l'essai du code sur 2023, avant tout calcul de métrique et avant d'avoir construit les variables de 2024 et après. Déjà vu au moment de l'écrire : pour chaque séance d'essais de 2023, les tours gardés, les pilotes et les gommes ; seules 8 courses sur 22 avaient un rythme. Un ajustement d'essai de T sur 2021–2023 (pour vérifier le code ; aucune course de 2024 ni d'après) a donné un coefficient de −0,151 au rythme (le plus rapide est favorisé) et de +0,005 au sprint. Aucune métrique n'a été calculée.

**Problème.** En essais, la plupart des pilotes ne font qu'un long relais. Dans un relais, l'âge du pneu et le numéro du tour avancent ensemble : l'usure (γ) et l'évolution du carburant et de la piste (β) ne se séparent pas, et le plan est de rang incomplet dans 13 séances sur 22 (2 autres n'ont aucune gomme utilisable). De même, quand chaque pilote ne roule que sur une gomme, l'écart entre gommes (δ) se confond avec l'écart entre pilotes.

**Ce qui change** (variable rythme seulement ; tout le reste de l'amendement 3 tient) :
- Le terme β·numéro du tour est retiré : temps = α_pilote + δ_gomme + γ_gomme·âge du pneu. γ devient la pente nette d'un relais (usure moins gain de carburant), ce qui suffit à comparer des relais entre eux.
- Si le plan reste de rang incomplet : seule la gomme où le plus de pilotes ont un relais gardé est utilisée (temps = α_pilote + γ·âge), à égalité celle qui a le plus de tours ; les pilotes sans relais sur cette gomme sont manquants. Cette règle remplace « ôter la gomme qui a le moins de tours ».
- Inchangé : au moins 3 pilotes par gomme, au moins 10 pilotes avec un rythme par séance, sinon manquant pour tous.

## Amendement 5 — erratum du tour 4 : le sprint et les manquants (30/11/2026)
Écrit **après** la sélection et le contrôle, sur la relecture de `relecteur-methodo`. Il ne change pas le verdict du tour 4 ; il fixe ce que fait le test prospectif.

**Le sprint n'est pris qu'à partir de 2023.** L'amendement 3 annonçait 2021 → ; le code (`rythme.py`) ne parcourt que les week-ends archivés d'OpenF1, donc 2023 →. Le coefficient du sprint retenu à la sélection repose sur les 6 sprints de 2023. Cette définition est **gardée** pour le test prospectif, pour une raison de structure : en 2021–2022, le sprint fixait la grille du Grand Prix (Spearman médian entre la place au sprint et la grille : 0,97 en 2021, 0,96 en 2022, contre 0,68 depuis 2023) ; il n'y apportait rien de plus que la grille. Contrôle de sensibilité, descriptif et après coup : avec 2021–2022 ajoutés, T − P2 en 2024 vaut −0,0002 [−0,0013 ; +0,0009], le coefficient du sprint passe à +0,18 ; la décision ne change pas.

**Les manquants ne sont pas sans effet.** Remplacer un manquant par la moyenne n'est neutre que si toute la course est manquante. Dans une course partiellement couverte, un pilote sans rythme est placé au rythme moyen, ce qui déplace les probabilités relatives ; et les manquants ne sont sans doute pas dus au hasard (le repli sur une seule gomme écarte les pilotes qui roulaient sur une autre). L'effet est faible vu la taille du coefficient ; la règle reste appliquée telle quelle.

**Test prospectif.** Pour une course à venir, `pronostic.py` lit la place au sprint dans OpenF1, les non-classés étant rangés par tours parcourus ; l'ajustement utilise `position_display_order` de F1DB. À comparer au premier week-end sprint de 2027.

## Verdict — tour 4 (30/11/2026)
Variables construites sur 2023–2026 (`banc4.py variables`) : un rythme pour 13 courses sur 22 en 2023, 20 sur 24 en 2024, 20 sur 24 en 2025, 19 sur 22 en 2026 (46 %, 62 %, 69 % et 60 % des pilotes) ; 6 sprints par saison. Sélection committée avant le contrôle (`banc4.py selection`, puis `banc4.py controle`).

Sélection, 2024 (24 courses ; P2 et T ajustés sur 2014–2023) :
- **T ÉCARTÉE.** Δ Brier3 (T − P2) −0,0002, IC à 95 % [−0,0007 ; +0,0003]. Le garde-fou tient (victoire −0,0004 [−0,0009 ; −0,0000]), mais la règle juge sur le Brier3. **P2 reste le modèle des pronostics.**
- Plancher de bruit (P2, seule la graine change) : 0,0000 [−0,0001 ; +0,0002]. Tirage au hasard : 0,142, contre 0,082 pour P2.
- Largeur de l'IC : demi-largeur 0,0005, contre 0,0045 annoncés. Le banc n'est pas plus puissant que prévu : T s'écarte à peine de P2 (coefficient du rythme −0,074, contre environ −1 pour la grille), et le bootstrap tient les coefficients fixés. La borne de 0,0007 vaut pour ce T-là sur ces 24 courses, pas pour ce que vaudrait le rythme des essais en général.
- Poleman, P(victoire) moyenne : P2 0,542, T 0,537, pour une part réelle de 0,458 en 2024.
- Coefficients (variables centrées réduites, ajustés sur 2014–2023) : rythme −0,074, dans le sens attendu (plus rapide en essais, mieux classé) ; sprint +0,037, sens contraire : à grille connue, le sprint n'ajoute rien.
- T_r et T_s, rapportés : rythme seul −0,0001 [−0,0005 ; +0,0002] ; sprint seul 0,0000 [−0,0001 ; +0,0002].

Contrôle 2025–2026 (46 courses, déjà consommé ; réajusté avant chaque saison) : il va dans l'autre sens (le −0,0002 de 2024 était dans le bruit).
- T − P2 : +0,0006 [+0,0001 ; +0,0012], T est un peu moins bon. Surtout les week-ends sprint, où le rythme vient de l'EL1 : +0,0017 [+0,0002 ; +0,0035] sur 12 courses ; sans sprint, +0,0002 [−0,0002 ; +0,0006] sur 34. 2026 seule : +0,0010 [+0,0001 ; +0,0021]. La décomposition désigne le rythme plutôt que le sprint (T_r +0,0016 [+0,0003 ; +0,0035], T_s +0,0002 [−0,0001 ; +0,0004] les week-ends sprint), mais 12 courses ne suffisent pas à l'établir : hypothèse.
- Coefficients réajustés : rythme −0,044 (2014–2024 comme 2014–2025), plus faible encore qu'à la sélection ; sprint +0,032 puis −0,002.
- Optimisme de sélection : −0,0002 en sélection, +0,0006 au contrôle.

**Lecture.** Ce rythme des essais, tel que mesuré ici, n'améliore pas P2 en 2024 et le dégrade un peu en 2025–2026, surtout quand il vient de l'EL1. Le banc ne sépare pas trois explications : une information déjà contenue dans la grille (le rythme est corrélé à la grille, Spearman médian 0,47 par course sur 72 courses de 2023–2026, et à l'arrivée, 0,37), une mesure trop bruitée (charges d'essence inconnues, 46 à 69 % des pilotes couverts, souvent une seule gomme), ou un coefficient mal estimé (appris sur 13 courses de 2023 à la sélection). Il ne dit pas si un rythme mieux mesuré aiderait. Le sprint n'apporte rien une fois la grille du Grand Prix connue.

Relu par `relecteur-methodo` (« réserves ») : décision reproduite à l'identique, chiffres exacts ; écart non déclaré sur le sprint (amendement 5), lecture et phrase sur la puissance corrigées ci-dessus. Les règles ont été validées par Pierre le 30/11, dans la conversation, avant le run de sélection.

**Suite, prévue par l'amendement 3.** Le test prospectif continue : à partir d'Abou Dabi 2026, T est écrit à côté de P2 dans chaque pronostic, et la fin de la saison 2027 tranche pour 2028.

> Tour 4 (30/11) : le rythme des essais libres et la place au sprint n'améliorent pas P2 (écartés, voir le verdict du tour 4) ; ce modèle, T, est écrit à côté de P2 dans chaque pronostic d'Abou Dabi 2026 à la fin de 2027, pour un verdict sur des courses neuves.

## Faire un pronostic
1. Après les qualifs, et une fois les pénalités connues : `uv run python analyses/pred-grille/src/pronostic.py ecrire <race_id F1DB> <session_key des qualifs OpenF1> [ACR,…]`. ACR = pilotes annoncés au départ des stands. Qatar : `1171 11424` ; Abou Dabi : `1172` et la session des qualifs, à lire dans `f1.openf1("sessions", year=2026)`. Le fichier va dans `pronostics/` ; le committer avant le départ. Le CSV contient trois modèles : P2 (celui de la page), P1 (témoin) et T (test prospectif du tour 4 : rythme d'EL2, ou d'EL1 les week-ends sprint, et place au sprint, lus dans OpenF1).
2. Après la course : `f1.f1db(maj=True)`, puis `pronostic.py noter pronostics/<fichier>.csv` (note P2, P1 et T). Relancer aussi l'archive OpenF1 (`f1.archiver_openf1()`).
3. Page de suivi : chaque étape écrit aussi `pronostics/<fichier>.page.json`. Le pousser dans la collection `pronostics` de la page (ArtifactData `set`, `file_path`, identifiant = nom du fichier sans extension), après l'écriture puis après la note.
4. Qatar 2026 (fait le 30/11) : le pronostic d'avant les qualifs est noté aussi, voir `analyses/pred-saison/README.md`. Celui d'après les qualifs a été écrit le 30/11, après la course, sans rien de la course : rétrospectif, il ne compte pas comme un pronostic à l'aveugle.
