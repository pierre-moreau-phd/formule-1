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

## Mode d'emploi
Depuis la racine du dépôt, `uv run python analyses/pred-saison/src/saison.py <action>` :
- `selection`, `test` : déjà faits (décision dans `results/selection.json`), à ne pas relancer pour décider.
- `qatar` : pronostic sans la grille → `pronostics/2026-11-29-qatar-avant-qualifs.csv` et `.page.json`. Committé le 23/11 ; à ne pas réécrire.
- `saison` : fin de saison, version de la fiche ; `tau` puis `saison_a1` : amendement A1 (sans choc et choc calibré, `results/fin_saison_*_a1_*.csv`).
- `abou_dabi` (01/12) : même pronostic sans la grille pour Abou Dabi, modèle S1 réajusté jusqu'au Qatar → `pronostics/2026-12-06-abu-dhabi-avant-qualifs.csv` et `.page.json`. Committé avant les essais ; à ne pas réécrire.
- `saison_abou_dabi` (01/12) : fin de saison après le Qatar, une course simulée, même méthode que l'amendement A1 → `results/fin_saison_*_apres_qatar_*.csv`.
- **Après la course du Qatar** : `f1.f1db(maj=True)`, puis `saison.py noter analyses/pred-saison/pronostics/2026-11-29-qatar-avant-qualifs.csv` (vainqueur, ρ, Brier). La commande ajoute arrivées et note au `.page.json`, à pousser dans la collection `pronostics` de la page de suivi (ArtifactData `set`, `file_path`, identifiant `2026-11-29-qatar-avant-qualifs`). Le comparer au pronostic P2 d'après les qualifs, sans conclure sur une course.

## Verdict (23/11/2026, relu par `relecteur-methodo` : réserves sur la lecture, aucun chiffre faux, aucune fuite)
**Sélection.** S1 retenue : ΔBrier3 (S1 − S0) −0,005 [−0,007 ; −0,003] sur 68 courses (2022–2024).

**Test 2025–2026** (45 courses). S1 bat nettement le hasard au Brier3 (−0,040 [−0,048 ; −0,032]) et fait moins bien que P2, qui connaît la grille (+0,014 [+0,009 ; +0,018]). **Mais pour la victoire seule, S1 ne fait pas mieux qu'un tirage uniforme** (Brier de la victoire −0,004 [−0,008 ; +0,000]) : il est utile pour le podium et les points, pas pour désigner le vainqueur. Calibration de la victoire : juste entre 15 et 30 % (21 % annoncés, 20 % réalisés, 74 cas), trop confiante au-delà de 30 % (41 % annoncés, 24 % réalisés). En 2025–2026, c'est la qualif qui désigne le vainqueur, et la forme ne prédit pas la pole : P2 sous-estime le poleman, S1 surestime son favori.

**Qatar, avant les qualifs** (`pronostics/2026-11-29-qatar-avant-qualifs.csv`, committé le 23/11). Ordres de grandeur, à ±5 points : Antonelli ≈ 1 chance sur 4 de gagner, Russell ≈ 1 sur 6, Norris, Verstappen, Hadjar et Leclerc ≈ 1 sur 9 chacun. Aucune probabilité ne dépasse 25 %, la zone où S1 est bien calibré. La comparaison avec P2 samedi n'apprendra rien sur une seule course : à cumuler avec Abou Dabi puis 2027.

**Qatar, noté le 30/11.** Antonelli gagne (parti 2e), à qui S1 donnait 25 %. S1 : Brier3 0,064, ρ 0,85. P2 d'après les qualifs, écrit après la course sans rien de la course (rétrospectif) : Brier3 0,055, Antonelli à 18 %, Russell en pole à 50 % finit 2e. La grille aide pour le podium (0,045 contre 0,082), pas pour la victoire ici (0,043 contre 0,030). Une seule course : rien à conclure.

**Fin de saison** (20 000 saisons ; fourchette entre la version sans choc et le choc d'écurie τ = 0,8 de l'amendement A1). Antonelli et Mercedes sont champions arithmétiquement.
| Lutte | Probabilités |
|---|---|
| Pilotes, 2e | Verstappen 95–98 % |
| Pilotes, 3e | Russell 38–41 %, Norris 29 %, Hamilton 22–23 %, Leclerc 5–6 % |
| Pilotes, 10e | Gasly 88–91 %, Lindblad 8–10 % |
| Constructeurs, 3e | Red Bull 69–77 %, McLaren 23–31 % |
| Constructeurs, 7e | Haas 52–53 %, Audi 44–45 % |
| Constructeurs, 9e et 10e | Williams 9e 78–84 % ; Aston Martin 10e 79–84 % |

Calibrage du choc : sans lui, la dispersion des points est juste sur une course (D = 0,99) mais trop faible sur deux (D = 1,36, 43 paires) ; τ = 0,8 ramène D à 1,00 sur deux courses, au prix d'une course seule un peu trop dispersée (D = 0,87). La lutte pour la 3e place pilotes bouge peu ; ce sont les quasi-certitudes qui s'élargissent.

**Limites.** Aucun effet de circuit (Lusail, Yas Marina) ; incertitude des coefficients non propagée ; le bas du peloton est trop optimiste (Cadillac : ≈ 6,5 % de points par départ annoncés, 0 point en 42 départs), donc les luttes de la 7e à la 11e place des constructeurs sont les moins fiables. Plateau supposé identique à Las Vegas.

## Mise à jour du 01/12 : Abou Dabi et fin de saison après le Qatar
Application des modèles déjà retenus (S1, amendement A1), sans nouveau choix : formes et modèle réajustés jusqu'au Qatar (274 courses), plateau = les pilotes du Qatar, classements F1DB après le Qatar.

**Abou Dabi, avant les qualifs** (`pronostics/2026-12-06-abu-dhabi-avant-qualifs.csv`, committé le 01/12). Antonelli ≈ 1 chance sur 3 de gagner (32 %), Russell ≈ 1 sur 4 (27 %), Norris 13 %, Hadjar 8 %, Verstappen 7 %, Leclerc 6 %. Les deux sortent de la zone où S1 était bien calibré (jusqu'à 25 %) ; au-delà de 30 %, il a été trop confiant sur 2025–2026 : lire ces deux chiffres comme des plafonds.

**Fin de saison, une course à jouer** (fourchette sans choc / choc d'écurie τ = 0,8 ; sur une seule course, c'est la version sans choc qui était bien dispersée au calibrage, D = 0,99).
| Lutte | Avant le Qatar | Après le Qatar |
|---|---|---|
| Pilotes, 2e | Verstappen 95–98 % | Verstappen, acquis |
| Pilotes, 3e | Russell 38–41 %, Norris 29 %, Hamilton 22–23 % | Russell 72–77 %, Norris 17–20 %, Hamilton 6–8 % |
| Pilotes, 10e | Gasly 88–91 % | Gasly 95–96 % |
| Constructeurs, 3e | Red Bull 69–77 % | Red Bull 51–52 %, McLaren 48–49 % (456 points chacun) |
| Constructeurs, 7e | Haas 52–53 %, Audi 44–45 % | Haas 67–70 %, Audi 30–32 % |
| Constructeurs, 9e et 10e | Williams 78–84 % ; Aston Martin 79–84 % | Williams 91–94 % ; Aston Martin 89–91 % |

Mêmes limites qu'au 23/11 : aucun effet de circuit, incertitude des coefficients non propagée, bas du peloton trop optimiste.

## Amendements
**A1 — 23/11/2026, écrit après les résultats et la relecture (`relecteur-methodo`), qui a déjà chiffré l'effet d'un choc d'écurie (τ = 0,8) : amendement non aveugle.**
- **Sous-dispersion de la fin de saison.** Au test, la dispersion des points est juste sur une course, mais sous-estimée d'environ 30 % sur deux courses consécutives (résidus corrélés d'une course à l'autre). Ajout d'un **choc d'écurie** δ ~ N(0, τ²), tiré une fois par saison simulée et par écurie, ajouté aux log-forces des deux voitures pour les deux courses.
- **Calibrage de τ**, codé et versionné : paires de courses consécutives de 2025–2026, S1 ajusté sur 2014–2024, formes figées à la première course de la paire, 3 000 tirages par paire. D = Σ(points observés − espérance)² / Σ variance simulée, sur les points cumulés des deux courses. τ retenu dans {0 ; 0,2 ; 0,4 ; 0,6 ; 0,8 ; 1,0 ; 1,2}, le plus proche de D = 1. D sur une course rapporté aussi.
- Les deux versions sont publiées (sans choc, choc calibré) et la fin de saison est annoncée **en fourchette** entre les deux.
- **Places en lutte** : la distribution porte sur toutes les places finales (la version de la fiche s'arrêtait à la 10e et ne marquait rien au-delà) ; « en lutte » = au moins 1 % d'une place différente de la place actuelle, quel que soit le rang.
- **Affichage** : probabilités arrondies au point de pourcentage, « < 1 % » en dessous.
- **Pronostic du Qatar inchangé** : une course seule est bien dispersée au test (D ≈ 1). Sa lecture change : voir le verdict.
- `noter` calcule aussi le ρ de l'ordre prédit (rang moyen).
