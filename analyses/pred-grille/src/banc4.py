"""Tour 4 (amendement 3) : le rythme connu avant la course. Usage :
  uv run python analyses/pred-grille/src/banc4.py variables   # rythme et sprint 2023–2026, couverture
  uv run python analyses/pred-grille/src/banc4.py selection   # ajusté sur 2014–2023, noté sur 2024 : décision
  uv run python analyses/pred-grille/src/banc4.py controle    # 2025–2026, déjà consommé : confirme ou infirme
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import pred_grille as pg
import pred_proba as pp
import rythme
from banc2 import deltas

RES = Path(__file__).resolve().parents[1] / "results"
VARIABLES = RES / "tour4_variables.csv"
NOMS = ("P2", "T", "T_r", "T_s")
PAIRES = [("T", "P2"), ("T_r", "P2"), ("T_s", "P2")]
N_TIRAGES = 20_000
SAISON_SEL = 2024
SAISONS_CONTROLE = (2025, 2026)


def brier_hasard(n: int) -> float:
    """Brier3 d'un tirage uniforme parmi n partants : moyenne de f(1 − f), f = 1/n, 3/n, 10/n."""
    return float(np.mean([min(k, n) / n * (1 - min(k, n) / n) for k in (1, 3, 10)]))


def donnees() -> pd.DataFrame:
    v = pd.read_csv(VARIABLES)
    d = pp.charger()
    return d.merge(v[["race_id", "pilote", "rythme", "log_sprint", "sprint_we"]], on=["race_id", "pilote"], how="left")


def couverture(d: pd.DataFrame) -> pd.DataFrame:
    d = d[d.annee >= 2023]
    g = d.groupby("race_id").agg(annee=("annee", "first"), partants=("pilote", "size"),
                                 avec_rythme=("rythme", lambda s: s.notna().sum()),
                                 sprint=("log_sprint", lambda s: s.notna().any()))
    return g.groupby("annee").agg(courses=("partants", "size"), courses_avec_rythme=("avec_rythme", lambda s: (s > 0).sum()),
                                  part_pilotes_avec_rythme=("avec_rythme", "sum"), partants=("partants", "sum"),
                                  week_ends_sprint=("sprint", "sum")).assign(
        part_pilotes_avec_rythme=lambda x: (x.part_pilotes_avec_rythme / x.partants).round(3)).drop(columns="partants")


def evaluer(app: pd.DataFrame, ev: pd.DataFrame, graine: int = 1):
    pg.assert_disjoints(app, ev)
    ms = {k: m.fit(app) for k, m in pp.variantes(NOMS).items()}
    r = pp.evaluer(ms, ev, N_TIRAGES, seed=graine)[0]
    return r, ms


def avec_temoins(r: pd.DataFrame, ev: pd.DataFrame) -> pd.DataFrame:
    n = ev.groupby("race_id").size()
    sp = ev.groupby("race_id").log_sprint.apply(lambda s: s.notna().any())
    return r.assign(brier3_hasard=r.race_id.map(n).map(brier_hasard), sprint_we=r.race_id.map(sp))


def tableau_deltas(r: pd.DataFrame, perimetre: str) -> pd.DataFrame:
    return pd.concat([deltas(r, PAIRES, perimetre),
                      deltas(r[r.sprint_we], PAIRES, f"{perimetre} sprint"),
                      deltas(r[~r.sprint_we], PAIRES, f"{perimetre} sans sprint")])


def decision(dl: pd.DataFrame) -> str:
    x = dl[dl.perimetre == str(SAISON_SEL)].set_index(["metrique", "comparaison"])
    ok = x.loc[("brier3", "T - P2"), "ic_haut"] < 0 and x.loc[("brier_victoire", "T - P2"), "delta"] <= 0
    return "T" if ok else "P2"


def coefficients(ms: dict) -> dict:
    return {k: {c: m.theta_[:, i].round(4).tolist() for i, c in enumerate(m.cols)} for k, m in ms.items()}


def variables():
    v = rythme.variables()
    v.to_csv(VARIABLES, index=False)
    print(couverture(donnees()).to_string())


def selection():
    d = donnees()
    app, ev = d[d.annee < SAISON_SEL], d[d.annee == SAISON_SEL]
    r, ms = evaluer(app, ev)
    r = avec_temoins(r, ev)
    # Plancher de bruit : P2 rejoué, seule la graine des tirages change.
    bruit = pp.evaluer({"P2": ms["P2"]}, ev, N_TIRAGES, seed=2)[0].assign(variante="P2_graine2")
    r.to_csv(RES / "tour4_selection_par_course.csv", index=False)
    dl = tableau_deltas(r, str(SAISON_SEL))
    dl = pd.concat([dl, deltas(pd.concat([r[r.variante == "P2"], bruit]), [("P2_graine2", "P2")], "bruit")])
    dl.to_csv(RES / "tour4_deltas_selection.csv", index=False)
    choix = decision(dl)
    pole = r.groupby("variante").agg(p_poleman=("p_poleman", "mean"), poleman_gagne=("poleman_gagne", "mean"))
    hasard = r[r.variante == "P2"].brier3_hasard.mean()
    (RES / "tour4_selection.json").write_text(json.dumps(
        {"courses": int(r.race_id.nunique()), "decision": choix, "brier3_hasard": round(hasard, 4),
         "coefficients": coefficients(ms), "couverture": couverture(d).reset_index().to_dict("records")},
        indent=2, ensure_ascii=False, default=str))
    print(dl.round(4).to_string(index=False))
    print(f"\nBrier3 d'un tirage au hasard : {hasard:.4f}")
    print("\nPoleman :\n", pole.round(3).to_string())
    print(f"\nDécision : {choix}")


def controle():
    choix = json.loads((RES / "tour4_selection.json").read_text())["decision"]
    d = donnees()
    rs = []
    for s in SAISONS_CONTROLE:
        app, ev = d[d.annee < s], d[d.annee == s]
        r, _ = evaluer(app, ev)
        rs.append(avec_temoins(r, ev))
    r = pd.concat(rs)
    r.to_csv(RES / "tour4_controle_par_course.csv", index=False)
    dl = pd.concat([tableau_deltas(r, "2025-2026"), deltas(r[r.annee == 2026], PAIRES, "2026")])
    dl.to_csv(RES / "tour4_deltas_controle.csv", index=False)
    print(dl.round(4).to_string(index=False))
    print(f"\nDécision du tour (sélection 2024) : {choix}")


if __name__ == "__main__":
    {"variables": variables, "selection": selection, "controle": controle}[sys.argv[1]]()
