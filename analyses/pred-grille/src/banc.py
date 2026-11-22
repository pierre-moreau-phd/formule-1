"""Banc pré-enregistré : R0 grille, R1 grille probabilisée, R2 grille + forme. Usage : uv run python analyses/pred-grille/src/banc.py"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import pred_grille as pg

RES = Path(__file__).resolve().parents[1] / "results"
RES.mkdir(exist_ok=True)
N_TIRAGES_EVAL = 4_000


def par_course(d: pd.DataFrame, m1: pg.PlackettLuce | None, m2: pg.PlackettLuce | None, seed: int = 1):
    """Une ligne par course : ρ de R0 et R2 (tous, arrivants), et métriques de probabilité R1/R2."""
    rng = np.random.default_rng(seed)
    lignes, calib = [], []
    for rid, c in d.groupby("race_id", sort=False):
        c = c.sort_values("grille")
        y = c.arrivee.to_numpy()
        ok = c.arrive.to_numpy()
        lg = {"race_id": rid, "annee": c.annee.iat[0], "gp": c.gp.iat[0], "n": len(c),
              "rho_R0": pg.rho(c.grille.to_numpy(), y),
              "rho_R0_arrivants": pg.rho(c.grille.to_numpy()[ok], y[ok])}
        for nom, m in (("R1", m1), ("R2", m2)):
            if m is None:
                continue
            u = m.force(c)
            pred = (-u).argsort().argsort() + 1
            if nom == "R2":
                lg["rho_R2"] = pg.rho(pred, y)
                lg["rho_R2_arrivants"] = pg.rho(pred[ok], y[ok])
            p = pg.proba(u, N_TIRAGES_EVAL, rng)
            lg[f"logloss_vainqueur_{nom}"] = float(-np.log(p["p_victoire"][y == 1][0]))
            lg[f"brier_podium_{nom}"] = float(np.mean((p["p_podium"] - (y <= 3)) ** 2))
            calib.append(pd.DataFrame({"variante": nom, "race_id": rid, "p_podium": p["p_podium"],
                                       "podium": y <= 3, "p_points": p["p_points"], "points": y <= 10}))
        lignes.append(lg)
    return pd.DataFrame(lignes), (pd.concat(calib) if calib else None)


def main():
    d0 = pg.charger()
    meta = {"lignes": len(d0), "exclus_non_partants": d0.attrs["exclus"]}

    # 1. Choix de K sur D_sel (ajustement sur D_opt).
    sel = []
    for k in pg.KS:
        d = pg.ajouter_forme(d0, k)
        opt, dsel = d[d.annee <= 2023], d[d.annee == 2024]
        pg.assert_disjoints(opt, dsel)
        m2 = pg.PlackettLuce(avec_forme=True).fit(opt)
        r, _ = par_course(dsel, None, m2)
        sel.append({"K": k, "rho_R0": r.rho_R0.mean(), "rho_R2": r.rho_R2.mean(),
                    "delta": (r.rho_R2 - r.rho_R0).mean(), "theta": m2.theta_.round(3).tolist()})
    sel = pd.DataFrame(sel)
    sel.to_csv(RES / "selection_K.csv", index=False)
    k = int(sel.loc[sel.rho_R2.idxmax(), "K"])
    delta_sel = float(sel.loc[sel.K == k, "delta"].iat[0])

    # 2. Test gelé : réajustement sur 2014–2024 à K figé, touché une fois.
    d = pg.ajouter_forme(d0, k)
    app, test = d[d.annee <= 2024], d[d.annee >= 2025]
    pg.assert_disjoints(app, test)
    pg.assert_disjoints(d[d.annee <= 2023], d[d.annee == 2024], test)
    m1 = pg.PlackettLuce(avec_forme=False).fit(app)
    m2 = pg.PlackettLuce(avec_forme=True).fit(app)
    r, calib = par_course(test, m1, m2)
    r.to_csv(RES / "par_course_test.csv", index=False)

    meta.update({
        "D_opt": {"saisons": "2014-2023", "courses": int(d[d.annee <= 2023].race_id.nunique())},
        "D_sel": {"saisons": "2024", "courses": int(d[d.annee == 2024].race_id.nunique())},
        "test": {"saisons": "2025-2026", "courses": int(test.race_id.nunique()),
                 "dont_2026": int(test[test.annee == 2026].race_id.nunique()), "lignes": len(test)},
        "disjonction": "assert_disjoints OK (identifiants de course)",
        "K_retenu": k, "theta_R1": m1.theta_.round(4).tolist(), "theta_R2": m2.theta_.round(4).tolist(),
        "colonnes_R2": m2.cols,
        "forme_manquante_test": {c: int(test[c].isna().sum()) for c in ("forme_equipe", "forme_pilote")},
    })
    (RES / "splits_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))

    # 3. Δ appariés.
    deltas = []
    for perim, rr in (("2025-2026", r), ("2026", r[r.annee == 2026]), ("2025", r[r.annee == 2025])):
        for metr, a, b in (("rho", "rho_R2", "rho_R0"), ("rho_arrivants", "rho_R2_arrivants", "rho_R0_arrivants"),
                           ("logloss_vainqueur", "logloss_vainqueur_R2", "logloss_vainqueur_R1"),
                           ("brier_podium", "brier_podium_R2", "brier_podium_R1")):
            m, lo, hi = pg.bootstrap_delta(rr[a].to_numpy(), rr[b].to_numpy())
            deltas.append({"perimetre": perim, "metrique": metr, "comparaison": f"{a} - {b}",
                           "moy_a": rr[a].mean(), "moy_b": rr[b].mean(), "delta": m, "ic_bas": lo, "ic_haut": hi,
                           "courses": len(rr)})
    deltas = pd.DataFrame(deltas)
    deltas.to_csv(RES / "deltas_apparies.csv", index=False)

    # 4. Calibration par tranche, test.
    cal = []
    for var, g in calib.groupby("variante"):
        for cible, obs in (("p_podium", "podium"), ("p_points", "points")):
            t = pd.cut(g[cible], [0, .05, .15, .3, .5, .7, .85, 1.0001], include_lowest=True)
            agg = g.groupby(t, observed=True).agg(n=(obs, "size"), p_moy=(cible, "mean"), freq=(obs, "mean"))
            cal.append(agg.reset_index(names="tranche").assign(variante=var, cible=cible))
    pd.concat(cal).to_csv(RES / "calibration.csv", index=False)

    # 5. Résumé.
    print(sel.to_string(index=False))
    print(f"\nK retenu = {k} ; Δρ sur D_sel = {delta_sel:+.4f}")
    print(json.dumps({x: meta[x] for x in ("test", "theta_R1", "theta_R2", "forme_manquante_test")}, ensure_ascii=False))
    print(deltas.round(4).to_string(index=False))
    print(f"\nOptimisme de sélection : Δρ D_sel {delta_sel:+.4f} contre test "
          f"{deltas.query('perimetre==\"2025-2026\" and metrique==\"rho\"').delta.iat[0]:+.4f}")
    print(pd.concat(cal).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
