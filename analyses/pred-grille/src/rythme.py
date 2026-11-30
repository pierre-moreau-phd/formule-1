"""Tour 4 (amendement 3) : rythme des essais libres et sprint, variables connues avant la course.

Rythme : longs relais d'EL2 (EL1 les week-ends sprint), filtres de degradation-pneus, régression de Huber
par séance, temps = α_pilote + δ_gomme + γ_gomme·âge (amendement 4) ; rythme = écart de α à la médiane, en %.
Sprint : log de la place au classement du sprint (F1DB). Règles : amendement 3 de ../README.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import f1commun as f1

RACINE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RACINE / "analyses" / "degradation-pneus" / "src"))
from degradation import huber, intervalles_neutralises  # noqa: E402

ARCHIVE = RACINE / "data" / "openf1"
GOMMES = ["SOFT", "MEDIUM", "HARD"]
SEUIL = 1.07
RELAIS_MIN = 5
PILOTES_PAR_GOMME = 3
PILOTES_MIN = 10


def lire(annee: int, session_key: int, nom: str) -> pd.DataFrame:
    """Archive brute si la séance y est, sinon l'API (course pas encore archivée)."""
    dossiers = list((ARCHIVE / str(annee)).glob(f"{session_key}-*"))
    if dossiers and (dossiers[0] / f"{nom}.json.gz").exists():
        return pd.read_json(dossiers[0] / f"{nom}.json.gz")
    return f1.openf1(nom, session_key=session_key)


def seance_essais(annee: int) -> pd.DataFrame:
    """Une ligne par Grand Prix : session de la course, séance d'essais retenue, week-end sprint ou non."""
    s = f1.openf1("sessions", year=annee)
    s = s[~s.get("is_cancelled", pd.Series(False, index=s.index)).fillna(False).astype(bool)]
    out = []
    for mk, m in s.groupby("meeting_key"):
        noms = set(m.session_name)
        if "Race" not in noms:
            continue
        sprint = "Sprint" in noms
        voulu = "Practice 1" if sprint else "Practice 2"
        ess = m[m.session_name == voulu]
        course = m[m.session_name == "Race"].iloc[0]
        out.append({"annee": annee, "meeting_key": mk, "sprint": sprint,
                    "date_course": pd.to_datetime(course.date_start, utc=True).date(),
                    "session_course": int(course.session_key),
                    "session_essais": int(ess.session_key.iat[0]) if len(ess) else None})
    return pd.DataFrame(out)


def _hors(m: pd.DataFrame, paires: set) -> pd.Series:
    """Masque des tours dont (pilote, tour) n'est pas dans `paires` (sûr sur un tableau vide)."""
    return pd.Series([(d, l) not in paires for d, l in zip(m["driver_number"], m["lap_number"])], index=m.index, dtype=bool)


def tours_gardes(annee: int, session_key: int) -> pd.DataFrame:
    """Filtres 2, 3, 5, 6 de degradation-pneus ; filtre 4 réduit aux drapeaux rouges ; gommes sèches seules."""
    laps, stints = lire(annee, session_key, "laps"), lire(annee, session_key, "stints")
    if laps.empty or stints.empty:
        return pd.DataFrame()
    laps = laps[laps["lap_duration"].notna()].copy()
    stints = stints[stints["compound"].isin(GOMMES)].copy()
    stints["lap_end"] = stints["lap_end"].fillna(laps["lap_number"].max())
    m = laps.merge(stints[["driver_number", "stint_number", "lap_start", "lap_end", "compound",
                           "tyre_age_at_start"]], on="driver_number")
    m = m[(m["lap_number"] >= m["lap_start"]) & (m["lap_number"] <= m["lap_end"]) & m["tyre_age_at_start"].notna()]
    pit = lire(annee, session_key, "pit")
    entrees = set(zip(pit["driver_number"], pit["lap_number"])) if len(pit) else set()
    m = m[(m["lap_number"] > 1) & (~m["is_pit_out_lap"].fillna(False).astype(bool))]
    m = m[_hors(m, entrees)]
    # Drapeaux rouges : les deux tours de chaque pilote qui commencent après le drapeau sont ôtés.
    rc = lire(annee, session_key, "race_control")
    if len(rc):
        rc = rc.assign(date=pd.to_datetime(rc["date"], utc=True, format="ISO8601"))
        _, rouges = intervalles_neutralises(rc, corrige=True)
        tous = lire(annee, session_key, "laps")
        tous = tous[tous["date_start"].notna()].copy()
        tous["t0"] = pd.to_datetime(tous["date_start"], utc=True, format="ISO8601")
        exclus = set()
        for r in rouges:
            apres = tous[tous["t0"] > r].sort_values("lap_number").groupby("driver_number").head(2)
            exclus |= set(zip(apres["driver_number"], apres["lap_number"]))
        m = m[_hors(m, exclus)]
    m = m.assign(age=m["tyre_age_at_start"] + (m["lap_number"] - m["lap_start"]))
    med = m.groupby("driver_number")["lap_duration"].transform("median")
    m = m[m["lap_duration"] <= SEUIL * med]
    n = m.groupby(["driver_number", "stint_number"])["lap_number"].transform("size")
    m = m[n >= RELAIS_MIN]
    return m[["driver_number", "stint_number", "lap_number", "compound", "age", "lap_duration"]]


def _plan(m: pd.DataFrame, gommes: list):
    """Amendement 4 : temps = α_pilote + δ_gomme + γ_gomme·âge (sans β·tour, non identifiable en essais)."""
    pil = sorted(m["driver_number"].unique())
    cols = [(m["driver_number"] == p).astype(float).to_numpy() for p in pil]
    cols += [(m["compound"] == g).astype(float).to_numpy() for g in gommes[1:]]
    cols += [((m["compound"] == g) * m["age"]).astype(float).to_numpy() for g in gommes]
    return pil, np.column_stack(cols)


def rythme_seance(m: pd.DataFrame) -> pd.Series:
    """driver_number → rythme en % (négatif = plus rapide) ; vide si la séance ne permet pas l'ajustement."""
    vide = pd.Series(dtype=float)
    if m.empty:
        return vide
    pilotes = m.groupby("compound")["driver_number"].nunique()
    gommes = [g for g in GOMMES if pilotes.get(g, 0) >= PILOTES_PAR_GOMME]
    m = m[m["compound"].isin(gommes)]
    if not gommes or m.empty:
        return vide
    pil, X = _plan(m, gommes)
    if np.linalg.matrix_rank(X) < X.shape[1]:
        # Repli : la gomme où le plus de pilotes ont un relais gardé (à égalité, celle qui a le plus de tours).
        cle = m.groupby("compound").agg(p=("driver_number", "nunique"), t=("lap_number", "size"))
        g = cle.sort_values(["p", "t"], ascending=False).index[0]
        m = m[m["compound"] == g]
        pil, X = _plan(m, [g])
        if np.linalg.matrix_rank(X) < X.shape[1]:
            return vide
    if len(pil) < PILOTES_MIN:
        return vide
    alpha = huber(X, m["lap_duration"].to_numpy(float))[: len(pil)]
    r = 100 * (alpha - np.median(alpha)) / m["lap_duration"].median()
    return pd.Series(r, index=pil, name="rythme")


def variables(annees=(2023, 2024, 2025, 2026)) -> pd.DataFrame:
    """Une ligne par (course F1DB, pilote) : rythme, log_sprint, et la séance d'essais utilisée."""
    db = f1.f1db()
    courses = pd.read_sql("select id race_id, year annee, date from race where year >= ?", db, params=(min(annees),))
    courses["date"] = pd.to_datetime(courses["date"]).dt.date
    res = pd.read_sql(
        """select rd.race_id, rd.driver_id pilote, rd.driver_number numero from race_data rd
           join race r on r.id = rd.race_id where rd.type = 'RACE_RESULT' and r.year >= ?""",
        db, params=(min(annees),))
    sprint = pd.read_sql(
        """select rd.race_id, rd.driver_id pilote, rd.position_display_order place from race_data rd
           join race r on r.id = rd.race_id where rd.type = 'SPRINT_RACE_RESULT' and r.year >= ?""",
        db, params=(min(annees),))
    lignes = []
    for a in annees:
        for w in seance_essais(a).itertuples():
            c = courses[(courses.annee == a) & (abs(pd.to_datetime(courses.date) - pd.Timestamp(w.date_course)).dt.days <= 1)]
            if len(c) != 1:
                print(f"⚠️ {a} meeting {w.meeting_key} : {len(c)} course(s) F1DB à ±1 jour, ignoré")
                continue
            rid = int(c.race_id.iat[0])
            r = rythme_seance(tours_gardes(a, w.session_essais)) if w.session_essais else pd.Series(dtype=float)
            p = res[res.race_id == rid].copy()
            p["rythme"] = pd.to_numeric(p.numero, errors="coerce").map(r)
            p = p.assign(sprint_we=w.sprint, session_essais=w.session_essais)
            lignes.append(p)
    v = pd.concat(lignes, ignore_index=True)
    v = v.merge(sprint, on=["race_id", "pilote"], how="left")
    v["log_sprint"] = np.log(v.place)
    return v.drop(columns=["place"])
