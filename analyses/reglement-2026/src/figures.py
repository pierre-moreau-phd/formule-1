"""Figures de l'analyse du règlement 2026 (lit results/*.csv et l'archive, écrit results/fig_*.png).

uv run python analyses/reglement-2026/src/figures.py
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

import f1commun as f1
import reglement as R

RES = R.SORTIE
C = f1.COULEURS
C25, C26 = f1.SERIES[0], f1.SERIES[1]
VIRGULE = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
NOMS = {"monte-carlo": "Monaco", "singapore": "Singapour", "mexico-city": "Mexico", "hungaroring": "Hungaroring",
        "zandvoort": "Zandvoort", "spielberg": "Spielberg", "catalunya": "Barcelone", "montreal": "Montréal",
        "miami": "Miami", "shanghai": "Shanghai", "melbourne": "Melbourne", "austin": "Austin",
        "silverstone": "Silverstone", "spa-francorchamps": "Spa"}


def gardes():
    e = pd.read_csv(RES / "ecarts.csv")
    return e[e["garde"]].assign(nom=lambda d: d["circuit"].map(NOMS).fillna(d["circuit"]))


def fig_perte():
    e = gardes().sort_values("m3_2026")
    y = np.arange(len(e))
    fig, ax = plt.subplots(figsize=(8, 5.6))
    ax.hlines(y, e["m3_2025"], e["m3_2026"], color=C["grille"], lw=3, zorder=1)
    ax.scatter(e["m3_2025"], y, s=60, color=C25, edgecolor=C["surface"], lw=2, zorder=3, label="2025")
    ax.scatter(e["m3_2026"], y, s=60, color=C26, edgecolor=C["surface"], lw=2, zorder=3, label="2026")
    for yi, v in zip(y, e["m3_2026"]):
        ax.annotate(f"{v:.0f}", (v, yi), xytext=(8, 0), textcoords="offset points", va="center",
                    color=C["texte2"], fontsize=9)
    ax.set_yticks(y, e["nom"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Vitesse perdue pied au plancher sur le meilleur tour (km/h, somme sur le tour)")
    ax.set_title("En 2026, la voiture ralentit pied au plancher", pad=24)
    ax.text(0, 1.02, "Qualifs, médiane des 10 premiers, même circuit en 2025 et en 2026 (14 circuits secs).",
            transform=ax.transAxes, color=C["texte2"], fontsize=9)
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(RES / "fig_perte_pleins_gaz.png", dpi=150)


def fig_ecarts():
    e = gardes().sort_values("d_m1_pct")
    y = np.arange(len(e))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 5.2), sharey=True)
    a1.hlines(y, 0, e["d_m1_pct"], color=C26, lw=2)
    a1.scatter(e["d_m1_pct"], y, s=40, color=C26, zorder=3)
    a1.set_xlabel("Temps de la pole, 2026 contre 2025 (%)")
    a1.set_title("Pole plus lente partout", pad=10, fontsize=11)
    a2.axvline(0, color=C["axe"], lw=1)
    a2.hlines(y, 0, e["d_m2_kmh"], color=C26, lw=2)
    a2.scatter(e["d_m2_kmh"], y, s=40, color=C26, zorder=3)
    a2.set_xlabel("Vitesse au piège, 2026 contre 2025 (km/h)")
    a2.set_title("Vitesse de pointe : ça dépend du circuit", pad=10, fontsize=11)
    a1.set_yticks(y, e["nom"])
    for a in (a1, a2):
        a.grid(axis="y", visible=False)
        a.xaxis.set_major_formatter(VIRGULE)
    a1.set_xlim(0, None)
    fig.suptitle("Écarts 2026 − 2025 en qualif, même circuit", x=0.02, ha="left", fontweight="bold", fontsize=13)
    fig.tight_layout()
    fig.savefig(RES / "fig_ecarts.png", dpi=150)


def trace(circuit, annee):
    """Vitesse selon la distance sur le tour de pole."""
    d = R.qualifs(annee)[circuit]
    cl = R.classement(d)
    p = cl.iloc[0]
    c = R.telemetrie_tour(d, R.lire(d, "laps"), p.driver_number, p.meilleur)
    t = (c["date"] - c["date"].iat[0]).dt.total_seconds().to_numpy()
    v = c["speed"].to_numpy(float)
    x = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2 / 3.6 * np.diff(t))])
    return x / 1000, v, c["throttle"].to_numpy() >= R.SEUIL_GAZ


def fig_spa():
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for annee, coul in ((2025, C25), (2026, C26)):
        x, v, _ = trace("spa-francorchamps", annee)
        ax.plot(x, v, color=coul, lw=1.6, label=str(annee))
    ax.set_xlabel("Distance depuis la ligne (km)")
    ax.set_ylabel("Vitesse (km/h)")
    ax.xaxis.set_major_formatter(VIRGULE)
    ax.set_title("Spa, tour de pole : en 2026 la vitesse plafonne puis retombe avant le freinage", pad=24)
    ax.text(0, 1.02, "Télémétrie OpenF1. Kemmel (1 à 2,3 km) et fin de tour (5,6 à 6,6 km) : 2026 retombe avant de freiner.", transform=ax.transAxes, color=C["texte2"], fontsize=9)
    ax.legend(loc="lower center", ncols=2)
    fig.tight_layout()
    fig.savefig(RES / "fig_spa_trace.png", dpi=150)


if __name__ == "__main__":
    f1.style()
    fig_perte()
    fig_ecarts()
    fig_spa()
