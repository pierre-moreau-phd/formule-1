# Formule 1 — statistiques et pronostics

Analyses statistiques de la F1 et pronostics probabilistes de Grands Prix, évalués sur des bancs pré-enregistrés à partir des données ouvertes OpenF1 et F1DB.

![Écarts 2026 − 2025 en qualifications sur un même circuit : la pole est plus lente partout, la vitesse de pointe dépend du circuit](analyses/reglement-2026/results/fig_ecarts.png)

*Effet du règlement 2026 sur les 14 circuits courus en 2025 et en 2026 ([`analyses/reglement-2026/`](analyses/reglement-2026/)).*

## Ce que ça fait

Chaque analyse part d'une fiche pré-enregistrée : question, règle de décision et seuils committés avant tout calcul, découpage temporel (jamais aléatoire), intervalles de confiance à 95 % par bootstrap, amendements datés. Les résultats négatifs sont gardés.

| Analyse | Résultat principal |
|---|---|
| [Pronostics depuis la grille](analyses/pred-grille/) — Plackett–Luce par étape (grille + forme d'équipe), F1DB 2014–2026 | Probabilités de victoire, de podium et de points nettement meilleures que la grille seule : Δ Brier3 −0,011 [−0,016 ; −0,007] sur le test 2025–2026 (45 courses). L'ordre d'arrivée ne bat la grille que de justesse ; la chance du poleman reste sous-estimée (46 % annoncés, 69 % réalisés en 2025–2026). Ajouter le rythme des essais libres n'apporte rien : écarté. |
| [Pronostic sans la grille et fin de saison](analyses/pred-saison/) — Monte Carlo, 20 000 saisons | Avant les qualifs, bat le hasard pour le podium et les points (Δ Brier3 −0,040 [−0,048 ; −0,032]), pas pour désigner le vainqueur. |
| [Dégradation des pneus](analyses/degradation-pneus/) — OpenF1 2023–2026, courses sèches | Un tour d'âge coûte en moyenne 0,066 s en tendre, 0,059 s en médium et 0,050 s en dur ; en 2026, les trois gommes sont à ≈ 0,05 s. |
| [Règlement 2026](analyses/reglement-2026/) — qualifs 2025 contre 2026, même circuit | Pole plus lente de 2,9 % [2,3 ; 3,6], sur chacun des 14 circuits ; vitesse perdue pied au plancher : +47 km/h par tour [+26 ; +75], jusqu'à +148 à Spa. |

Les pronostics sont écrits avant la course (`analyses/*/pronostics/`), puis notés après.

## Lancer

```bash
uv sync                                                   # Python ≥ 3.13, dépendances figées dans uv.lock
uv run python analyses/degradation-pneus/src/figures.py  # régénère les figures à partir des résultats versionnés
uv run jupyter lab                                        # prise en main : essais/01-prise-en-main.ipynb
```

Rejouer une analyse de bout en bout demande les données, téléchargées dans `data/` (non versionné) :

```python
import f1commun as f1
f1.f1db()              # base F1DB (SQLite), téléchargée au premier appel
f1.archiver_openf1()   # archive brute OpenF1 2023–2026 (environ 3,3 Go)
```

Les commandes de chaque analyse sont dans son `README.md`.

## Structure

- `src/f1commun/` — accès aux données (OpenF1 avec cache et limite de débit, F1DB, archive OpenF1) et style graphique commun
- `analyses/<sujet>/` — fiche pré-enregistrée et verdicts (`README.md`), code (`src/`), résultats (`results/`), pronostics (`pronostics/`)
- `essais/` — notebook de prise en main (GP de Singapour 2026)
- `docs/` — [suivre la F1 en direct avec des outils ouverts](docs/regarder-la-f1.md)

## Technologies

Python, uv, pandas, NumPy, SciPy, matplotlib, SQLite, Jupyter. Méthodes : modèle de Plackett–Luce, simulation Monte Carlo, bootstrap apparié, score de Brier.

## Données et licences

- [OpenF1](https://openf1.org) — tours, relais, arrêts, télémétrie, depuis 2023 — licence CC BY-NC-SA 4.0.
- [F1DB](https://github.com/f1db/f1db) — résultats, qualifs et grilles depuis 1950 — licence CC BY 4.0.
- Gommes Pirelli par Grand Prix : relevées sur formula1.com, source indiquée à chaque ligne (`analyses/reglement-2026/donnees/`).

Le code est sous licence MIT ([LICENSE](LICENSE)). Les données brutes ne sont pas versionnées. Les résultats dérivés (CSV de `analyses/*/results/`, pronostics, figures) sont diffusés sous **CC BY-NC-SA 4.0** : usage non commercial, attribution, partage dans les mêmes conditions. Projet non officiel, sans lien avec la Formule 1 ni la FIA.

---

Projet de Pierre Moreau — https://pierre-moreau-phd.github.io/CV/
