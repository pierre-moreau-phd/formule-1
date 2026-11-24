# Dégradation des pneus par gomme et âge — fiche pré-enregistrée

> **En bref** (ajouté le 23/11/2026, après résultats et relecture) : chaque tour d'âge coûte en moyenne 0,066 s en tendre, 0,059 s en médium et 0,050 s en dur (2023–2026, courses sèches, tendance carburant + piste retirée). En 2026, les trois gommes sont au même niveau (≈ 0,05 s). Face à 2025 sur les mêmes circuits, le dur se dégrade un peu plus (+0,017 s/tour) selon la règle fixée d'avance, mais ce signal est fragile ; rien de détecté pour la tendre et le médium. Un bug du filtre des neutralisations, trouvé à la relecture, a été corrigé par l'amendement A1 ; les deux versions donnent la même lecture.

Écrite le 23/11/2026, **avant tout calcul de dégradation**. Seule la structure des données a été regardée : 91 courses archivées 2023–2026 (sprints exclus), 11 avec des relais intermédiaires ou pluie, vocabulaire des messages de neutralisation (`SAFETY CAR DEPLOYED`, `SAFETY CAR IN THIS LAP`, `VIRTUAL SAFETY CAR DEPLOYED` / `VSC DEPLOYED`, `VIRTUAL SAFETY CAR ENDING` / `VSC ENDING`, `RED FLAG`), gommes présentes (SOFT, MEDIUM, HARD, INTERMEDIATE, WET, 10 relais sans gomme). Aucun seuil ci-dessous ne bouge après résultats ; tout changement passe par un amendement daté, en fin de fiche.

## Question
Combien de temps coûte chaque tour d'usure, par gomme (tendre, medium, dure), et ce coût a-t-il changé avec le règlement 2026 ? Les chiffres serviront ensuite à la stratégie (nombre d'arrêts), à la simulation Monte Carlo et au calibrage du jeu.

Ce qui est mesuré est la **dégradation observée** : la perte de temps au tour liée à l'âge du pneu, gestion des pilotes comprise (un pilote qui économise ses pneus dégrade moins sa gomme et son chrono). Ce n'est pas l'usure intrinsèque du composé.

## Données
- Archive OpenF1 figée (`data/openf1/`), Grands Prix 2023–2026, sprints exclus : `laps`, `stints`, `pit`, `race_control`.
- Âge du pneu au tour `l` d'un relais = `tyre_age_at_start + (l − lap_start)` (les pneus déjà utilisés en qualifs partent avec leur âge).
- SOFT, MEDIUM, HARD sont des étiquettes relatives au week-end (le composé C1–C6 derrière change selon le circuit) : les moyennes toutes courses confondues mélangent des composés, les tableaux par circuit non.
- Unité de groupe : la course (et le circuit pour la comparaison 2025–2026).

## Filtres (dans cet ordre, effectifs rapportés à chaque étape)
1. Course exclue entière si un relais INTERMEDIATE ou WET y existe (piste humide ou séchante).
2. Tours sans `lap_duration`, et relais sans gomme ou gomme `UNKNOWN`, exclus.
3. Tour 1 exclu ; tours de sortie des stands (`is_pit_out_lap`) et tours d'entrée (tour du pilote figurant dans `pit`) exclus.
4. Neutralisations, par horodatage : intervalle de la voiture de sécurité de `SAFETY CAR DEPLOYED` à `SAFETY CAR IN THIS LAP`, de la VSC de son déploiement à son `ENDING`. Un tour qui chevauche l'intervalle est exclu, ainsi que le tour suivant du même pilote (relance). Drapeau rouge : les deux premiers tours de chaque pilote commencés après le message `RED FLAG` sont exclus.
5. Tours à plus de 107 % de la médiane des tours restants du pilote dans la course exclus (trafic, erreur, dégâts).
6. Relais gardé s'il lui reste au moins 5 tours propres.

## Modèle (par course, moindres carrés)
`temps = α_pilote + δ_gomme + γ_gomme · âge + β · tour`

- `γ_gomme` : dégradation, en s par tour d'âge. C'est la quantité étudiée.
- `β · tour` absorbe l'allègement en carburant et l'évolution de la piste (indissociables ici). `β` et `γ` se séparent parce que l'âge revient à zéro à chaque arrêt alors que le numéro de tour continue.
- `α_pilote` : un niveau par pilote (pas par relais, sinon `β` et `γ` se confondent).
- Une gomme est estimée dans une course si au moins 3 pilotes y ont un relais gardé. Course écartée si la matrice n'est pas de plein rang. Effectifs rapportés.

## Questions et règles de lecture
**Q1 — dégradation moyenne par gomme et par saison.** Moyenne des `γ` par course (chaque course pèse autant), IC à 95 % par bootstrap de 10 000 tirages des courses. Descriptif, pas de décision.

**Q2 — 2026 contre 2025, même circuit.** Circuits secs les deux années. Pour chaque gomme : Δ = moyenne sur les circuits de (`γ` 2026 − `γ` 2025), IC par bootstrap de 10 000 tirages des circuits. Trois gommes, donc IC à 98,3 % (Bonferroni). **« La dégradation de la gomme a changé en 2026 » seulement si cet IC exclut 0** ; sinon « pas de différence détectée », sans conclure à l'égalité. Nombre de circuits rapporté.

## Contrôles prévus (s'ils échouent : on cherche la cause et on le rapporte, sans retoucher les filtres en silence)
- `β < 0` dans la majorité des courses (la voiture s'allège).
- Ordre attendu, non garanti : `γ` tendre ≥ medium ≥ dure, en moyenne.

## Sensibilité (rapportée, jamais décisionnelle)
- Sans les deux premiers tours de chaque relais (mise en température).
- Seuil de 105 % au lieu de 107 %.
- Régression robuste (Huber) au lieu des moindres carrés.

## Livrables
- `results/gamma_par_course.csv` (course, circuit, saison, gomme, `γ`, `β`, effectifs) ; `results/q1.csv`, `results/q2.csv`, `results/sensibilite.csv`.
- Figures : dégradation par gomme et par saison ; 2026 par circuit.
- Verdict en fin de fiche, relu par `relecteur-methodo`.

## Verdict (23/11/2026, relu par `relecteur-methodo`)
Chiffres de la version corrigée (`results/a1/`, 79 courses sèches, 193 γ) ; ceux de la version de la fiche (`results/fiche/`, 77 courses) sont rappelés quand ils diffèrent. Figures : `results/fig_*.png`.

**Contrôles.** `β < 0` dans 79 courses sur 79 (médiane −0,057 s/tour en 2023, −0,047 en 2026) : la tendance carburant + piste se comporte comme attendu. Ordre des gommes : tendre ≥ médium ≥ dur tient en moyenne (0,066 ≥ 0,059 ≥ 0,050), mais **échouait dans la version de la fiche** (tendre 0,0646 < médium 0,0650), à cause du bug corrigé par A1 et de courses différentes d'une gomme à l'autre. Dans la même course, le médium se dégrade plus que le dur (+0,011 s/tour, IC 95 % [+0,004 ; +0,018], 68 courses) ; tendre et médium ne se séparent pas (+0,005 [−0,013 ; +0,023], 44 courses).

**Q1 — dégradation moyenne, 2023–2026** (s par tour d'âge, IC 95 %) : tendre 0,066 [0,048 ; 0,085] (46 courses), médium 0,059 [0,050 ; 0,069] (77), dur 0,050 [0,043 ; 0,058] (70). Par saison, la tendre passe de 0,086–0,106 en 2023–2024 à 0,047–0,050 en 2025–2026 ; en 2026 les trois gommes sont au même niveau (≈ 0,05). Ordre de grandeur utile : à 0,05 s par tour d'âge, un relais de 30 tours cumule ≈ 22 s de perte par rapport à des pneus neufs à chaque tour.

**Q2 — 2026 contre 2025, même circuit** (IC 98,3 %) :
| Gomme | Circuits | Δ (s/tour d'âge) | IC bootstrap (règle) | Lecture |
|---|---|---|---|---|
| Tendre | 9 | +0,005 | [−0,018 ; +0,038] | pas de différence détectée |
| Médium | 14 | +0,014 | [−0,009 ; +0,040] | pas de différence détectée |
| Dur | 9 | +0,017 | [+0,001 ; +0,034] | **changé selon la règle** (fiche : +0,019 [+0,004 ; +0,037], 8 circuits) |

**Le changement du dur est fragile** et doit se lire comme un indice, pas comme un fait établi : la borne basse touche presque zéro ; l'IC de Student à 98,3 % contient zéro [−0,006 ; +0,039] ; la permutation exacte des signes donne p = 0,070 ; zéro rentre dans l'IC sans le γ non identifié d'Austin 2025 [−0,001 ; +0,026] ou sans les premiers tours de relais [−0,0005 ; +0,026]. Pour la tendre et le médium, « pas de différence détectée » ne veut pas dire « pas de différence » : les IC laissent la place à ±0,03 s/tour.

**Ce que Δ ne mesure pas.** Pas « l'effet du règlement » : la gamme Pirelli 2026 est nouvelle (pneus plus étroits, C6 abandonné) et la gomme étiquetée « dure » n'est pas forcément le même composé d'une année à l'autre sur un circuit ; les nominations C1–C5 par circuit n'ont pas été vérifiées. La gestion d'énergie 2026 peut aussi changer le rythme au fil d'un relais.

**Limites.** Dégradation observée, gestion des pilotes comprise. Les relais longs, qui pèsent le plus, sont ceux des pilotes qui dégradent ou gèrent le mieux : γ est plutôt sous-estimé. Modèle linéaire : ni falaise ni non-linéarité. γ dépend directement de la tendance `β` (même ordre de grandeur) : toute erreur sur `β` passe dans γ. Précision d'un γ isolé : erreur type médiane 0,009 s/tour, jusqu'à 0,16 ; 3 γ non identifiés (un seul décalage tour − âge : Hungaroring 2023 tendre, Yas Marina 2025 tendre, Austin 2025 dur). Chaque course pèse autant, qu'elle ait 17 ou 500 tours.

**Complément du 24/11/2026 (descriptif).** Nominations Pirelli recueillies dans `analyses/reglement-2026/` : à Austin, la dure est passée du C1 (2025) au C2 (2026), et c'est le plus gros écart de Q2 (+0,057). Sur les 7 circuits où la dure garde son numéro, l'écart tombe à +0,010 s/tour [−0,002 ; +0,023] : le « changement » du dur tient surtout à un pneu plus tendre à Austin.

**Pistes ouvertes.** test de spécification (tour², résidus selon l'âge) ; modèle non linéaire pour la falaise, utile à la stratégie et à la simulation.

## Amendements
**A1 — 23/11/2026, écrit après les résultats de la version de la fiche.** La relecture (`relecteur-methodo`) a montré deux défauts du filtre 4 dans le code et a relancé une version corrigée en mémoire, dont elle a donné les chiffres de Q2 : cet amendement n'est donc pas aveugle.
- **Bug** : le message 2026 « RED FLAG - RACE SUSPENDED » (champ `flag` vide, 4 cas) n'était pas reconnu ; la règle des deux tours après un drapeau rouge ne s'appliquait donc jamais en 2026. C'est un écart du code à la fiche.
- **Cas non prévu par la fiche** : une neutralisation sans message de fin (VSC changée en voiture de sécurité, drapeau rouge pendant la voiture de sécurité) courait jusqu'à la fin de la course et retirait tous les tours suivants (13 courses touchées, 3 vidées : Interlagos 2023, Melbourne 2023, Monza 2026). Désormais elle finit au premier de : son message de fin, un drapeau rouge, un nouveau déploiement.
- Une course vidée par les filtres est notée « vide », non plus « écartée pour rang ».
- Les deux versions sont publiées (`results/fiche/`, `results/a1/`) et la règle de Q2 est lue sur les deux. Aucun seuil ne change.
- Ajouts descriptifs, jamais décisionnels : erreur type de chaque γ (groupée par relais) ; nombre de décalages tour − âge distincts par gomme (un seul décalage = γ non séparé de β, marqué « non identifié ») ; variante de sensibilité sans les γ non identifiés ; pour Q2, IC de Student à 98,3 % et permutation exacte des signes ; contrôle d'ordre comparé dans la même course.
- Précision sur la sensibilité « sans les deux premiers tours » : le tour 1 et le tour de sortie étant déjà exclus, elle n'ôte en pratique qu'un ou deux tours de plus par relais ; elle s'applique avant le filtre 5.
