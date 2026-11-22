"""Prédiction de l'ordre d'arrivée depuis la grille : données F1DB, forme, Plackett–Luce.

Règles : ../README.md (fiche pré-enregistrée du 22/11/2026).
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import spearmanr

import f1commun as f1

KS = (3, 5, 10)
TAILLE_MAX = 26  # plus grand plateau d'une course 2014–2026, avec marge


def charger(annee_min: int = 2014) -> pd.DataFrame:
    """Une ligne par (course, pilote parti). Colonnes : grille et arrivee = rangs 1..n parmi les partants."""
    d = pd.read_sql(
        """
        select r.id race_id, r.year annee, r.round manche, r.date, r.grand_prix_id gp,
               rd.driver_id pilote, rd.driver_number numero, rd.constructor_id equipe,
               rd.position_display_order ordre, rd.position_number classe,
               rd.position_text texte, rd.race_grid_position_number grille_num,
               rd.race_grid_position_text grille_txt, rd.race_qualification_position_number qualif
        from race_data rd join race r on r.id = rd.race_id
        where rd.type = 'RACE_RESULT' and r.year >= ?
        """,
        f1.f1db(),
        params=(annee_min,),
    )
    n_brut = len(d)
    partant = (d.texte != "DNS") & d.grille_txt.notna()
    d = d[partant].copy()
    # Départ des stands : derrière toutes les voitures parties de la grille, dans l'ordre des qualifs.
    cle = np.where(d.grille_num.notna(), d.grille_num, 1000 + d.qualif.fillna(99))
    d["cle_grille"] = cle
    d["grille"] = d.groupby("race_id").cle_grille.rank(method="first").astype(int)
    d["arrivee"] = d.groupby("race_id").ordre.rank(method="first").astype(int)
    d["arrive"] = d.classe.notna()
    d["n_partants"] = d.groupby("race_id").pilote.transform("size")
    d = d.sort_values(["date", "race_id", "arrivee"]).reset_index(drop=True)
    d.attrs["exclus"] = int(n_brut - len(d))
    return d.drop(columns=["cle_grille"])


def _moyenne_glissante_anterieure(d: pd.DataFrame, cle: str, valeur: pd.Series, k: int) -> pd.Series:
    """Moyenne des k dernières valeurs non manquantes de `cle`, strictement avant la course courante."""
    out = pd.Series(np.nan, index=d.index)
    for _, idx in d.groupby(cle).groups.items():
        v = valeur.loc[idx]  # déjà dans l'ordre chronologique
        m = v.dropna().rolling(k, min_periods=1).mean()
        out.loc[idx] = m.reindex(v.index).ffill().shift(1).values
    return out


def ajouter_forme(d: pd.DataFrame, k: int) -> pd.DataFrame:
    """Forme équipe (place moyenne des voitures classées) et pilote (places gagnées), courses antérieures seules."""
    d = d.copy()
    # Équipe : une valeur par (équipe, course), puis fenêtre sur les k dernières courses avec une voiture classée.
    eq = (
        d.assign(v=d.arrivee.where(d.arrive))
        .groupby(["equipe", "race_id"], sort=False)
        .agg(date=("date", "first"), v=("v", "mean"))
        .reset_index()
        .sort_values(["date", "race_id"])
        .reset_index(drop=True)
    )
    eq["forme_equipe"] = _moyenne_glissante_anterieure(eq, "equipe", eq.v, k)
    d = d.merge(eq[["equipe", "race_id", "forme_equipe"]], on=["equipe", "race_id"], how="left")
    gain = (d.grille - d.arrivee).where(d.arrive)
    d["forme_pilote"] = _moyenne_glissante_anterieure(d, "pilote", gain, k)
    return d


def assert_disjoints(*blocs: pd.DataFrame) -> None:
    ids = [set(b.race_id) for b in blocs]
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            assert not ids[i] & ids[j], f"blocs {i} et {j} partagent des courses"


# --- Plackett–Luce -------------------------------------------------------------------------

class PlackettLuce:
    """log-force u = X·θ ; X = log(grille) seul (R1) ou avec la forme (R2), standardisé sur l'ajustement."""

    def __init__(self, avec_forme: bool):
        self.cols = ["log_grille"] + (["forme_equipe", "forme_pilote"] if avec_forme else [])

    def _x(self, d: pd.DataFrame) -> np.ndarray:
        x = d.assign(log_grille=np.log(d.grille))[self.cols].astype(float)
        x = x.fillna(self.moy_)  # débutant ou nouvelle écurie : moyenne de l'ajustement
        return ((x - self.moy_) / self.ect_).to_numpy()

    def _matrices(self, d: pd.DataFrame):
        """Courses empilées (n_courses × TAILLE_MAX), lignes rangées dans l'ordre d'arrivée."""
        d = d.sort_values(["race_id", "arrivee"])
        x = self._x(d)
        courses = d.race_id.to_numpy()
        _, debut, taille = np.unique(courses, return_index=True, return_counts=True)
        X = np.zeros((len(debut), TAILLE_MAX, x.shape[1]))
        masque = np.zeros((len(debut), TAILLE_MAX), bool)
        for c, (a, n) in enumerate(zip(debut, taille)):
            X[c, :n] = x[a : a + n]
            masque[c, :n] = True
        return X, masque

    def fit(self, d: pd.DataFrame) -> "PlackettLuce":
        x = d.assign(log_grille=np.log(d.grille))[self.cols].astype(float)
        self.moy_, self.ect_ = x.mean(), x.std()
        X, masque = self._matrices(d)

        def nll(theta):
            u = np.where(masque, X @ theta, -np.inf)
            # log Σ_{j≥k} exp(u_j), cumul inversé ; les cases de bourrage (-inf - -inf) sont masquées
            lse = np.logaddexp.accumulate(u[:, ::-1], axis=1)[:, ::-1]
            with np.errstate(invalid="ignore"):
                return -np.sum(np.where(masque, u - lse, 0.0))

        self.theta_ = minimize(nll, np.zeros(X.shape[2]), method="L-BFGS-B").x
        return self

    def force(self, d: pd.DataFrame) -> np.ndarray:
        return self._x(d) @ self.theta_


def tirages_pl(u: np.ndarray, n: int, rng: np.random.Generator) -> np.ndarray:
    """Rangs simulés (n × pilotes), 1 = vainqueur, par l'astuce de Gumbel."""
    g = u[None, :] + rng.gumbel(size=(n, len(u)))
    return np.argsort(np.argsort(-g, axis=1), axis=1) + 1


# --- Métriques par course ---------------------------------------------------------------------

def rho(pred_rang: np.ndarray, arrivee: np.ndarray) -> float:
    return float(spearmanr(pred_rang, arrivee).statistic)


def proba(u: np.ndarray, n: int, rng) -> dict:
    r = tirages_pl(u, n, rng)
    return {
        "p_victoire": np.exp(u - np.logaddexp.reduce(u)),
        "p_podium": (r <= 3).mean(0),
        "p_points": (r <= 10).mean(0),
    }


def bootstrap_delta(a: np.ndarray, b: np.ndarray, n_boot: int = 10_000, seed: int = 0):
    """Δ moyen (a − b) apparié par course, IC à 95 % par percentiles."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    deltas = (a - b)[idx].mean(1)
    return float((a - b).mean()), *np.percentile(deltas, [2.5, 97.5]).tolist()
