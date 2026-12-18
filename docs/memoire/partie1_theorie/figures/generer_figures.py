"""
Génère les figures de la partie théorique du mémoire (partie 1).

Toutes les figures sont calculées à partir des données du dépôt :
  - paramètres Svensson BCE au 31/12/2025 (data/processed/bce_svensson_params_mensuel.csv)
  - piliers BCE au 31/12/2025 (data/processed/bce_courbe_aaa_arrete_2025-12-31.csv)
  - volatilité lissée et gap optionnel de la maquette (src/Maquette_v1.xlsm)

Lancement (depuis la racine du dépôt) :
    python docs/memoire/partie1_theorie/figures/generer_figures.py
"""

from pathlib import Path
import warnings

import matplotlib.pyplot as plt
import numpy as np
import openpyxl
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings("ignore")

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
DATA = RACINE / "data" / "processed"
MAQUETTE = RACINE / "src" / "Maquette_v1.xlsm"

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 200,
    "font.size": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "legend.frameon": False,
})
BLEU, ORANGE, VERT, ROUGE, VIOLET, GRIS = "#1f5f99", "#dd7a27", "#2e8b57", "#c0392b", "#7d5ba6", "#7f7f7f"

SHIFT = 0.015      # shift positif de la maquette (F + s)
TENOR = 0.25       # forward 3 mois


# ------------------------------------------------------------------------------
# Outils communs
# ------------------------------------------------------------------------------
def svensson(T, b0, b1, b2, b3, t1, t2):
    """Taux zéro-coupon continu (en décimal) du modèle de Svensson (paramètres BCE en %)."""
    T = np.asarray(T, dtype=float)
    x1, x2 = T / t1, T / t2
    f1 = (1 - np.exp(-x1)) / x1
    f2 = f1 - np.exp(-x1)
    f3 = (1 - np.exp(-x2)) / x2 - np.exp(-x2)
    return (b0 + b1 * f1 + b2 * f2 + b3 * f3) / 100


def delta_cap(F, K, sigma, T, s=SHIFT):
    """Delta forward d'un caplet en Black-76 décalé : N(d1)."""
    d1 = (np.log((F + s) / (K + s)) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    return norm.cdf(d1)


def gamma_cap(F, K, sigma, T, s=SHIFT):
    """Gamma forward d'un caplet en Black-76 décalé : phi(d1) / ((F+s) sigma sqrt(T))."""
    d1 = (np.log((F + s) / (K + s)) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    return norm.pdf(d1) / ((F + s) * sigma * np.sqrt(T))


def black76(F, K, sigma, T, s=SHIFT, call=True):
    """Prix non actualisé (par unité de nominal et d'année) d'un caplet / floorlet."""
    Fs, Ks = F + s, K + s
    d1 = (np.log(Fs / Ks) + 0.5 * sigma**2 * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if call:
        return Fs * norm.cdf(d1) - Ks * norm.cdf(d2)
    return Ks * norm.cdf(-d2) - Fs * norm.cdf(-d1)


# ------------------------------------------------------------------------------
# Options sur actions (exemples pédagogiques : S = 100, K = 100, r = 2 %, sigma = 20 %, T = 1 an)
# ------------------------------------------------------------------------------
def black_scholes(S, K, r, sigma, T, call=True):
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if call:
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)


def bs_delta(S, K, r, sigma, T):
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    return norm.cdf(d1)


S0, KA, RA, SIGA, TA = 100.0, 100.0, 0.02, 0.20, 1.0
prime_call = black_scholes(S0, KA, RA, SIGA, TA)
prime_put = black_scholes(S0, KA, RA, SIGA, TA, call=False)
ST = np.linspace(60, 140, 400)

# Figure A1 : gain ou perte à l'échéance des quatre positions de base
fig, axes = plt.subplots(2, 2, figsize=(9, 6), sharex=True)
cas = [
    (axes[0, 0], "Achat d'un call", np.maximum(ST - KA, 0) - prime_call, BLEU),
    (axes[0, 1], "Vente d'un call", prime_call - np.maximum(ST - KA, 0), ROUGE),
    (axes[1, 0], "Achat d'un put", np.maximum(KA - ST, 0) - prime_put, VERT),
    (axes[1, 1], "Vente d'un put", prime_put - np.maximum(KA - ST, 0), ORANGE),
]
for ax, titre, pnl, coul in cas:
    ax.plot(ST, pnl, color=coul, lw=2)
    ax.fill_between(ST, pnl, 0, where=pnl > 0, color=VERT, alpha=0.12)
    ax.fill_between(ST, pnl, 0, where=pnl < 0, color=ROUGE, alpha=0.12)
    ax.axhline(0, color="k", lw=0.8)
    ax.axvline(KA, color=GRIS, ls=":", lw=1)
    ax.set_title(titre)
    ax.set_ylim(-42, 42)
for ax in axes[1]:
    ax.set_xlabel("Cours de l'action à l'échéance (€)")
for ax in axes[:, 0]:
    ax.set_ylabel("Gain ou perte (€)")
fig.suptitle(f"Strike K = 100 €, prime du call = {prime_call:.2f} €, prime du put = {prime_put:.2f} €".replace(".", ","), fontsize=10)
fig.tight_layout()
fig.savefig(ICI / "fig_action_gains.png")
plt.close(fig)

# Figure A2 : valeur du call avant l'échéance, valeur intrinsèque et delta
Sx = np.linspace(60, 140, 400)
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
ax = axes[0]
ax.plot(Sx, np.maximum(Sx - KA, 0), color="k", lw=1.5, label="Valeur intrinsèque (= payoff à l'échéance)")
for Tm, coul in [(0.25, ORANGE), (1.0, BLEU)]:
    ax.plot(Sx, black_scholes(Sx, KA, RA, SIGA, Tm), color=coul, lw=2, label=f"Valeur à {Tm:g} an" if Tm == 1 else "Valeur à 3 mois")
ax.annotate("valeur temps", xy=(100, prime_call / 2), xytext=(68, 22), fontsize=8, arrowprops=dict(arrowstyle="->", color=GRIS))
ax.set_xlabel("Cours de l'action aujourd'hui (€)")
ax.set_ylabel("Prix du call (€)")
ax.set_title("Prix d'un call de strike 100 €")
ax.legend(fontsize=7.5, loc="upper left")
ax = axes[1]
for Tm, coul in [(0.25, ORANGE), (1.0, BLEU)]:
    ax.plot(Sx, bs_delta(Sx, KA, RA, SIGA, Tm), color=coul, lw=2, label="1 an" if Tm == 1 else "3 mois")
ax.axvline(KA, color=GRIS, ls=":", lw=1)
ax.set_xlabel("Cours de l'action aujourd'hui (€)")
ax.set_ylabel(r"Delta du call $N(d_1)$")
ax.set_title("Delta : pente de la courbe de prix")
ax.legend(fontsize=8, title="Maturité", title_fontsize=8)
fig.tight_layout()
fig.savefig(ICI / "fig_action_valeur_delta.png")
plt.close(fig)
print(f"Exemple action : call {prime_call:.2f} €, put {prime_put:.2f} €, delta {bs_delta(S0, KA, RA, SIGA, TA):.3f}")


# ------------------------------------------------------------------------------
# Données
# ------------------------------------------------------------------------------
params = pd.read_csv(DATA / "bce_svensson_params_mensuel.csv", sep=";").iloc[-1]
P = [params[c] for c in ["BETA0", "BETA1", "BETA2", "BETA3", "TAU1", "TAU2"]]
piliers = pd.read_csv(DATA / "bce_courbe_aaa_arrete_2025-12-31.csv", sep=";")

mois = np.arange(1, 172)
T = mois / 12
zc = svensson(T, *P)
B = np.exp(-zc * T)
fwd = (B[:168] / B[3:171] - 1) / TENOR          # forward 3M pour m = 1..168

wb = openpyxl.load_workbook(MAQUETTE, data_only=True)
ws_f = wb["2_Courbe_Forward"]
vol = np.array([ws_f.cell(3 + m, 12).value for m in range(1, 169)], dtype=float)
ws_g = wb["4_Portefeuille_Gap"]
annees = np.arange(1, 15)
lignes_gap = {ws_g.cell(r, 1).value.replace("Éq. Delta - ", ""): np.array([ws_g.cell(r, c).value for c in range(5, 19)], float)
              for r in range(16, 22)}
gap_central = np.array([ws_g.cell(23, c).value for c in range(5, 19)], float)
gap_plus = np.array([ws_g.cell(24, c).value for c in range(5, 19)], float)
gap_moins = np.array([ws_g.cell(25, c).value for c in range(5, 19)], float)
encours_caps = np.array([ws_g.cell(11, c).value for c in range(5, 19)], float)


# ------------------------------------------------------------------------------
# Figure 1 : payoffs du caplet et du floorlet
# ------------------------------------------------------------------------------
K = 0.025
x = np.linspace(0.0, 0.05, 400)
fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
for ax, call, titre, coul in [(axes[0], True, "Caplet (call sur taux)", BLEU), (axes[1], False, "Floorlet (put sur taux)", ORANGE)]:
    payoff = np.maximum(x - K, 0) if call else np.maximum(K - x, 0)
    ax.plot(x * 100, payoff * 100, color=coul, lw=2, label="Payoff à l'échéance")
    ax.plot(x * 100, black76(x, K, 0.30, 2.0, call=call) * 100, "--", color=GRIS, lw=1.5, label="Valeur avant l'échéance (T = 2 ans)")
    ax.axvline(K * 100, color=ROUGE, lw=1, ls=":")
    ax.text(K * 100 + 0.08, 2.3, "strike K = 2,5 %", color=ROUGE, fontsize=8)
    ax.set_title(titre)
    ax.set_xlabel("Taux de référence à la date de fixing (%)")
axes[0].set_ylabel("Flux par unité de nominal (% / an)")
axes[0].legend(loc="upper left", fontsize=8)
fig.tight_layout()
fig.savefig(ICI / "fig_payoffs.png")
plt.close(fig)


# ------------------------------------------------------------------------------
# Figure 2 : courbe ZC Svensson, piliers BCE et forward 3M (Svensson vs interpolation linéaire)
# ------------------------------------------------------------------------------
mois_p = piliers["Mois"].values
taux_p = piliers["Taux_Spot_Pct"].values / 100
zc_lin = np.interp(T, mois_p / 12, taux_p)
B_lin = np.exp(-zc_lin * T)
fwd_lin = (B_lin[:168] / B_lin[3:171] - 1) / TENOR

fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
ax = axes[0]
ax.plot(T, zc * 100, color=BLEU, lw=2, label="Zéro-coupon Svensson (continu)")
ax.plot(mois_p / 12, taux_p * 100, "o", color=ROUGE, ms=4, label="Piliers publiés par la BCE")
ax.set_xlim(0, 20.5)
ax.set_xlabel("Maturité (années)")
ax.set_ylabel("Taux (%)")
ax.set_title("Courbe zéro-coupon AAA au 31/12/2025")
ax.legend(fontsize=8)
ax = axes[1]
ax.plot(mois[:168] / 12, fwd_lin * 100, color=ORANGE, lw=1.3, label="Forward 3M, ZC interpolé linéairement")
ax.plot(mois[:168] / 12, fwd * 100, color=BLEU, lw=2, label="Forward 3M, ZC Svensson")
ax.set_xlabel("Date de départ du forward (années)")
ax.set_ylabel("Taux forward 3M (%)")
ax.set_title("Taux forward 3 mois F(m)")
ax.legend(fontsize=8, loc="lower right")
fig.tight_layout()
fig.savefig(ICI / "fig_courbe_forward.png")
plt.close(fig)


# ------------------------------------------------------------------------------
# Figure 3 : delta et gamma d'un caplet en fonction du forward
# ------------------------------------------------------------------------------
Fx = np.linspace(-0.005, 0.06, 500)
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.5))
for Tm, coul in [(0.25, ROUGE), (1, ORANGE), (5, VERT), (14, BLEU)]:
    axes[0].plot(Fx * 100, delta_cap(Fx, K, 0.33, Tm), color=coul, lw=1.8, label=f"T = {Tm:g} an" + ("s" if Tm > 1 else ""))
    axes[1].plot(Fx * 100, gamma_cap(Fx, K, 0.33, Tm) / 100, color=coul, lw=1.8)
for ax in axes:
    ax.axvline(K * 100, color=GRIS, ls=":", lw=1)
    ax.set_xlabel("Taux forward F (%)")
axes[0].set_ylabel(r"Delta $\Delta = N(d_1)$")
axes[0].set_title("Delta d'un caplet de strike 2,5 %")
axes[0].legend(fontsize=8, loc="lower right")
axes[1].set_ylabel(r"Gamma (variation du delta pour +1 point de %)")
axes[1].set_title("Gamma : maximal autour du strike")
fig.tight_layout()
fig.savefig(ICI / "fig_delta_gamma.png")
plt.close(fig)


# ------------------------------------------------------------------------------
# Figure 4 : delta en fonction de la maturité (sur la vraie courbe forward)
# ------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 3.6))
m168 = mois[:168]
for Kx, coul in [(0.02, VERT), (0.025, ORANGE), (0.03, BLEU), (0.04, VIOLET), (0.05, ROUGE)]:
    ax.plot(m168 / 12, delta_cap(fwd, Kx, vol, m168 / 12), color=coul, lw=1.8, label=f"K = {Kx * 100:.1f} %".replace(".", ","))
ax.set_xlabel("Maturité du caplet (années)")
ax.set_ylabel(r"$\Delta_{cap}(K, m)$")
ax.set_ylim(0, 1)
ax.set_title("Delta des caplets sur la courbe forward BCE (scénario central)")
ax.legend(fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.18))
fig.tight_layout()
fig.savefig(ICI / "fig_delta_maturite.png")
plt.close(fig)


# ------------------------------------------------------------------------------
# Figure 5 : la cloche de l'équivalent delta (données de la maquette v1)
# ------------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.2))
couleurs = [BLEU, ORANGE, VERT, VIOLET, ROUGE, GRIS]
bas_neg = np.zeros(14)
bas_pos = np.zeros(14)
for (nom, val), coul in zip(lignes_gap.items(), couleurs):
    bas = np.where(val < 0, bas_neg, bas_pos)
    ax.bar(annees, val, bottom=bas, color=coul, width=0.7, label=nom, alpha=0.85)
    bas_neg = bas_neg + np.minimum(val, 0)
    bas_pos = bas_pos + np.maximum(val, 0)
ax.plot(annees, gap_central, "k-o", ms=4, lw=2, label="Gap équivalent delta (central)")
ax.plot(annees, gap_plus, "k--", lw=1.2, label="Gap (FWD + 50 pb)")
ax.plot(annees, gap_moins, "k:", lw=1.5, label="Gap (FWD − 50 pb)")
ax.plot(annees, -encours_caps, color=GRIS, lw=1, ls="-.", label="Encours capés (− nominal)")
ax.set_xticks(annees, [f"A{a}" for a in annees])
ax.set_ylabel("M€")
ax.set_title("Gap optionnel en équivalent delta du portefeuille fictif (maquette v1, 31/12/2025)")
ax.legend(fontsize=7.5, ncol=2, loc="lower right")
fig.tight_layout()
fig.savefig(ICI / "fig_cloche.png")
plt.close(fig)


# ------------------------------------------------------------------------------
# Figure 6 : agrégation par plage de strike vs calcul unitaire
# ------------------------------------------------------------------------------
# Plage 3 %-4 % : 10 contrats de même nominal, strikes répartis uniformément.
strikes_unit = np.linspace(0.0305, 0.0395, 10)
d_unit = np.array([delta_cap(fwd, k, vol, m168 / 12) for k in strikes_unit]).mean(axis=0)
d_milieu = delta_cap(fwd, 0.035, vol, m168 / 12)
d_borne = delta_cap(fwd, 0.03, vol, m168 / 12)

fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
ax = axes[0]
ax.plot(m168 / 12, d_unit, color=BLEU, lw=2.2, label="Calcul unitaire (moyenne des 10 contrats)")
ax.plot(m168 / 12, d_milieu, "--", color=ORANGE, lw=1.6, label="Plage : strike du milieu (3,5 %)")
ax.plot(m168 / 12, d_borne, ":", color=ROUGE, lw=1.8, label="Plage : borne basse (3,0 %)")
ax.set_xlabel("Maturité (années)")
ax.set_ylabel("Delta moyen de la plage")
ax.set_title("Plage de strikes 3 %–4 %")
ax.legend(fontsize=7.5)
ax = axes[1]
ax.plot(m168 / 12, (d_milieu - d_unit) * 100, "--", color=ORANGE, lw=1.6, label="Strike du milieu")
ax.plot(m168 / 12, (d_borne - d_unit) * 100, ":", color=ROUGE, lw=1.8, label="Borne basse")
ax.axhline(0, color="k", lw=0.8)
ax.set_xlabel("Maturité (années)")
ax.set_ylabel("Écart d'équivalent delta (M€ pour 100 M€)")
ax.set_title("Erreur de l'agrégation par rapport à l'unitaire")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(ICI / "fig_agregation.png")
plt.close(fig)

# Chiffres repris dans le texte
idx = {1: 11, 3: 35, 5: 59, 10: 119}
print("Forward 3M : m=1 -> %.2f %%, m=168 -> %.2f %%" % (fwd[0] * 100, fwd[-1] * 100))
for a, i in idx.items():
    print(f"A{a}: unitaire {d_unit[i]:.3f}  milieu {d_milieu[i]:.3f} ({(d_milieu[i]-d_unit[i])*100:+.2f} M€/100)  "
          f"borne {d_borne[i]:.3f} ({(d_borne[i]-d_unit[i])*100:+.2f} M€/100)")
print("Ecart max milieu : %.2f M€/100 ; borne : %.2f M€/100" % (np.max(np.abs(d_milieu - d_unit)) * 100, np.max(np.abs(d_borne - d_unit)) * 100))
print("Figures enregistrées dans", ICI)
