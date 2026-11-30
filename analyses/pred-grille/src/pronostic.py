"""Pronostic d'un GP depuis la grille (modèle P2 du tour 2 ; P1 en témoin). Usage :
  uv run python analyses/pred-grille/src/pronostic.py ecrire <race_id F1DB> <session_key des qualifs OpenF1> [ACR,ACR]
      (ACR = pilotes qui partent des stands, annoncés après la grille : OpenF1 les laisse à leur place)
  uv run python analyses/pred-grille/src/pronostic.py noter <fichier pronostic .csv>   # après f1.f1db(maj=True)
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import f1commun as f1
import pred_grille as pg
import pred_proba as pp
import rythme

DOSSIER = Path(__file__).resolve().parents[1] / "pronostics"
N_TIRAGES = 20_000
NOMS_FR = {"qatar": "Qatar", "abu-dhabi": "Abou Dabi", "las-vegas": "Las Vegas", "sao-paulo": "São Paulo",
           "mexico": "Mexique", "united-states": "États-Unis"}


def grille_openf1(race_id: int, session_qualif: int, stands=()) -> pd.DataFrame:
    """Grille officielle (pénalités comprises) d'OpenF1, rattachée aux pilotes et écuries de F1DB."""
    course = pd.read_sql("select id race_id, year annee, date, grand_prix_id gp from race where id = ?",
                         f1.f1db(), params=(race_id,))
    g = f1.openf1("starting_grid", session_key=session_qualif)
    q = f1.openf1("session_result", session_key=session_qualif)[["driver_number", "position"]]
    pil = f1.openf1("drivers", session_key=session_qualif)[["driver_number", "name_acronym"]]
    if g.empty:
        print("⚠️ starting_grid vide : grille = ordre des qualifs, pénalités NON appliquées")
        g = q.rename(columns={})
    g = pil.merge(g[["driver_number", "position"]].rename(columns={"position": "grille_num"}), how="left")
    g = g.merge(q.rename(columns={"position": "qualif"}), how="left")
    g.loc[g.name_acronym.isin(stands), "grille_num"] = np.nan
    # Pilotes et écuries F1DB : dernière course de la saison de chaque abréviation.
    f = pd.read_sql(
        """select d.abbreviation name_acronym, rd.driver_id pilote, rd.constructor_id equipe, r.date
           from race_data rd join race r on r.id = rd.race_id join driver d on d.id = rd.driver_id
           where rd.type = 'RACE_RESULT' and r.year = ? order by r.date""",
        f1.f1db(), params=(int(course.annee.iat[0]),),
    ).drop_duplicates("name_acronym", keep="last")
    g = g.merge(f[["name_acronym", "pilote", "equipe"]], on="name_acronym", how="left")
    if g.pilote.isna().any():
        raise SystemExit(f"Pilotes inconnus de F1DB : {g[g.pilote.isna()].name_acronym.tolist()}")
    hors_grille = g[g.grille_num.isna()].name_acronym.tolist()
    if hors_grille:
        print(f"Hors grille (départ des stands ou non partant, rangés derrière) : {hors_grille}")
    return g.assign(**course.iloc[0].to_dict(), numero=g.driver_number.astype(str))


def variables_tour4(g: pd.DataFrame, session_qualif: int) -> pd.DataFrame:
    """Rythme des essais (EL2 ; EL1 les week-ends sprint) et place au sprint, lus dans OpenF1 (amendement 3)."""
    s = f1.openf1("sessions", session_key=session_qualif)
    annee = int(s.year.iat[0])
    m = f1.openf1("sessions", meeting_key=int(s.meeting_key.iat[0]))
    sprint = "Sprint" in set(m.session_name)
    ess = m[m.session_name == ("Practice 1" if sprint else "Practice 2")]
    r = rythme.rythme_seance(rythme.tours_gardes(annee, int(ess.session_key.iat[0]))) if len(ess) else pd.Series(dtype=float)
    num = pd.to_numeric(g.driver_number, errors="coerce")
    out = g.assign(rythme=num.map(r).to_numpy(), log_sprint=np.nan)
    if sprint:  # place au sprint ; non classés derrière, par tours parcourus (comme position_display_order)
        sr = f1.openf1("session_result", session_key=int(m[m.session_name == "Sprint"].session_key.iat[0]))
        place = sr.position.astype(float)
        nc = place.isna()
        place[nc] = place.notna().sum() + sr.loc[nc, "number_of_laps"].rank(ascending=False, method="first")
        out["log_sprint"] = np.log(num.map(dict(zip(sr.driver_number, place)))).to_numpy()
    print(f"Tour 4 : rythme pour {out.rythme.notna().sum()} pilotes"
          f"{f', sprint pour {out.log_sprint.notna().sum()}' if sprint else ', pas de sprint'}")
    return out


def ecrire(race_id: int, session_qualif: int, stands=(), dossier: Path = DOSSIER, statut: str = "ecrit") -> Path:
    g = variables_tour4(grille_openf1(race_id, session_qualif, stands), session_qualif)
    d = pp.charger(a_venir=g.drop(columns=["name_acronym", "driver_number"]))
    # Rythme et sprint des courses passées (2023 →), pour ajuster T ; ceux de la course à venir viennent de g.
    v = rythme.variables(tuple(range(2023, int(g.annee.iat[0]) + 1)))
    d = d.merge(v[["race_id", "pilote", "rythme", "log_sprint"]], on=["race_id", "pilote"], how="left", suffixes=("", "_v"))
    for col in ("rythme", "log_sprint"):
        d[col] = d[col].combine_first(d.pop(f"{col}_v"))
    app = d[(d.date < g.date.iat[0]) & d.arrivee.notna()]
    c = d[d.race_id == race_id].sort_values("grille")
    c = c.merge(g[["pilote", "name_acronym"]], on="pilote")
    out = c[["name_acronym", "equipe", "grille"]].rename(columns={"name_acronym": "pilote"})
    for nom in ("P2", "P1", "T"):  # T : test prospectif du tour 4, noté à côté de P2 jusqu'à fin 2027
        m = pp.variantes((nom,))[nom].fit(app)
        p = m.proba(c, N_TIRAGES, np.random.default_rng(race_id))
        for k in ("p_victoire", "p_podium", "p_points", "rang_moyen"):
            out[f"{nom}_{k}"] = p[k]
    out = out.sort_values("P2_rang_moyen")
    dossier.mkdir(exist_ok=True)
    fichier = dossier / f"{g.date.iat[0]}-{g.gp.iat[0]}.csv"
    out.round(4).to_csv(fichier, index=False)
    # Document de la collection `pronostics` de la page de suivi (ArtifactData set, file_path).
    doc = {"nom": NOMS_FR.get(g.gp.iat[0], g.gp.iat[0]), "gp": g.gp.iat[0], "date_course": g.date.iat[0],
           "statut": statut, "ecrit_le": f"{datetime.now(timezone.utc):%Y-%m-%d}", "modele": "P2",
           "courses": int(app.race_id.nunique()), "jusqu_au": app.date.max(),
           "pilotes": [{"pilote": r.pilote, "grille": int(r.grille), "victoire": round(float(r.P2_p_victoire), 4),
                        "podium": round(float(r.P2_p_podium), 4), "points": round(float(r.P2_p_points), 4)}
                       for r in out.itertuples()]}
    if stands:
        doc["remarque"] = f"Départ des stands, passé à la main : {', '.join(stands)}."
    fichier.with_suffix(".page.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    print(f"Écrit le {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, ajusté sur {app.race_id.nunique()} courses "
          f"jusqu'au {app.date.max()}")
    vue = out[["pilote", "grille", "P2_p_victoire", "P2_p_podium", "P2_p_points"]].copy()
    vue[["P2_p_victoire", "P2_p_podium", "P2_p_points"]] = (vue.iloc[:, 2:] * 100).round(0).astype(int)
    print(vue.rename(columns={"P2_p_victoire": "victoire %", "P2_p_podium": "podium %",
                              "P2_p_points": "points %"}).to_string(index=False))
    return fichier


def noter(fichier: Path) -> pd.DataFrame:
    """Score d'un pronostic une fois la course dans F1DB : ρ, P(vainqueur), Brier des trois événements."""
    p = pd.read_csv(fichier)
    date, gp = fichier.stem[:10], fichier.stem[11:]
    r = pg.charger()
    r = r[(r.date == date) & (r.gp == gp)]
    if r.empty:
        raise SystemExit("Course pas encore dans F1DB : relancer f1.f1db(maj=True)")
    ab = pd.read_sql("select id pilote, abbreviation from driver", f1.f1db())
    r = r.merge(ab, on="pilote").rename(columns={"abbreviation": "pilote_ab"})
    x = p.merge(r[["pilote_ab", "arrivee"]], left_on="pilote", right_on="pilote_ab")
    y = x.arrivee.to_numpy()
    lignes = []
    for nom in [n for n in ("P2", "P1", "T") if f"{n}_p_victoire" in p]:
        ev = {"victoire": y == 1, "podium": y <= 3, "points": y <= 10}
        b = {k: float(np.mean((x[f"{nom}_p_{k}"] - v) ** 2)) for k, v in ev.items()}
        lignes.append({"modele": nom, "rho_ordre": pg.rho(x[f"{nom}_rang_moyen"].rank().to_numpy(), y),
                       "rho_grille": pg.rho(x.grille.to_numpy(), y),
                       "p_vainqueur": float(x.loc[y == 1, f"{nom}_p_victoire"].iat[0]),
                       "vainqueur": x.loc[y == 1, "pilote"].iat[0], "brier3": np.mean(list(b.values())), **b})
    s = pd.DataFrame(lignes)
    print(s.round(3).to_string(index=False))
    # Note et arrivées ajoutées au document de la page.
    page = fichier.with_suffix(".page.json")
    if page.exists():
        doc = json.loads(page.read_text())
        arr = dict(zip(r.pilote_ab, r.texte.fillna("")))
        for x in doc["pilotes"]:
            x["arrivee"] = arr.get(x["pilote"]) or "non partant"
        p2, p1 = s.set_index("modele").loc["P2"], s.set_index("modele").loc["P1"]
        doc["note"] = {"vainqueur": p2.vainqueur, "p_vainqueur": round(float(p2.p_vainqueur), 4),
                       "rho_modele": round(float(p2.rho_ordre), 4), "rho_grille": round(float(p2.rho_grille), 4),
                       "brier3": round(float(p2.brier3), 4), "brier3_temoin": round(float(p1.brier3), 4)}
        if doc["statut"] == "ecrit":
            doc["statut"] = "note"
        page.write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    return s


if __name__ == "__main__":
    if sys.argv[1] == "ecrire":
        ecrire(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(",") if len(sys.argv) > 4 else ())
    else:
        noter(Path(sys.argv[2]))
