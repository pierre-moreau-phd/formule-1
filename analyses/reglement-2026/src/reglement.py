"""Effet du règlement 2026 en qualif, 2025 contre 2026 sur le même circuit — règles : ../README.md.

uv run python analyses/reglement-2026/src/reglement.py [fiche|a2]
Écrit results/mesures.csv (circuit × année), results/ecarts.csv (circuit), results/synthese.csv ;
avec « a2 » (amendement A2 : tours figés écartés, tracé sur la médiane des tours, meilleur tour le plus proche),
les mêmes fichiers dans results/a2/.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[3]
ARCHIVE = RACINE / "data" / "openf1"
SORTIE = Path(__file__).resolve().parents[1] / "results"
ANNEES = (2025, 2026)
TOP = 10
TOL_TOUR = 0.005  # s, pour retrouver le meilleur tour officiel dans `laps`
SEUIL_GAZ = 98
TOL_LONGUEUR = 1.5  # %
MIN_PILOTES_M3 = 5
B = 10_000
GRAINE = 20261124
NIVEAU = 1 - 0.05 / 3
FIGE = 5  # amendement A2 : mesures identiques de suite qui signalent une télémétrie figée
CANAUX = ["speed", "rpm", "n_gear", "throttle"]


def lire(dossier, nom):
    return pd.read_json(dossier / f"{nom}.json.gz")


def qualifs(annee):
    """{circuit: dossier} des qualifs de Grand Prix (les qualifs sprint finissent par -sprint-qualifying)."""
    out = {}
    for d in sorted((ARCHIVE / str(annee)).glob("*-qualifying")):
        circuit = d.name.split("-", 1)[1].removesuffix("-qualifying")
        if not circuit.endswith("-sprint"):
            out[circuit] = d
    return out


def humide(dossier):
    s = lire(dossier, "stints")
    return bool(len(s) and s["compound"].isin(["INTERMEDIATE", "WET"]).any())


def classement(dossier):
    """Position, numéro et meilleur temps officiel (toutes phases) des pilotes classés."""
    r = lire(dossier, "session_result")
    r["meilleur"] = r["duration"].apply(
        lambda v: min((x for x in v if x is not None and x == x), default=np.nan) if isinstance(v, list) else v)
    r["position"] = pd.to_numeric(r["position"], errors="coerce")  # « RT » et autres textes → non classé
    return r[r["position"].notna()].sort_values("position")[["position", "driver_number", "meilleur"]]


def telemetrie_tour(dossier, laps, numero, temps, plus_proche=False):
    """Télémétrie du tour dont la durée égale le meilleur temps officiel du pilote ; None si introuvable.

    plus_proche (A2) : parmi les tours à 0,005 s près, celui dont la durée est la plus proche (sinon le premier).
    """
    if laps.empty:  # OpenF1 n'a pas les tours de certaines séances (Bakou 2025)
        return None
    l = laps[(laps["driver_number"] == numero) & ((laps["lap_duration"] - temps).abs() <= TOL_TOUR)
             & laps["date_start"].notna()]
    fichier = dossier / "car_data" / f"{int(numero):02d}.json.gz"
    if l.empty or not fichier.exists():
        return None
    if plus_proche:
        l = l.loc[[(l["lap_duration"] - temps).abs().idxmin()]]
    t0 = pd.to_datetime(l["date_start"].iat[0], utc=True, format="ISO8601")
    t1 = t0 + pd.to_timedelta(float(l["lap_duration"].iat[0]), unit="s")
    c = pd.read_json(fichier)
    c["date"] = pd.to_datetime(c["date"], utc=True, format="ISO8601")
    c = c[(c["date"] >= t0) & (c["date"] <= t1)].sort_values("date")
    return c if len(c) > 20 else None


def perte_pleins_gaz(c):
    """Somme des baisses de vitesse entre mesures consécutives à pleins gaz (≥ 98 %) et sans frein."""
    gaz = (c["throttle"].to_numpy() >= SEUIL_GAZ) & (c["brake"].to_numpy() == 0)
    v = c["speed"].to_numpy(float)
    paire = gaz[:-1] & gaz[1:]
    return float(np.clip(v[:-1] - v[1:], 0, None)[paire].sum())


def corrompu(c):
    """A2 : au moins FIGE mesures identiques de suite sur les quatre canaux, ou vitesse toujours nulle."""
    if c["speed"].max() == 0:
        return True
    meme = (c[CANAUX].diff().abs().sum(axis=1) == 0).to_numpy()[1:]
    serie = 0
    for m in meme:
        serie = serie + 1 if m else 0
        if serie >= FIGE - 1:
            return True
    return False


def longueur(c):
    """Distance du tour en m (intégrale trapèze de la vitesse)."""
    t = (c["date"] - c["date"].iat[0]).dt.total_seconds().to_numpy()
    v = c["speed"].to_numpy(float) / 3.6
    return float(np.sum((v[1:] + v[:-1]) / 2 * np.diff(t)))


def mesurer(dossier, a2=False):
    cl = classement(dossier)
    laps = lire(dossier, "laps")
    top = cl.head(TOP)
    m1 = float(cl["meilleur"].min())
    if laps.empty:
        m2 = np.nan
    else:
        st = laps[laps["driver_number"].isin(top["driver_number"])].groupby("driver_number")["st_speed"].max()
        m2 = float(st.median())
    pertes, lg, longueurs, figes = [], np.nan, [], 0
    for r in top.itertuples():
        c = telemetrie_tour(dossier, laps, r.driver_number, r.meilleur, plus_proche=a2)
        if c is None:
            continue
        if a2 and corrompu(c):
            figes += 1
            continue
        pertes.append(perte_pleins_gaz(c))
        longueurs.append(longueur(c))
        if np.isnan(lg) and r.meilleur == m1:
            lg = longueur(c)
    if a2:  # tracé contrôlé sur la médiane des tours gardés
        lg = float(np.median(longueurs)) if longueurs else np.nan
    m3 = float(np.median(pertes)) if len(pertes) >= MIN_PILOTES_M3 else np.nan
    return {"m1_pole_s": m1, "m2_vitesse_kmh": m2, "m3_perte_kmh": m3, "m3_pilotes": len(pertes),
            "tours_figes": figes, "longueur_m": lg, "humide": humide(dossier),
            "date": laps["date_start"].dropna().min() if not laps.empty else None}


def ic(v, rng):
    v = np.asarray(v, float)
    moy = v[rng.integers(0, len(v), size=(B, len(v)))].mean(axis=1)
    a = (1 - NIVEAU) / 2
    return float(v.mean()), float(np.quantile(moy, a)), float(np.quantile(moy, 1 - a))


def main(version="fiche"):
    a2 = version == "a2"
    sortie = SORTIE / "a2" if a2 else SORTIE
    sortie.mkdir(parents=True, exist_ok=True)
    q = {a: qualifs(a) for a in ANNEES}
    communs = sorted(set(q[2025]) & set(q[2026]))
    lignes = [{"circuit": c, "annee": a, **mesurer(q[a][c], a2)} for c in communs for a in ANNEES]
    m = pd.DataFrame(lignes)
    if not a2:  # colonnes ajoutées par A2, absentes de la version de la fiche
        m = m.drop(columns=["tours_figes", "date"])
    m.to_csv(sortie / "mesures.csv", index=False)

    w = m.pivot(index="circuit", columns="annee")
    e = pd.DataFrame(index=w.index)
    e["humide"] = w["humide"][2025] | w["humide"][2026]
    e["ecart_longueur_pct"] = 100 * (w["longueur_m"][2026] / w["longueur_m"][2025] - 1)
    # Amendement A1 : longueur manquante une année = tracé invérifiable = circuit exclu.
    e["trace_modifie"] = (e["ecart_longueur_pct"].abs() > TOL_LONGUEUR) | e["ecart_longueur_pct"].isna()
    e["garde"] = ~e["humide"] & ~e["trace_modifie"]
    e["d_m1_pct"] = 100 * (w["m1_pole_s"][2026] / w["m1_pole_s"][2025] - 1)
    e["d_m2_kmh"] = w["m2_vitesse_kmh"][2026] - w["m2_vitesse_kmh"][2025]
    e["d_m3_kmh"] = w["m3_perte_kmh"][2026] - w["m3_perte_kmh"][2025]
    e["m3_2025"], e["m3_2026"] = w["m3_perte_kmh"][2025], w["m3_perte_kmh"][2026]
    e.to_csv(sortie / "ecarts.csv")

    rng = np.random.default_rng(GRAINE)
    g = e[e["garde"]]
    synth = []
    for col, nom in (("d_m1_pct", "M1 pole (%)"), ("d_m2_kmh", "M2 vitesse de pointe (km/h)"),
                     ("d_m3_kmh", "M3 perte à pleins gaz (km/h/tour)")):
        v = g[col].dropna()
        moy, bas, haut = ic(v, rng)
        synth.append({"mesure": nom, "circuits": len(v), "ecart_moyen": moy, "ic983_bas": bas, "ic983_haut": haut,
                      "lecture": "changé en 2026" if bas > 0 or haut < 0 else "pas de différence détectée"})
    v25 = g["m3_2025"].dropna()
    synth.append({"mesure": "M3 en 2025 seul (référence)", "circuits": len(v25), "ecart_moyen": float(v25.mean()),
                  "ic983_bas": np.nan, "ic983_haut": np.nan, "lecture": "descriptif"})
    if a2:  # descriptif : avant et après Miami 2026 (changement des règles d'énergie)
        d26 = pd.to_datetime(w["date"][2026], utc=True, format="ISO8601")
        avant = d26 < d26["miami"]
        for nom, masque in (("avant Miami", avant), ("depuis Miami", ~avant)):
            v = g.loc[g.index.isin(d26.index[masque]), "d_m3_kmh"].dropna()
            synth.append({"mesure": f"M3 {nom} (descriptif)", "circuits": len(v), "ecart_moyen": float(v.mean()),
                          "ic983_bas": np.nan, "ic983_haut": np.nan, "lecture": " ".join(v.index)})
    s = pd.DataFrame(synth)
    s.to_csv(sortie / "synthese.csv", index=False)
    print(f"{len(communs)} circuits communs ; exclus humides : {e.index[e['humide']].tolist()} ; "
          f"tracé modifié : {e.index[e['trace_modifie'] & ~e['humide']].tolist()}")
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "fiche")
