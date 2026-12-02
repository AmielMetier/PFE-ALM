import numpy as np
import pandas as pd

# Chargement du fichier brut Webstat (Euribor 3M quotidien, 1999-2024)
df = pd.read_csv(
    "data/raw/Webstat_Export_fr_ECOFI.INR.FR.FID_PA._Z.D.csv",
    sep=";",
    usecols=["time_period", "obs_value"],
    decimal=","
)
df = df.rename(columns={"time_period": "Date", "obs_value": "Taux"})
df["Date"] = pd.to_datetime(df["Date"])
df = df.sort_values("Date").set_index("Date")

# Passage en decimal (ex: 3.708 -> 0.03708)
s_brut = df["Taux"] / 100.0
nb_total = len(s_brut)
nb_na = s_brut.isna().sum()
print(f"Total lignes : {nb_total} | Valeurs manquantes : {nb_na} ({nb_na / nb_total:.1%})\n")

# Les 3 methodes de traitement
m_drop = s_brut.dropna()
m_interp = s_brut.interpolate(method="linear")
m_ffill = s_brut.ffill()

shift = -0.03  # -3% pour la vol log-normale decalee (Black-76 shifted)


def calc_vols(serie, jours_par_an):
    # 1. Volatilite normale en points de base annualises
    diff = serie.diff().dropna()
    vol_norm_pb = diff.std() * np.sqrt(jours_par_an) * 10_000

    # 2. Volatilite log-normale decalee (en %)
    log_ret = np.log((serie - shift) / (serie.shift(1) - shift)).dropna()
    vol_shifted_pct = log_ret.std() * np.sqrt(jours_par_an) * 100
    return vol_norm_pb, vol_shifted_pct


resultats = []
for nom_periode, debut in [("Tout historique (1999-2024)", "1999-01-01"), ("Periode recente (2019-2024)", "2019-01-01")]:
    cas = [
        ("1. Suppression (dropna, x sqrt(252))", m_drop.loc[debut:], 252),
        ("2. Interpolation lineaire (x sqrt(365))", m_interp.loc[debut:], 365),
        ("3. Report valeur prec. ffill (x sqrt(365))", m_ffill.loc[debut:], 365),
        ("3bis. Report ffill si on laisse sqrt(252)", m_ffill.loc[debut:], 252),
    ]
    ref_norm, ref_sh = calc_vols(m_drop.loc[debut:], 252)
    for methode, s, n_an in cas:
        vn, vs = calc_vols(s, n_an)
        resultats.append({
            "Periode": nom_periode,
            "Methode": methode,
            "Nb_obs": len(s),
            "Vol_normale_pb": round(vn, 2),
            "Ecart_norm_pct": round((vn / ref_norm - 1) * 100, 1),
            "Vol_shifted_pct": round(vs, 2),
            "Ecart_shifted_pct": round((vs / ref_sh - 1) * 100, 1),
        })

res_df = pd.DataFrame(resultats)
print(res_df.to_string(index=False))
res_df.to_csv("data/processed/comparatif_valeurs_manquantes_vol.csv", sep=";", index=False)
