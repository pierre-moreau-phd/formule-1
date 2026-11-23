"""Figures de l'analyse de dégradation (lit results/a1/*.csv, version corrigée ; écrit results/fig_*.png).

uv run python analyses/degradation-pneus/src/figures.py
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

import f1commun as f1

RES = Path(__file__).resolve().parents[1] / "results"
A1 = RES / "a1"
GOMMES = ["SOFT", "MEDIUM", "HARD"]
C = f1.COULEURS


def nom(g):
    return f1.PNEUS[g][2]


VIRGULE = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))


def fr(v, signe=False):
    """Nombre à 3 décimales, virgule française ; 0 sans signe."""
    if abs(v) < 5e-4:
        v = 0.0
    return (f"{v:+.3f}" if signe and v else f"{v:.3f}").replace(".", ",").replace("-", "−")


def fig_saisons():
    q = pd.read_csv(A1 / "q1.csv")
    q = q[q["saison"] != "2023-2026"].astype({"saison": int})
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for i, g in enumerate(GOMMES):
        s = q[q["gomme"] == g]
        x = s["saison"] + (i - 1) * 0.14
        ax.vlines(x, s["ic95_bas"], s["ic95_haut"], color=f1.PNEUS[g][0], lw=2)
        ax.scatter(x, s["moyenne"], s=64, color=f1.PNEUS[g][0], edgecolor=C["surface"], lw=2, zorder=3,
                   label=nom(g))
    fin = q[q["saison"] == 2026].sort_values("moyenne").reset_index(drop=True)
    pos = list(fin["moyenne"])
    for k in range(1, len(pos)):  # écart minimal entre étiquettes
        pos[k] = max(pos[k], pos[k - 1] + 0.0075)
    for k, l in fin.iterrows():
        ax.annotate(f"{nom(l['gomme'])} {fr(l['moyenne'])}", (2026.3, pos[k]), va="center",
                    color=C["texte2"], fontsize=9)
    ax.set_xticks([2023, 2024, 2025, 2026])
    ax.set_xlim(2022.6, 2026.9)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(VIRGULE)
    ax.set_ylabel("Perte par tour d'âge du pneu (s)")
    ax.set_title("Dégradation observée par gomme et par saison", pad=24)
    ax.text(0, 1.02, "Moyenne des courses sèches, IC à 95 % (bootstrap). Tendance carburant + piste retirée.", transform=ax.transAxes, color=C["texte2"], fontsize=9)
    ax.legend(loc="lower left", ncols=3)
    fig.tight_layout()
    fig.savefig(RES / "fig_saisons.png", dpi=150)


def fig_2026():
    g = pd.read_csv(A1 / "gamma_par_course.csv")
    g = g[g["saison"] == 2026]
    ordre = (g.groupby("circuit")["gamma"].mean().sort_values()).index
    y = {c: i for i, c in enumerate(ordre)}
    fig, ax = plt.subplots(figsize=(8, 0.34 * len(ordre) + 1.6))
    for i, gomme in enumerate(GOMMES):
        s = g[g["gomme"] == gomme]
        ax.scatter(s["gamma"], [y[c] + (i - 1) * 0.18 for c in s["circuit"]], s=40,
                   color=f1.PNEUS[gomme][0], edgecolor=C["surface"], lw=1.5, zorder=3, label=nom(gomme))
    ax.axvline(0, color=C["axe"], lw=1)
    ax.set_yticks(range(len(ordre)), [c.replace("-", " ") for c in ordre], fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Perte par tour d'âge du pneu (s)")
    ax.set_title("2026 : dégradation observée par circuit", pad=24)
    ax.text(0, 1.01, "Une gomme est estimée si au moins 3 pilotes ont un relais de 5 tours propres.",
            transform=ax.transAxes, color=C["texte2"], fontsize=9)
    ax.xaxis.set_major_formatter(VIRGULE)
    ax.legend(loc="lower right", ncols=3)
    fig.tight_layout()
    fig.savefig(RES / "fig_2026_circuits.png", dpi=150)


def fig_q2():
    q = pd.read_csv(A1 / "q2.csv")
    g = pd.read_csv(A1 / "gamma_par_course.csv")
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for i, gomme in enumerate(GOMMES):
        l = q[q["gomme"] == gomme].iloc[0]
        a = g[(g["gomme"] == gomme) & (g["saison"] == 2025)].set_index("circuit")["gamma"]
        b = g[(g["gomme"] == gomme) & (g["saison"] == 2026)].set_index("circuit")["gamma"]
        d = (b - a).dropna()
        ax.scatter(d, [i + 0.22] * len(d), s=14, color=f1.PNEUS[gomme][0], alpha=0.5, lw=0)
        ax.hlines(i, l["ic983_bas"], l["ic983_haut"], color=f1.PNEUS[gomme][0], lw=2)
        ax.scatter(l["delta_2026_2025"], i, s=64, color=f1.PNEUS[gomme][0], edgecolor=C["surface"], lw=2, zorder=3)
        lecture = "règle : changé, signal fragile" if l["lecture"] == "changé en 2026" else l["lecture"]
        txt = f"{fr(l['delta_2026_2025'], signe=True)} s/tour · {int(l['circuits'])} circuits · {lecture}"
        ax.annotate(txt, (l["ic983_haut"], i), xytext=(8, -2), textcoords="offset points",
                    va="center", color=C["texte2"], fontsize=9)
    ax.axvline(0, color=C["axe"], lw=1)
    ax.xaxis.set_major_formatter(VIRGULE)
    ax.set_yticks(range(3), [nom(x) for x in GOMMES])
    ax.set_ylim(-0.6, 2.7)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Écart de dégradation 2026 − 2025 sur le même circuit (s par tour d'âge)")
    ax.set_title("Dégradation 2026 contre 2025, même circuit", pad=24)
    ax.text(0, 1.03, "Moyenne des circuits, IC à 98,3 % (Bonferroni, 3 gommes) ; petits points : un circuit.",
            transform=ax.transAxes, color=C["texte2"], fontsize=9)
    fig.tight_layout()
    fig.savefig(RES / "fig_2026_contre_2025.png", dpi=150)


if __name__ == "__main__":
    f1.style()
    fig_saisons()
    fig_2026()
    fig_q2()
