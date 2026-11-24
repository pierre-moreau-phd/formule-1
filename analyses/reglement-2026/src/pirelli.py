"""Gommes Pirelli nommées par Grand Prix, 2025 contre 2026 (descriptif, non pré-enregistré au-delà de la fiche).

uv run python analyses/reglement-2026/src/pirelli.py
Lit donnees/pirelli_nominations.csv (recueilli sur le web le 24/11/2026, sources par ligne) et
analyses/degradation-pneus/results/a1/gamma_par_course.csv ; écrit results/pirelli_2025_2026.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ICI = Path(__file__).resolve().parents[1]
DEG = ICI.parent / "degradation-pneus" / "results" / "a1" / "gamma_par_course.csv"
SLUG = {  # nom de circuit du tableau → dossier de l'archive OpenF1
    "Albert Park": "melbourne", "Shanghai": "shanghai", "Suzuka": "suzuka", "Miami": "miami",
    "Imola": "imola", "Monaco": "monte-carlo", "Barcelona": "catalunya", "Gilles Villeneuve": "montreal",
    "Red Bull Ring": "spielberg", "Silverstone": "silverstone", "Spa": "spa-francorchamps",
    "Hungaroring": "hungaroring", "Zandvoort": "zandvoort", "Monza": "monza", "Baku": "baku",
    "Marina Bay": "singapore", "Americas": "austin", "Rodríguez": "mexico-city", "Interlagos": "interlagos",
    "Las Vegas": "las-vegas", "Lusail": "lusail", "Yas Marina": "yas-marina-circuit", "Madring": "madring",
    "Sepang": "kuala-lumpur", "Bahrain International": "sakhir", "Jeddah": "jeddah",
}


def slug(circuit):
    for k, v in SLUG.items():
        if k in circuit:
            return v
    raise KeyError(circuit)


def main():
    p = pd.read_csv(ICI / "donnees" / "pirelli_nominations.csv")
    p["slug"] = p["circuit"].map(slug)
    w = p.pivot_table(index="slug", columns="saison", values=["hard", "medium", "soft"], aggfunc="first")
    communs = w.dropna().index
    t = pd.DataFrame({f"{g}_{a}": w[g][a] for g in ("hard", "medium", "soft") for a in (2025, 2026)}).loc[communs]
    n = lambda s: s.str[1:].astype(int)  # noqa: E731
    for g in ("hard", "medium", "soft"):
        t[f"{g}_cran"] = n(t[f"{g}_2026"]) - n(t[f"{g}_2025"])  # > 0 : numéro plus tendre en 2026
    t.to_csv(ICI / "results" / "pirelli_2025_2026.csv")
    print(f"{len(communs)} circuits nommés les deux années")
    print(t.to_string())
    for g in ("hard", "medium", "soft"):
        print(f"{g} : même numéro {int((t[f'{g}_cran'] == 0).sum())}, plus tendre {int((t[f'{g}_cran'] > 0).sum())}, "
              f"plus dur {int((t[f'{g}_cran'] < 0).sum())}")

    # Dégradation du dur 2026 − 2025 (analyses/degradation-pneus, Q2), selon que la dure a changé de numéro.
    d = pd.read_csv(DEG)
    h = d[d["gomme"] == "HARD"].pivot_table(index="circuit", columns="saison", values="gamma")
    delta = (h[2026] - h[2025]).dropna()
    meme = [c for c in delta.index if c in t.index and t.at[c, "hard_cran"] == 0]
    autre = [c for c in delta.index if c not in meme]
    print(f"\nDur, Δ dégradation 2026 − 2025 (s/tour d'âge) : tous {delta.mean():+.3f} ({len(delta)} circuits) ; "
          f"même numéro {delta[meme].mean():+.3f} ({len(meme)}) ; numéro changé {delta[autre].round(3).to_dict()}")
    rng = np.random.default_rng(20261124)
    v = delta[meme].to_numpy()
    b = v[rng.integers(0, len(v), (10_000, len(v)))].mean(1)
    print(f"  même numéro, IC 95 % bootstrap des circuits (descriptif) : [{np.quantile(b, .025):+.3f} ; "
          f"{np.quantile(b, .975):+.3f}]")


if __name__ == "__main__":
    main()
