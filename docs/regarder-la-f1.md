# Suivre la F1 gratuitement (et légalement)

État au 04/12/2026 (week-end du GP d'Abou Dabi, dernière course de la saison). Les droits de diffusion et les offres changent : à revérifier.

## Diffusion vidéo

| Option | Prix | Remarques |
|---|---|---|
| Canal+ | Payant | Seul diffuseur en France, avec l'exclusivité jusqu'en 2029. Les essais libres et les qualifs ne sont pas dans l'offre de base. Quelques GP passent parfois en clair, à vérifier dans la grille. |
| RTS (Suisse) | Gratuit | Tous les GP, commentés en français, sans compte. Géobloqué, réservé à la Suisse. |
| RTBF Auvio (Belgique) | Gratuit | Qualifs, sprint et GP, commentés en français. Géobloqué, réservé à la Belgique. |
| F1 TV Access | Payant | En France, il n'y a que les replays, pas de direct (F1 TV Pro n'est pas disponible). |
| YouTube officiel F1 | Gratuit | Résumés et temps forts seulement. |

- **VPN vers RTS ou RTBF** : techniquement ça marche, mais cela ne donne aucun droit de regarder depuis la France et c'est contraire aux CGU des plateformes.
- **Seul GP obligatoirement diffusé en clair** : le Grand Prix de France. C'est le seul GP de F1 sur la liste des événements sportifs d'importance majeure.
- **À éviter** : les sites de streaming pirate (illégaux, pubs douteuses, flux de mauvaise qualité).

## Suivre en direct avec les données (open source, gratuit)

Il n'y a pas de vidéo, mais on peut suivre avec le flux de live timing officiel. Le plus simple : un de ces outils avec le commentaire d'une radio en audio.

- **f1-dash** : dashboard web en temps réel avec classement, pneus, écarts, tours et mini-secteurs. Une version hébergée existe, sinon c'est sur GitHub (`slowlydev/f1-dash`).
- **undercut-f1** (`JustAman62/undercut-f1`) : client de live timing dans le terminal. Il enregistre les sessions pour pouvoir les rejouer.
- **awesome-f1** (`subinium/awesome-f1`) : liste d'autres outils, par exemple F1 Pitwall (replay et télémétrie dans le navigateur) ou BoxBox (appli mobile).

Pour les analyses d'après course, ce dépôt a déjà ce qu'il faut (voir « Données et licences » dans le [README](../README.md)) :

- OpenF1 : historique gratuit, mais le temps réel est payant.
- F1DB et Jolpica-F1 : résultats et historique.
- FastF1 : la télémétrie demande un abonnement F1 TV.

## Pendant et après une course

- Pendant la course : f1-dash ou undercut-f1, plus le commentaire d'une radio.
- Après la course : `f1.archiver_openf1()`, puis noter le pronostic (`pronostic.py noter`, voir [`analyses/pred-grille/`](../analyses/pred-grille/README.md)).
