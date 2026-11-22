"""Tour 3 (amendement 2) : la pole. Usage :
  uv run python analyses/pred-grille/src/banc3.py selection   # origine glissante 2018–2024, décision
  uv run python analyses/pred-grille/src/banc3.py test        # confirmation 2025–2026 (déjà consommé)
"""
import json
import sys
from pathlib import Path

import pandas as pd

import pred_grille as pg
import pred_proba as pp
from banc2 import deltas

RES = Path(__file__).resolve().parents[1] / "results"
SAISONS_SEL = tuple(range(2018, 2025))
NOMS = ("P2", "Q1", "Q2")
PAIRES = [("Q1", "P2"), ("Q2", "Q1"), ("Q2", "P2")]


def retenue(dl: pd.DataFrame, comp: str) -> bool:
    x = dl.set_index(["metrique", "comparaison"])
    return x.loc[("brier_victoire", comp), "ic_haut"] < 0 and x.loc[("brier3", comp), "delta"] <= 0


def decision(dl: pd.DataFrame) -> str:
    if not retenue(dl, "Q1 - P2"):
        return "P2"
    return "Q2" if retenue(dl, "Q2 - Q1") else "Q1"


def pole_par_saison(r: pd.DataFrame) -> pd.DataFrame:
    w = r.pivot_table(index="annee", columns="variante", values="p_poleman", aggfunc="mean")
    w["reel"] = r[r.variante == NOMS[0]].groupby("annee").poleman_gagne.mean()
    w["courses"] = r[r.variante == NOMS[0]].groupby("annee").size()
    return w


def selection():
    d = pp.charger()
    r, thetas = [], {}
    for s in SAISONS_SEL:
        app, ev = d[d.annee < s], d[d.annee == s]
        pg.assert_disjoints(app, ev)
        ms = {k: m.fit(app, saison_notee=s) for k, m in pp.variantes(NOMS).items()}
        thetas[s] = {k: m.theta_.round(3).tolist() for k, m in ms.items()}
        r.append(pp.evaluer(ms, ev)[0])
    r = pd.concat(r)
    r.to_csv(RES / "tour3_selection_par_course.csv", index=False)
    dl = pd.concat([deltas(r, PAIRES, "2018-2024"), deltas(r[r.annee <= 2021], PAIRES, "2018-2021")])
    dl.to_csv(RES / "tour3_deltas_selection.csv", index=False)
    choix = decision(dl[dl.perimetre == "2018-2024"])
    pole = pole_par_saison(r)
    pole.to_csv(RES / "tour3_pole_selection.csv")
    (RES / "tour3_selection.json").write_text(json.dumps(
        {"courses": int(r.race_id.nunique()), "decision": choix, "thetas": thetas}, indent=2, ensure_ascii=False))
    print(dl.round(4).to_string(index=False))
    print("\nP(victoire) moyenne du poleman, par saison :\n", pole.round(3).to_string())
    print(f"\nDécision : {choix}")


def test():
    choix = json.loads((RES / "tour3_selection.json").read_text())["decision"]
    d = pp.charger()
    app, ev = d[d.annee <= 2024], d[d.annee >= 2025]
    pg.assert_disjoints(app, ev)
    ms = {k: m.fit(app, saison_notee=2025) for k, m in pp.variantes(NOMS).items()}
    r, calib = pp.evaluer(ms, ev)
    r.to_csv(RES / "tour3_test_par_course.csv", index=False)
    dl = pd.concat([deltas(r, PAIRES, p) for p, r in (("2025-2026", r), ("2026", r[r.annee == 2026]))])
    dl.to_csv(RES / "tour3_deltas_test.csv", index=False)
    cal = pp.calibration(calib)
    cal.to_csv(RES / "tour3_calibration_test.csv", index=False)
    pole = pole_par_saison(r)
    pole.to_csv(RES / "tour3_pole_test.csv")
    print(dl.round(4).to_string(index=False))
    print(f"\nDécision du tour (origine glissante) : {choix}")
    print("\nP(victoire) moyenne du poleman :\n", pole.round(3).to_string())
    print(cal[cal.cible == "victoire"].round(3).to_string(index=False))


if __name__ == "__main__":
    {"selection": selection, "test": test}[sys.argv[1]]()
