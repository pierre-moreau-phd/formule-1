# Descriptif, non pré-enregistré : P2 réajusté avant chaque course de 2025–2026, comme pour un vrai pronostic.
import sys; sys.path.insert(0, "analyses/pred-grille/src")
import numpy as np, pandas as pd, pred_proba as pp
d = pp.charger()
courses = d[d.annee >= 2025].drop_duplicates("race_id").sort_values("date")
lignes = []
for _, c0 in courses.iterrows():
    app = d[d.date < c0.date]; c = d[d.race_id == c0.race_id].sort_values("grille")
    y = c.arrivee.to_numpy()
    for nom, m in (("P2", pp.variantes(("P2",))["P2"]),
                   ("P2 récent", pp.PLParEtape(["log_grille", "forme_equipe"], pp.GROUPES_PAR_ETAPE, demi_vie=3))):
        m.fit(app, saison_notee=int(c0.annee))
        u = m.utilites(c)[0]; pv = np.exp(u - np.logaddexp.reduce(u))
        lignes.append({"annee": c0.annee, "variante": nom, "p_pole": pv[0], "pole_gagne": y[0] == 1,
                       "brier_victoire": np.mean((pv - (y == 1)) ** 2)})
r = pd.DataFrame(lignes)
print(r.groupby(["variante", "annee"]).agg(p_pole=("p_pole", "mean"), reel=("pole_gagne", "mean"), brier_v=("brier_victoire", "mean"), n=("p_pole", "size")).round(3))
r.to_csv("analyses/pred-grille/results/tour3_glissant_descriptif.csv", index=False)
