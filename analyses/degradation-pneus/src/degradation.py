"""Dégradation des pneus par gomme et âge — calcul conforme à la fiche (../README.md).

uv run python analyses/degradation-pneus/src/degradation.py
Écrit results/gamma_par_course.csv, filtres.csv, q1.csv, q2.csv, sensibilite.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[3]
ARCHIVE = RACINE / "data" / "openf1"
SORTIE = Path(__file__).resolve().parents[1] / "results"
GOMMES = ["SOFT", "MEDIUM", "HARD"]
SAISONS = [2023, 2024, 2025, 2026]
B = 10_000
GRAINE = 20261123

VARIANTES = {  # nom : (seuil du filtre 5, tours ôtés en début de relais, robuste)
    "base": (1.07, 0, False),
    "sans_2_premiers": (1.07, 2, False),
    "seuil_105": (1.05, 0, False),
    "huber": (1.07, 0, True),
}


# --------------------------------------------------------------------------- données

def courses():
    """Dossiers des Grands Prix archivés (sprints exclus : leurs dossiers finissent par -sprint)."""
    return sorted(d for an in SAISONS for d in (ARCHIVE / str(an)).glob("*-race") if d.is_dir())


def lire(dossier, nom):
    return pd.read_json(dossier / f"{nom}.json.gz")


def intervalles_neutralises(rc):
    """[début, fin] des voitures de sécurité et VSC, et instants des drapeaux rouges (filtre 4)."""
    rc = rc.sort_values("date").reset_index(drop=True)
    msg = rc["message"].fillna("").str.upper()
    t = pd.to_datetime(rc["date"], utc=True)
    fin_course = pd.Timestamp.max.tz_localize("UTC")
    intervalles, rouges = [], []
    for i, m in msg.items():
        if m == "RED FLAG" or (rc.at[i, "flag"] == "RED"):
            rouges.append(t[i])
            continue
        if "DEPLOYED" not in m:
            continue
        vsc = "VIRTUAL" in m or m.startswith("VSC")
        if not vsc and "SAFETY CAR DEPLOYED" not in m:
            continue
        suite = msg[i + 1:]
        fins = suite[suite.str.contains("ENDING")] if vsc else suite[suite.str.contains("SAFETY CAR IN THIS LAP")]
        fin = t[fins.index[0]] if len(fins) else fin_course
        intervalles.append((t[i], fin))
    return intervalles, sorted(set(rouges))


def tours_propres(dossier, seuil=1.07, debut_releve=0):
    """Applique les filtres 1 à 6. Renvoie (tours gardés, effectifs par étape) ; None si course humide."""
    stints = lire(dossier, "stints")
    eff = {}
    if stints["compound"].isin(["INTERMEDIATE", "WET"]).any():
        return None, {"humide": True}
    laps = lire(dossier, "laps")
    eff["0_tours"] = len(laps)

    # Filtre 2 : chrono présent, relais avec gomme sèche connue.
    laps = laps[laps["lap_duration"].notna()].copy()
    stints = stints[stints["compound"].isin(GOMMES)].copy()
    stints["lap_end"] = stints["lap_end"].fillna(laps["lap_number"].max())
    m = laps.merge(stints[["driver_number", "stint_number", "lap_start", "lap_end", "compound",
                           "tyre_age_at_start"]], on="driver_number")
    m = m[(m["lap_number"] >= m["lap_start"]) & (m["lap_number"] <= m["lap_end"])]
    m = m[m["tyre_age_at_start"].notna()]
    eff["2_chrono_gomme"] = len(m)

    # Filtre 3 : tour 1, tours de sortie et d'entrée des stands.
    pit = lire(dossier, "pit")
    entrees = set(zip(pit["driver_number"], pit["lap_number"])) if len(pit) else set()
    m = m[(m["lap_number"] > 1) & (~m["is_pit_out_lap"].fillna(False).astype(bool))]
    m = m[[(d, l) not in entrees for d, l in zip(m["driver_number"], m["lap_number"])]]
    eff["3_hors_t1_stands"] = len(m)

    # Filtre 4 : neutralisations, par horodatage. Un tour sans horodatage ne peut pas être vérifié : exclu.
    eff["4a_sans_horodatage"] = int(m["date_start"].isna().sum())
    m = m[m["date_start"].notna()].copy()
    m["t0"] = pd.to_datetime(m["date_start"], utc=True, format="ISO8601")
    m["t1"] = m["t0"] + pd.to_timedelta(m["lap_duration"], unit="s")
    intervalles, rouges = intervalles_neutralises(lire(dossier, "race_control"))
    tous = lire(dossier, "laps")
    tous = tous[tous["date_start"].notna()].copy()
    tous["t0"] = pd.to_datetime(tous["date_start"], utc=True, format="ISO8601")
    tous["t1"] = tous["t0"] + pd.to_timedelta(tous["lap_duration"].fillna(0), unit="s")
    exclus = set()
    for a, b in intervalles:
        touches = tous[(tous["t0"] < b) & (tous["t1"] > a)]
        for d, l in zip(touches["driver_number"], touches["lap_number"]):
            exclus |= {(d, l), (d, l + 1)}
    for r in rouges:
        apres = tous[tous["t0"] > r].sort_values("lap_number").groupby("driver_number").head(2)
        exclus |= set(zip(apres["driver_number"], apres["lap_number"]))
    m = m[[(d, l) not in exclus for d, l in zip(m["driver_number"], m["lap_number"])]]
    eff["4_hors_neutralisations"] = len(m)

    # Option de sensibilité : ôter les premiers tours de chaque relais.
    m["age"] = m["tyre_age_at_start"] + (m["lap_number"] - m["lap_start"])
    if debut_releve:
        m = m[m["lap_number"] - m["lap_start"] >= debut_releve]

    # Filtre 5 : 107 % (ou 105 %) de la médiane du pilote.
    med = m.groupby("driver_number")["lap_duration"].transform("median")
    m = m[m["lap_duration"] <= seuil * med]
    eff["5_seuil"] = len(m)

    # Filtre 6 : relais d'au moins 5 tours propres.
    n = m.groupby(["driver_number", "stint_number"])["lap_number"].transform("size")
    m = m[n >= 5]
    eff["6_relais_5"] = len(m)
    return m[["driver_number", "stint_number", "lap_number", "compound", "age", "lap_duration"]], eff


# --------------------------------------------------------------------------- modèle

def huber(X, y, k=1.345, iters=50):
    """Régression de Huber par moindres carrés repondérés (échelle : MAD des résidus)."""
    w = np.ones(len(y))
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(iters):
        r = y - X @ beta
        s = np.median(np.abs(r - np.median(r))) / 0.6745 or 1e-9
        u = np.abs(r / s)
        w = np.where(u <= k, 1.0, k / u)
        sw = np.sqrt(w)
        nouveau = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
        if np.max(np.abs(nouveau - beta)) < 1e-8:
            return nouveau
        beta = nouveau
    return beta


def ajuster(m, robuste=False):
    """temps = α_pilote + δ_gomme + γ_gomme·âge + β·tour. Renvoie ({gomme: (γ, pilotes, tours)}, β) ou None."""
    # Une gomme n'est estimée que si au moins 3 pilotes y ont un relais gardé ; ses tours sont ôtés sinon.
    pilotes = m.groupby("compound")["driver_number"].nunique()
    gardees = [g for g in GOMMES if pilotes.get(g, 0) >= 3]
    m = m[m["compound"].isin(gardees)]
    if not gardees or m.empty:
        return None
    pil = sorted(m["driver_number"].unique())
    cols = [(m["driver_number"] == p).astype(float).to_numpy() for p in pil]
    cols += [(m["compound"] == g).astype(float).to_numpy() for g in gardees[1:]]
    cols += [((m["compound"] == g) * m["age"]).astype(float).to_numpy() for g in gardees]
    cols.append(m["lap_number"].astype(float).to_numpy())
    X = np.column_stack(cols)
    y = m["lap_duration"].to_numpy(float)
    if np.linalg.matrix_rank(X) < X.shape[1]:
        return None
    coef = huber(X, y) if robuste else np.linalg.lstsq(X, y, rcond=None)[0]
    i0 = len(pil) + len(gardees) - 1
    res = {}
    for j, g in enumerate(gardees):
        sous = m[m["compound"] == g]
        res[g] = (coef[i0 + j], sous["driver_number"].nunique(), len(sous))
    return res, coef[-1]


def gammas(variante):
    seuil, debut, robuste = VARIANTES[variante]
    lignes, filtres = [], []
    for d in courses():
        saison = int(d.parent.name)
        cle, circuit = d.name.split("-", 1)
        circuit = circuit.removesuffix("-race")
        m, eff = tours_propres(d, seuil, debut)
        filtres.append({"saison": saison, "circuit": circuit, "session_key": int(cle), **eff})
        if m is None:
            continue
        r = ajuster(m, robuste)
        if r is None:
            filtres[-1]["ecartee_rang"] = True
            continue
        res, beta = r
        for g, (gam, npil, ntours) in res.items():
            lignes.append({"saison": saison, "circuit": circuit, "session_key": int(cle), "gomme": g,
                           "gamma": gam, "beta": beta, "pilotes": npil, "tours": ntours})
    return pd.DataFrame(lignes), pd.DataFrame(filtres)


# --------------------------------------------------------------------------- questions

def ic_moyenne(valeurs, niveau, rng):
    v = np.asarray(valeurs, float)
    tirages = rng.integers(0, len(v), size=(B, len(v)))
    moy = v[tirages].mean(axis=1)
    a = (1 - niveau) / 2
    return v.mean(), np.quantile(moy, a), np.quantile(moy, 1 - a)


def q1(g, rng):
    lignes = []
    for saison in SAISONS + ["2023-2026"]:
        sous = g if saison == "2023-2026" else g[g["saison"] == saison]
        for gomme in GOMMES:
            v = sous.loc[sous["gomme"] == gomme, "gamma"]
            if len(v) < 2:
                continue
            moy, bas, haut = ic_moyenne(v, 0.95, rng)
            lignes.append({"saison": saison, "gomme": gomme, "courses": len(v), "moyenne": moy,
                           "ic95_bas": bas, "ic95_haut": haut, "mediane": v.median()})
    return pd.DataFrame(lignes)


def q2(g, rng):
    lignes = []
    for gomme in GOMMES:
        a = g[(g["gomme"] == gomme) & (g["saison"] == 2025)].set_index("circuit")["gamma"]
        b = g[(g["gomme"] == gomme) & (g["saison"] == 2026)].set_index("circuit")["gamma"]
        commun = a.index.intersection(b.index)
        delta = (b[commun] - a[commun])
        if len(delta) < 2:
            continue
        moy, bas, haut = ic_moyenne(delta, 1 - 0.05 / 3, rng)
        lignes.append({"gomme": gomme, "circuits": len(delta), "delta_2026_2025": moy,
                       "ic983_bas": bas, "ic983_haut": haut,
                       "lecture": "changé en 2026" if (bas > 0 or haut < 0) else "pas de différence détectée",
                       "circuits_liste": " ".join(sorted(commun))})
    return pd.DataFrame(lignes)


def main():
    SORTIE.mkdir(exist_ok=True)
    sens = []
    for variante in VARIANTES:
        rng = np.random.default_rng(GRAINE)
        g, f = gammas(variante)
        r1, r2 = q1(g, rng), q2(g, rng)
        if variante == "base":
            g.to_csv(SORTIE / "gamma_par_course.csv", index=False)
            f.to_csv(SORTIE / "filtres.csv", index=False)
            r1.to_csv(SORTIE / "q1.csv", index=False)
            r2.to_csv(SORTIE / "q2.csv", index=False)
        for _, l in r1[r1["saison"] == "2023-2026"].iterrows():
            sens.append({"variante": variante, "question": "Q1 2023-2026", "gomme": l["gomme"],
                         "estimation": l["moyenne"], "bas": l["ic95_bas"], "haut": l["ic95_haut"]})
        for _, l in r2.iterrows():
            sens.append({"variante": variante, "question": "Q2 Δ 2026-2025", "gomme": l["gomme"],
                         "estimation": l["delta_2026_2025"], "bas": l["ic983_bas"], "haut": l["ic983_haut"]})
        print(f"{variante} : {g['session_key'].nunique()} courses, {len(g)} estimations")
    pd.DataFrame(sens).to_csv(SORTIE / "sensibilite.csv", index=False)


if __name__ == "__main__":
    main()
