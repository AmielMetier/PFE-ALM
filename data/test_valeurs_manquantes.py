import numpy as np
import pandas as pd

df = pd.read_csv("data/raw/Webstat_Export_fr_ECOFI.INR.FR.FID_PA._Z.D.csv", sep=";", usecols=["time_period", "obs_value"], decimal=",")
df = df.rename(columns={"time_period": "Date", "obs_value": "Taux"})
df["Date"] = pd.to_datetime(df["Date"])
df = df.sort_values("Date").set_index("Date")

s = df["Taux"] / 100
shift = -0.03

s_drop = s.dropna()
s_interp = s.interpolate()
s_ffill = s.ffill()


def vols(x, n):
    v_norm = x.diff().dropna().std() * np.sqrt(n) * 10000
    v_sh = np.log((x - shift) / (x.shift(1) - shift)).dropna().std() * np.sqrt(n) * 100
    return v_norm, v_sh


rows = []
for nom, d0 in [("1999-2024", "1999-01-01"), ("2019-2024", "2019-01-01")]:
    ref_n, ref_s = vols(s_drop.loc[d0:], 252)
    for m, ser, n in [
        ("dropna (252)", s_drop.loc[d0:], 252),
        ("interpolate (365)", s_interp.loc[d0:], 365),
        ("ffill (365)", s_ffill.loc[d0:], 365),
        ("ffill (252)", s_ffill.loc[d0:], 252),
    ]:
        vn, vs = vols(ser, n)
        rows.append([nom, m, len(ser), round(vn, 2), round((vn / ref_n - 1) * 100, 1), round(vs, 2), round((vs / ref_s - 1) * 100, 1)])

res = pd.DataFrame(rows, columns=["Periode", "Methode", "Nb_obs", "Vol_normale_pb", "Ecart_norm_pct", "Vol_shifted_pct", "Ecart_shifted_pct"])
print(res)
res.to_csv("data/processed/comparatif_valeurs_manquantes_vol.csv", sep=";", index=False)
