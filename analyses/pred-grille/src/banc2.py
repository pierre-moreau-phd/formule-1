"""Tour 2 (amendement 1). Usage :
  uv run python analyses/pred-grille/src/banc2.py selection   # origine glissante 2022–2024, décision
  uv run python analyses/pred-grille/src/banc2.py test        # confirmation 2025–2026 (déjà consommé)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import pred_grille as pg
import pred_proba as pp

RES = Path(__file__).resolve().parents[1] / "results"
SAISONS_SEL = (2022, 2023, 2024)


def deltas(r: pd.DataFrame, paires, perimetre: str) -> pd.DataFrame:
    w = r.pivot(index="race_id", columns="variante")
    out = []
    for a, b in paires:
        for metr in ("brier3", "brier_victoire", "brier_podium", "brier_points", "logloss_vainqueur"):
            m, lo, hi = pg.bootstrap_delta(w[metr][a].to_numpy(), w[metr][b].to_numpy())
            out.append({"perimetre": perimetre, "metrique": metr, "comparaison": f"{a} - {b}",
                        "moy_a": w[metr][a].mean(), "moy_b": w[metr][b].mean(),
                        "delta": m, "ic_bas": lo, "ic_haut": hi, "courses": len(w)})
    return pd.DataFrame(out)


def decision(dl: pd.DataFrame) -> str:
    haut = dl.query("metrique == 'brier3'").set_index("comparaison").ic_haut
    if not haut["P1 - R1"] < 0:
        return "R1 (aucun pourcentage)"
    return "P2" if haut["P2 - P1"] < 0 else "P1"


def selection():
    d = pp.charger()
    r, thetas = [], {}
    for s in SAISONS_SEL:
        app, ev = d[d.annee < s], d[d.annee == s]
        pg.assert_disjoints(app, ev)
        ms = {k: m.fit(app) for k, m in pp.variantes().items()}
        thetas[s] = {k: m.theta_.round(3).tolist() for k, m in ms.items()}
        r.append(pp.evaluer(ms, ev)[0])
    r = pd.concat(r)
    r.to_csv(RES / "tour2_selection_par_course.csv", index=False)
    dl = deltas(r, [("P1", "R1"), ("P2", "P1"), ("P2", "R1")], "2022-2024")
    dl.to_csv(RES / "tour2_deltas_selection.csv", index=False)
    choix = decision(dl)
    (RES / "tour2_selection.json").write_text(json.dumps(
        {"courses": int(r.race_id.nunique()), "decision": choix, "thetas": thetas}, indent=2, ensure_ascii=False))
    print(dl.round(4).to_string(index=False))
    print(f"\nDécision : {choix}")


def test():
    choix = json.loads((RES / "tour2_selection.json").read_text())["decision"]
    d = pp.charger()
    app, ev = d[d.annee <= 2024], d[d.annee >= 2025]
    pg.assert_disjoints(app, ev)
    ms = {k: m.fit(app) for k, m in pp.variantes().items()}
    r, calib = pp.evaluer(ms, ev)
    r.to_csv(RES / "tour2_test_par_course.csv", index=False)
    dl = pd.concat([deltas(r, [("P1", "R1"), ("P2", "P1"), ("P2", "R1")], p)
                    for p, r in (("2025-2026", r), ("2026", r[r.annee == 2026]))])
    dl.to_csv(RES / "tour2_deltas_test.csv", index=False)
    cal = pp.calibration(calib)
    cal.to_csv(RES / "tour2_calibration_test.csv", index=False)
    # P(victoire) donnée au poleman, moyenne sur le test.
    pole = {k: float(np.mean([m.proba(c.sort_values("grille"), 1, np.random.default_rng(0))["p_victoire"][0]
                              for _, c in ev.groupby("race_id")])) for k, m in ms.items()}
    print(dl.round(4).to_string(index=False))
    print(f"\nDécision du tour (origine glissante) : {choix}")
    print("P(victoire) moyenne du poleman sur le test :", {k: round(v, 3) for k, v in pole.items()},
          "; réel :", round(float((ev[ev.arrivee == 1].grille == 1).mean()), 3))
    print(cal.round(3).to_string(index=False))


if __name__ == "__main__":
    {"selection": selection, "test": test}[sys.argv[1]]()
