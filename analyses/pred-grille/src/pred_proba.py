"""Tour 2 : probabilités de victoire, podium et points. Plackett–Luce à coefficients par étape.

Règles : amendement 1 de ../README.md (22/11/2026).
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

import f1commun as f1
import pred_grille as pg

K_FORME = 5
ECART_MAX = 5.0  # % du meilleur temps de qualif
FILIATION = {
    "lotus-f1": "enstone", "renault": "enstone", "alpine": "enstone",
    "sauber": "hinwil", "alfa-romeo": "hinwil", "kick-sauber": "hinwil", "audi": "hinwil",
    "toro-rosso": "faenza", "alphatauri": "faenza", "rb": "faenza", "racing-bulls": "faenza",
    "force-india": "silverstone", "racing-point": "silverstone", "aston-martin": "silverstone",
    "marussia": "banbury", "manor": "banbury",
}
GROUPES_PAR_ETAPE = ((1, 1), (2, 2), (3, 3), (4, 10), (11, 99))
GROUPE_UNIQUE = ((1, 99),)


def charger(a_venir: pd.DataFrame | None = None) -> pd.DataFrame:
    """Données du tour 1, avec les deux corrections de l'amendement 1.

    `a_venir` : lignes d'une course pas encore courue (race_id, annee, date, gp, pilote, numero, equipe,
    grille_num, qualif), ajoutées pour calculer leur grille et leur forme ; arrivee reste vide.
    """
    d = pg.charger()
    if a_venir is not None:
        d = d[~d.race_id.isin(a_venir.race_id)]  # répétition à blanc sur une course déjà courue
        d = pd.concat([d, a_venir.assign(arrive=False, grille_txt="pronostic")], ignore_index=True)
    numero = pd.to_numeric(d.numero, errors="coerce").fillna(0)
    # Départ des stands : derrière la grille, par qualif puis numéro de voiture (clé extérieure à la course).
    cle = np.where(d.grille_num.notna(), d.grille_num, 1000 + d.qualif.fillna(99) + numero / 1000)
    d["grille"] = d.assign(c=cle).groupby("race_id").c.rank(method="first").astype(int)
    # Tour 3 : écart du meilleur temps de qualif (Q1/Q2/Q3) au meilleur de la séance, en %, plafonné.
    q = pd.read_sql(
        """select rd.race_id, rd.driver_id pilote,
                  min(coalesce(rd.qualifying_time_millis, 1e12), coalesce(rd.qualifying_q1_millis, 1e12),
                      coalesce(rd.qualifying_q2_millis, 1e12), coalesce(rd.qualifying_q3_millis, 1e12)) t
           from race_data rd where rd.type = 'QUALIFYING_RESULT'""", f1.f1db())
    q.loc[q.t >= 1e12, "t"] = np.nan
    d = d.merge(q, on=["race_id", "pilote"], how="left")
    if "meilleur_qualif_ms" in d:  # course à venir : temps lus dans OpenF1
        d["t"] = d.meilleur_qualif_ms.combine_first(d.t)
    ecart = 100 * (d.t / d.groupby("race_id").t.transform("min") - 1)
    d["ecart_qualif"] = ecart.clip(upper=ECART_MAX).fillna(ECART_MAX)
    lignee = d.equipe.map(FILIATION).fillna(d.equipe)
    f = pg.ajouter_forme(d.assign(equipe=lignee), K_FORME)
    d["forme_equipe"] = f.forme_equipe.to_numpy()
    return d


class PLParEtape:
    """Plackett–Luce où le coefficient dépend de la place attribuée (groupes d'étapes)."""

    def __init__(self, cols, groupes, demi_vie=None, communs=()):
        # communs (tour 4) : variables à un seul coefficient, le même à toutes les étapes.
        self.cols, self.groupes, self.demi_vie, self.communs = list(cols), groupes, demi_vie, tuple(communs)

    def _x(self, d):
        x = d.assign(log_grille=np.log(d.grille))[self.cols].astype(float).fillna(self.moy_)
        return ((x - self.moy_) / self.ect_).to_numpy()

    def _groupe_de_letape(self, n):
        g = np.empty(n, int)
        for i, (a, b) in enumerate(self.groupes):
            g[a - 1 : min(b, n)] = i
        return g

    def fit(self, d, saison_notee=None):
        x = d.assign(log_grille=np.log(d.grille))[self.cols].astype(float)
        if x.isna().all().any():
            raise ValueError(f"Variable jamais observée à l'ajustement : {x.columns[x.isna().all()].tolist()}")
        self.moy_, self.ect_ = x.mean(), x.std()
        d = d.sort_values(["race_id", "arrivee"])
        xs = self._x(d)
        _, debut, taille = np.unique(d.race_id.to_numpy(), return_index=True, return_counts=True)
        N, F, G = pg.TAILLE_MAX, len(self.cols), len(self.groupes)
        X = np.zeros((len(debut), N, F))
        masque = np.zeros((len(debut), N), bool)
        for c, (a, n) in enumerate(zip(debut, taille)):
            X[c, :n], masque[c, :n] = xs[a : a + n], True
        gk = self._groupe_de_letape(N)
        poids = np.ones(len(debut))
        if self.demi_vie:  # tour 3 : poids 0,5^(âge / demi-vie), âge = saison notée − saison de la course
            s = saison_notee or int(d.annee.max()) + 1
            poids = 0.5 ** ((s - d.annee.to_numpy()[debut]) / self.demi_vie)

        ie = [i for i, c in enumerate(self.cols) if c not in self.communs]
        ic = [i for i, c in enumerate(self.cols) if c in self.communs]

        def theta_de(v):
            th = np.zeros((G, F))
            th[:, ie] = v[: G * len(ie)].reshape(G, len(ie))
            th[:, ic] = v[G * len(ie):][None, :]
            return th

        def nll(theta):
            th = theta_de(theta)
            U = np.where(masque[None], np.einsum("cnf,gf->gcn", X, th), -np.inf)  # G × C × N
            L = np.logaddexp.accumulate(U[:, :, ::-1], axis=2)[:, :, ::-1]
            k = np.arange(N)
            with np.errstate(invalid="ignore"):
                terme = U[gk, :, k] - L[gk, :, k]  # N × C : étape k jugée avec les coefficients de son groupe
            return -np.sum(np.where(masque.T, terme, 0.0) * poids[None, :])

        self.theta_ = theta_de(minimize(nll, np.zeros(G * len(ie) + len(ic)), method="L-BFGS-B").x)
        return self

    def utilites(self, c):
        """G × n : log-forces des pilotes de la course c sous chaque groupe d'étapes."""
        return self.theta_ @ self._x(c).T

    def proba(self, c, n_tirages, rng):
        U = self.utilites(c)
        n = U.shape[1]
        gk = self._groupe_de_letape(n)
        rangs = np.zeros((n_tirages, n), int)
        pris = np.zeros((n_tirages, n), bool)
        lignes = np.arange(n_tirages)
        for k in range(n):
            z = np.where(pris, -np.inf, U[gk[k]][None] + rng.gumbel(size=(n_tirages, n)))
            choix = z.argmax(1)
            rangs[lignes, choix] = k + 1
            pris[lignes, choix] = True
        u1 = U[0]
        return {
            "p_victoire": np.exp(u1 - np.logaddexp.reduce(u1)),
            "p_podium": (rangs <= 3).mean(0),
            "p_points": (rangs <= 10).mean(0),
            "rang_moyen": rangs.mean(0),
        }


def variantes(noms=("R1", "P1", "P2")):
    toutes = {
        "R1": lambda: PLParEtape(["log_grille"], GROUPE_UNIQUE),
        "P1": lambda: PLParEtape(["log_grille"], GROUPES_PAR_ETAPE),
        "P2": lambda: PLParEtape(["log_grille", "forme_equipe"], GROUPES_PAR_ETAPE),
        "Q1": lambda: PLParEtape(["log_grille", "forme_equipe", "ecart_qualif"], GROUPES_PAR_ETAPE),
        "Q2": lambda: PLParEtape(["log_grille", "forme_equipe", "ecart_qualif"], GROUPES_PAR_ETAPE, demi_vie=3),
        # Tour 4 (amendement 3) : rythme des essais libres et sprint, un coefficient commun chacun.
        "T": lambda: PLParEtape(["log_grille", "forme_equipe", "rythme", "log_sprint"], GROUPES_PAR_ETAPE,
                                communs=("rythme", "log_sprint")),
        "T_r": lambda: PLParEtape(["log_grille", "forme_equipe", "rythme"], GROUPES_PAR_ETAPE, communs=("rythme",)),
        "T_s": lambda: PLParEtape(["log_grille", "forme_equipe", "log_sprint"], GROUPES_PAR_ETAPE,
                                  communs=("log_sprint",)),
    }
    return {k: toutes[k]() for k in noms}


def evaluer(modeles: dict, d: pd.DataFrame, n_tirages=4_000, seed=1):
    """Une ligne par (course, variante) ; calibration par pilote."""
    rng = np.random.default_rng(seed)
    lignes, calib = [], []
    for rid, c in d.groupby("race_id", sort=False):
        c = c.sort_values("grille")
        y = c.arrivee.to_numpy()
        ev = {"p_victoire": y == 1, "p_podium": y <= 3, "p_points": y <= 10}
        for nom, m in modeles.items():
            p = m.proba(c, n_tirages, rng)
            b = {k: float(np.mean((p[k] - ev[k]) ** 2)) for k in ev}
            lignes.append({"race_id": rid, "annee": c.annee.iat[0], "gp": c.gp.iat[0], "variante": nom,
                           "brier3": np.mean(list(b.values())), **{f"brier_{k[2:]}": v for k, v in b.items()},
                           "logloss_vainqueur": float(-np.log(p["p_victoire"][y == 1][0])),
                           "p_poleman": float(p["p_victoire"][0]), "poleman_gagne": bool(y[0] == 1)})
            calib.append(pd.DataFrame({"variante": nom, "race_id": rid,
                                       **{k: p[k] for k in ev}, **{f"obs_{k[2:]}": v for k, v in ev.items()}}))
    return pd.DataFrame(lignes), pd.concat(calib)


def calibration(calib: pd.DataFrame) -> pd.DataFrame:
    out = []
    for var, g in calib.groupby("variante"):
        for k in ("p_victoire", "p_podium", "p_points"):
            t = pd.cut(g[k], [0, .05, .15, .3, .5, .7, .85, 1.0001], include_lowest=True)
            a = g.groupby(t, observed=True).agg(n=(k, "size"), p_moy=(k, "mean"), freq=(f"obs_{k[2:]}", "mean"))
            out.append(a.reset_index(names="tranche").assign(variante=var, cible=k[2:]))
    return pd.concat(out)
