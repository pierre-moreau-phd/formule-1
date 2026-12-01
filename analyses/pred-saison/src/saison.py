"""Pronostic avant les qualifs et fin de saison 2026 — règles : ../README.md. Usage :
  uv run python analyses/pred-saison/src/saison.py selection   # origine glissante 2022–2024, décision S0/S1
  uv run python analyses/pred-saison/src/saison.py test        # 2025–2026, descriptif
  uv run python analyses/pred-saison/src/saison.py qatar       # pronostic du Qatar sans la grille
  uv run python analyses/pred-saison/src/saison.py abou_dabi   # pronostic d'Abou Dabi sans la grille (01/12)
  uv run python analyses/pred-saison/src/saison.py saison_abou_dabi  # fin de saison après le Qatar (01/12)
  uv run python analyses/pred-saison/src/saison.py saison      # Monte Carlo de la fin de saison (version de la fiche)
  uv run python analyses/pred-saison/src/saison.py tau         # amendement A1 : calibrage du choc d'écurie
  uv run python analyses/pred-saison/src/saison.py saison_a1   # amendement A1 : sans choc et choc calibré
  uv run python analyses/pred-saison/src/saison.py noter <fichier .csv>   # après f1.f1db(maj=True)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ICI.parent / "pred-grille" / "src"))

import f1commun as f1  # noqa: E402
import pred_grille as pg  # noqa: E402
import pred_proba as pp  # noqa: E402
from banc2 import deltas  # noqa: E402

RES = ICI / "results"
PRONOS = ICI / "pronostics"
SAISONS_SEL = (2022, 2023, 2024)
K_QUALIF = 5
N_TIRAGES = 20_000
BAREME = [25, 18, 15, 12, 10, 8, 6, 4, 2, 1]
DERNIERE, QATAR, ABOU_DABI = 1170, 1171, 1172  # race_id F1DB : Las Vegas, Qatar, Abou Dabi 2026
TAUS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2)  # amendement A1
REMARQUE_QATAR = (
    "Sans la grille : modèle S1, forme récente de l'écurie + place moyenne du pilote en qualif sur ses 5 dernières "
    "courses. Utile pour le podium et les points ; pour la victoire, il ne fait pas mieux qu'un tirage uniforme sur "
    "2025–2026. Lire les victoires comme des ordres de grandeur (±5 points) : Antonelli ≈ 1 chance sur 4, Russell ≈ 1 "
    "sur 6. Committé le 23/11, avant les qualifs ; à comparer avec le pronostic d'après les qualifs, sans conclure sur "
    "une seule course.")


# --------------------------------------------------------------------------- données et modèles

def charger(a_venir: pd.DataFrame | None = None) -> pd.DataFrame:
    """Données du tour 2, plus forme_qualif : place moyenne en qualif du pilote sur ses 5 dernières courses."""
    d = pp.charger(a_venir).sort_values(["date", "race_id"], kind="stable").reset_index(drop=True)
    d["forme_qualif"] = pg._moyenne_glissante_anterieure(d, "pilote", d["qualif"].astype(float), K_QUALIF)
    return d


class Uniforme:
    """Témoin non informatif : victoire 1/n, podium 3/n, points 10/n."""

    def fit(self, d):
        return self

    def proba(self, c, n_tirages, rng):
        n = len(c)
        return {"p_victoire": np.full(n, 1 / n), "p_podium": np.full(n, min(3, n) / n),
                "p_points": np.full(n, min(10, n) / n), "rang_moyen": np.full(n, (n + 1) / 2)}


def variantes():
    return {"U": Uniforme(),
            "S0": pp.PLParEtape(["forme_equipe"], pp.GROUPES_PAR_ETAPE),
            "S1": pp.PLParEtape(["forme_equipe", "forme_qualif"], pp.GROUPES_PAR_ETAPE)}


def retenu() -> str:
    return json.loads((RES / "selection.json").read_text())["decision"]


def tirer_rangs(m: pp.PLParEtape, c: pd.DataFrame, n_tirages: int, rng, delta=None) -> np.ndarray:
    """n_tirages × n : rang d'arrivée de chaque pilote (même tirage par étape que PLParEtape.proba).

    delta (amendement A1) : n_tirages × n, choc ajouté aux log-forces de chaque tirage.
    """
    U = m.utilites(c)[None]  # 1 × G × n
    if delta is not None:
        U = U + delta[:, None, :]
    n = U.shape[2]
    gk = m._groupe_de_letape(n)
    rangs = np.zeros((n_tirages, n), int)
    pris = np.zeros((n_tirages, n), bool)
    lignes = np.arange(n_tirages)
    for k in range(n):
        z = np.where(pris, -np.inf, U[:, gk[k], :] + rng.gumbel(size=(n_tirages, n)))
        choix = z.argmax(1)
        rangs[lignes, choix] = k + 1
        pris[lignes, choix] = True
    return rangs


def calibrer_tau():
    """Amendement A1 : τ du choc d'écurie qui ramène à 1 la dispersion des points sur deux courses au test."""
    d = charger()
    app, ev = d[d.annee <= 2024], d[d.annee >= 2025]
    m = variantes()[retenu()].fit(app)
    bar = np.zeros(40, int)
    bar[1:11] = BAREME
    T, lignes = 3000, []
    for tau in TAUS:
        rng = np.random.default_rng(21)
        n1 = d1 = n2 = d2 = 0.0
        paires = 0
        for _, g in ev.groupby("annee"):
            courses = g.sort_values("date").race_id.unique()
            for a, b in zip(courses[:-1], courses[1:]):
                ca = g[g.race_id == a].reset_index(drop=True)
                cb = g[g.race_id == b].set_index("pilote")
                eq = pd.factorize(ca.equipe)[0]
                de = rng.normal(0, tau, (T, eq.max() + 1))[:, eq]
                pa, pb = bar[tirer_rangs(m, ca, T, rng, de)], bar[tirer_rangs(m, ca, T, rng, de)]
                ok = ca.pilote.isin(cb.index).to_numpy()
                ya = bar[ca.arrivee.to_numpy()]
                yb = np.array([bar[int(cb.arrivee[p])] if p in cb.index else 0 for p in ca.pilote])
                cumul = pa + pb
                n1 += ((ya - pa.mean(0)) ** 2)[ok].sum()
                d1 += pa.var(0)[ok].sum()
                n2 += ((ya + yb - cumul.mean(0)) ** 2)[ok].sum()
                d2 += cumul.var(0)[ok].sum()
                paires += 1
        lignes.append({"tau": tau, "paires": paires, "D_1_course": n1 / d1, "D_2_courses": n2 / d2})
    t = pd.DataFrame(lignes)
    t["retenu"] = (t.D_2_courses - 1).abs() == (t.D_2_courses - 1).abs().min()
    t.to_csv(RES / "calibrage_tau.csv", index=False)
    print(t.round(3).to_string(index=False))
    return float(t.loc[t.retenu, "tau"].iat[0])


# --------------------------------------------------------------------------- sélection et test

def selection():
    d = charger()
    r = []
    for s in SAISONS_SEL:
        app, ev = d[d.annee < s], d[d.annee == s]
        pg.assert_disjoints(app, ev)
        ms = {k: m.fit(app) for k, m in variantes().items()}
        r.append(pp.evaluer(ms, ev)[0])
    r = pd.concat(r)
    RES.mkdir(exist_ok=True)
    r.to_csv(RES / "selection_par_course.csv", index=False)
    dl = deltas(r, [("S1", "S0"), ("S0", "U"), ("S1", "U")], "2022-2024")
    dl.to_csv(RES / "selection_deltas.csv", index=False)
    haut = dl.query("metrique == 'brier3'").set_index("comparaison").ic_haut
    choix = "S1" if haut["S1 - S0"] < 0 else "S0"
    (RES / "selection.json").write_text(json.dumps(
        {"courses": int(r.race_id.nunique()), "decision": choix}, indent=2, ensure_ascii=False))
    print(dl.query("metrique == 'brier3'").round(4).to_string(index=False))
    print(f"\nDécision : {choix}")


def test():
    choix = retenu()
    d = charger()
    app, ev = d[d.annee <= 2024], d[d.annee >= 2025]
    pg.assert_disjoints(app, ev)
    ms = {"U": Uniforme(), choix: variantes()[choix].fit(app), "P2": pp.variantes(("P2",))["P2"].fit(app)}
    r, calib = pp.evaluer(ms, ev)
    r.to_csv(RES / "test_par_course.csv", index=False)
    dl = pd.concat([deltas(r, [(choix, "U"), (choix, "P2")], "2025-2026"),
                    deltas(r[r.annee == 2026], [(choix, "U"), (choix, "P2")], "2026")])
    dl.to_csv(RES / "test_deltas.csv", index=False)
    cal = pp.calibration(calib)
    cal.to_csv(RES / "test_calibration.csv", index=False)
    print(dl.query("metrique == 'brier3'").round(4).to_string(index=False))
    print(cal.query("cible == 'victoire'").round(3).to_string(index=False))


# --------------------------------------------------------------------------- pronostic et saison

def plateau(race_id: int, derniere: int = DERNIERE) -> pd.DataFrame:
    """Les pilotes de la dernière course courue, dans leur écurie, rattachés à la course à venir (grille inconnue)."""
    con = f1.f1db()
    course = pd.read_sql("select id race_id, year annee, date, grand_prix_id gp from race where id = ?",
                         con, params=(race_id,))
    p = pd.read_sql("""select rd.driver_id pilote, rd.driver_number numero, rd.constructor_id equipe,
                              d.abbreviation acronyme
                       from race_data rd join driver d on d.id = rd.driver_id
                       where rd.race_id = ? and rd.type = 'RACE_RESULT'""", con, params=(derniere,))
    return p.assign(**course.iloc[0].to_dict(), grille_num=np.nan, qualif=np.nan)


def modele_et_course(race_id: int, derniere: int = DERNIERE):
    """Modèle retenu ajusté sur toutes les courses antérieures, et lignes de la course à venir."""
    a_venir = plateau(race_id, derniere)
    d = charger(a_venir.drop(columns="acronyme"))
    app = d[(d.date < a_venir.date.iat[0]) & d.arrivee.notna()]
    m = variantes()[retenu()].fit(app)
    c = d[d.race_id == race_id].merge(a_venir[["pilote", "acronyme"]], on="pilote").reset_index(drop=True)
    return m, c, app


def qatar():
    m, c, app = modele_et_course(QATAR)
    nom = retenu()
    p = m.proba(c, N_TIRAGES, np.random.default_rng(QATAR))
    out = c[["acronyme", "equipe", "forme_equipe", "forme_qualif"]].rename(columns={"acronyme": "pilote"})
    for k in ("p_victoire", "p_podium", "p_points", "rang_moyen"):
        out[f"{nom}_{k}"] = p[k]
    out = out.sort_values(f"{nom}_rang_moyen")
    PRONOS.mkdir(exist_ok=True)
    fichier = PRONOS / "2026-11-29-qatar-avant-qualifs.csv"
    out.round(4).to_csv(fichier, index=False)
    # Fiche de la collection `pronostics` de la page de suivi (ArtifactData set, file_path), sans grille.
    doc = {"nom": "Qatar — avant les qualifs", "gp": "qatar", "date_course": "2026-11-29", "statut": "ecrit",
           "ecrit_le": "2026-11-23", "modele": nom, "courses": int(app.race_id.nunique()), "jusqu_au": app.date.max(),
           "remarque": REMARQUE_QATAR,
           "pilotes": [{"pilote": r.pilote, "grille": None, "victoire": round(float(getattr(r, f"{nom}_p_victoire")), 4),
                        "podium": round(float(getattr(r, f"{nom}_p_podium")), 4),
                        "points": round(float(getattr(r, f"{nom}_p_points")), 4)} for r in out.round(4).itertuples()]}
    fichier.with_suffix(".page.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    print(f"Modèle {nom}, ajusté sur {app.race_id.nunique()} courses jusqu'au {app.date.max()}")
    vue = out[["pilote", "equipe"]].assign(**{
        "victoire %": (out[f"{nom}_p_victoire"] * 100).round(1), "podium %": (out[f"{nom}_p_podium"] * 100).round(0),
        "points %": (out[f"{nom}_p_points"] * 100).round(0)})
    print(vue.to_string(index=False))


REMARQUE_ABOU_DABI = (
    "Sans la grille : modèle S1, forme récente de l'écurie + place moyenne du pilote en qualif sur ses 5 dernières "
    "courses, ajusté jusqu'au Qatar. Utile pour le podium et les points ; pour la victoire, il ne fait pas mieux "
    "qu'un tirage uniforme sur 2025–2026 : lire les victoires comme des ordres de grandeur (±5 points). Antonelli ≈ 1 "
    "chance sur 3, Russell ≈ 1 sur 4 ; au-delà de 30 %, S1 a été trop confiant sur 2025–2026. Plateau : "
    "les pilotes du Qatar. Committé le 01/12, avant les essais ; à comparer avec le pronostic d'après les qualifs.")


def abou_dabi():
    """Pronostic d'Abou Dabi sans la grille, même modèle et même forme que celui du Qatar (S1)."""
    m, c, app = modele_et_course(ABOU_DABI, derniere=QATAR)
    nom = retenu()
    p = m.proba(c, N_TIRAGES, np.random.default_rng(ABOU_DABI))
    out = c[["acronyme", "equipe", "forme_equipe", "forme_qualif"]].rename(columns={"acronyme": "pilote"})
    for k in ("p_victoire", "p_podium", "p_points", "rang_moyen"):
        out[f"{nom}_{k}"] = p[k]
    out = out.sort_values(f"{nom}_rang_moyen")
    fichier = PRONOS / "2026-12-06-abu-dhabi-avant-qualifs.csv"
    out.round(4).to_csv(fichier, index=False)
    doc = {"nom": "Abou Dabi — avant les qualifs", "gp": "abu-dhabi", "date_course": "2026-12-06", "statut": "ecrit",
           "ecrit_le": "2026-12-01", "modele": nom, "courses": int(app.race_id.nunique()), "jusqu_au": app.date.max(),
           "remarque": REMARQUE_ABOU_DABI,
           "pilotes": [{"pilote": r.pilote, "grille": None, "victoire": round(float(getattr(r, f"{nom}_p_victoire")), 4),
                        "podium": round(float(getattr(r, f"{nom}_p_podium")), 4),
                        "points": round(float(getattr(r, f"{nom}_p_points")), 4)} for r in out.round(4).itertuples()]}
    fichier.with_suffix(".page.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    print(f"Modèle {nom}, ajusté sur {app.race_id.nunique()} courses jusqu'au {app.date.max()}")
    vue = out[["pilote", "equipe"]].assign(**{
        "victoire %": (out[f"{nom}_p_victoire"] * 100).round(1), "podium %": (out[f"{nom}_p_podium"] * 100).round(0),
        "points %": (out[f"{nom}_p_points"] * 100).round(0)})
    print(vue.to_string(index=False))


def resultats_saison(con) -> pd.DataFrame:
    """Places en Grand Prix 2026 (pilote, écurie, place) pour le départage."""
    return pd.read_sql("""select rd.driver_id pilote, rd.constructor_id equipe, rd.position_number place
                          from race_data rd join race r on r.id = rd.race_id
                          where r.year = 2026 and rd.type = 'RACE_RESULT' and rd.position_number is not null""",
                       con)


def classer(points: np.ndarray, places: np.ndarray, rng) -> np.ndarray:
    """points : T × E ; places : T × E × P (nombre de 1res, 2es…). Renvoie la place finale T × E."""
    T, E = points.shape
    alea = rng.random((T, E))
    final = np.zeros((T, E), int)
    for t in range(T):
        cles = [alea[t]] + [places[t, :, j] for j in range(places.shape[2] - 1, -1, -1)] + [points[t]]
        ordre = np.lexsort(cles)[::-1]  # dernière clé = principale, décroissante
        final[t, ordre] = np.arange(1, E + 1)
    return final


def saison(tau=0.0, toutes_places=False, suffixe="", derniere=DERNIERE, restantes=(QATAR, ABOU_DABI)):
    """Version de la fiche avec les valeurs par défaut ; amendement A1 : tau, toutes_places, suffixe.
    derniere, restantes (01/12) : classement après `derniere`, courses `restantes` simulées."""
    con = f1.f1db()
    m, c, _ = modele_et_course(restantes[0], derniere)  # formes figées avant la 1re course restante
    rng = np.random.default_rng(2026)
    delta = None
    if tau:
        eq = pd.factorize(c.equipe)[0]
        delta = np.random.default_rng(99).normal(0, tau, (N_TIRAGES, eq.max() + 1))[:, eq]  # même choc, 2 courses
    rangs = np.stack([tirer_rangs(m, c, N_TIRAGES, rng, delta) for _ in restantes])  # courses × T × n
    bareme = np.zeros(len(c) + 1, int)
    bareme[1:11] = BAREME
    gagnes = bareme[rangs]  # 2 × T × n
    res = resultats_saison(con)
    P = 26
    sorties = {}
    for niveau, cle, table in (("pilotes", "pilote", "race_driver_standing"),
                               ("constructeurs", "equipe", "race_constructor_standing")):
        col = "driver_id" if niveau == "pilotes" else "constructor_id"
        dep = pd.read_sql(f"select {col} {cle}, points, position_display_order place from {table} "
                          f"where race_id = ? order by place", con, params=(derniere,))
        ids = dep[cle].tolist()
        idx = {x: i for i, x in enumerate(ids)}
        E = len(ids)
        pts = np.tile(dep.points.to_numpy(float), (N_TIRAGES, 1))
        places = np.zeros((N_TIRAGES, E, P), np.int16)
        for x, pl in zip(res[cle], res.place):
            if x in idx and pl <= P:
                places[:, idx[x], int(pl) - 1] += 1
        for j, x in enumerate(c[cle]):
            i = idx[x]
            for course in range(len(restantes)):
                pts[:, i] += gagnes[course, :, j]
                np.add.at(places, (np.arange(N_TIRAGES), i, rangs[course, :, j] - 1), 1)
        final = classer(pts, places, np.random.default_rng(7))
        lignes = []
        for i, x in enumerate(ids):
            dist = np.bincount(final[:, i], minlength=E + 1)[1:] / N_TIRAGES
            lignes.append({cle: x, "points_avant": dep.points.iat[i], "place_avant": int(dep.place.iat[i]),
                           "points_moyens": pts[:, i].mean(),
                           **{f"p_{k + 1}": dist[k] for k in range(E if toutes_places else min(E, 10))}})
        t = pd.DataFrame(lignes)
        if toutes_places:
            t["en_lutte"] = [1 - r[f"p_{r.place_avant}"] >= 0.01 for _, r in t.iterrows()]
        else:
            t["en_lutte"] = [1 - r[f"p_{r.place_avant}"] >= 0.01 if r.place_avant <= 10 else False
                             for _, r in t.iterrows()]
        t.to_csv(RES / f"fin_saison_{niveau}{suffixe}.csv", index=False)
        sorties[niveau] = t
        vue = t[t.place_avant <= 10].copy()
        cols = [f"p_{k}" for k in range(1, 11) if f"p_{k}" in vue]
        vue[cols] = (vue[cols] * 100).round(1)
        print(f"\n{niveau} (% par place finale) :")
        print(vue[[cle, "points_avant", "points_moyens"] + cols].round(1).to_string(index=False))
    return sorties


def pourcent(p: float) -> str:
    """Arrondi au point (amendement A1) : « < 1 » et « > 99 » aux extrémités."""
    return "0" if p == 0 else "< 1" if p < 0.005 else "> 99" if p > 0.995 and p < 1 else str(round(p * 100))


def saison_a1(base="_a1", derniere=DERNIERE, restantes=(QATAR, ABOU_DABI)):
    tau = float(pd.read_csv(RES / "calibrage_tau.csv").query("retenu").tau.iat[0])
    for t, suffixe in ((0.0, f"{base}_sans_choc"), (tau, f"{base}_choc")):
        print(f"\n===== {'sans choc' if t == 0 else f'choc d écurie, τ = {t}'} =====")
        sorties = saison(t, True, suffixe, derniere, restantes)
        for niveau, tab in sorties.items():
            lutte = tab[tab.en_lutte]
            cols = [c for c in tab.columns if c.startswith("p_")]
            print(f"{niveau} en lutte :")
            for _, r in lutte.iterrows():
                places = {int(c[2:]): r[c] for c in cols if r[c] >= 0.005}
                print("  ", r.iloc[0], {k: pourcent(v) for k, v in places.items()})


def noter(fichier: Path):
    """Brier de victoire, podium, points et P(vainqueur) une fois la course dans F1DB."""
    p = pd.read_csv(fichier)
    nom = [c for c in p.columns if c.endswith("_p_victoire")][0].split("_")[0]
    r = pg.charger()
    r = r[(r.date == fichier.stem[:10])]
    if r.empty:
        raise SystemExit("Course pas encore dans F1DB : relancer f1.f1db(maj=True)")
    ab = pd.read_sql("select id pilote, abbreviation from driver", f1.f1db())
    x = p.merge(r.merge(ab, on="pilote")[["abbreviation", "arrivee"]], left_on="pilote", right_on="abbreviation")
    y = x.arrivee.to_numpy()
    ev = {"victoire": y == 1, "podium": y <= 3, "points": y <= 10}
    b = {k: float(np.mean((x[f"{nom}_p_{k}"] - v) ** 2)) for k, v in ev.items()}
    note = {"vainqueur": x.loc[y == 1, "pilote"].iat[0],
            "p_vainqueur": round(float(x.loc[y == 1, f"{nom}_p_victoire"].iat[0]), 4),
            "rho_modele": round(pg.rho(x[f"{nom}_rang_moyen"].rank().to_numpy(), y), 4),
            "brier3": round(float(np.mean(list(b.values()))), 4)}
    print({"modele": nom, **note, **{k: round(v, 4) for k, v in b.items()}})
    # Arrivées et note ajoutées à la fiche de la page (pas de grille ni de témoin P1 : champs laissés vides).
    page = fichier.with_suffix(".page.json")
    if page.exists():
        doc = json.loads(page.read_text())
        arr = dict(zip(r.merge(ab, on="pilote").abbreviation, r.merge(ab, on="pilote").texte.fillna("")))
        for pil in doc["pilotes"]:
            pil["arrivee"] = arr.get(pil["pilote"]) or "non partant"
        doc["note"] = {**note, "rho_grille": None, "brier3_temoin": None}
        doc["statut"] = "note"
        page.write_text(json.dumps(doc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "noter":
        noter(Path(sys.argv[2]))
    else:
        {"abou_dabi": abou_dabi, "saison_abou_dabi": lambda: saison_a1("_apres_qatar", QATAR, (ABOU_DABI,)),
         "selection": selection, "test": test, "qatar": qatar, "saison": saison, "tau": calibrer_tau,
         "saison_a1": saison_a1}[action]()
