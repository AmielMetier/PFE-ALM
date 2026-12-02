import pandas as pd

mats = [
    "SR_3M", "SR_6M", "SR_9M",
    "SR_1Y", "SR_2Y", "SR_3Y", "SR_4Y", "SR_5Y",
    "SR_6Y", "SR_7Y", "SR_8Y", "SR_9Y", "SR_10Y",
    "SR_12Y", "SR_15Y", "SR_20Y"
]
sv = ["BETA0", "BETA1", "BETA2", "BETA3", "TAU1", "TAU2"]
mois = [3, 6, 9, 12, 24, 36, 48, 60, 72, 84, 96, 108, 120, 144, 180, 240]

chunks = []
cols = ["INSTRUMENT_FM", "DATA_TYPE_FM", "TIME_PERIOD", "OBS_VALUE"]

for c in pd.read_csv("data/raw/data.csv", usecols=cols, chunksize=200000):
    c = c[(c["INSTRUMENT_FM"] == "G_N_A") & (c["DATA_TYPE_FM"].isin(mats + sv))]
    chunks.append(c[["TIME_PERIOD", "DATA_TYPE_FM", "OBS_VALUE"]])

df = pd.concat(chunks, ignore_index=True)
df["TIME_PERIOD"] = pd.to_datetime(df["TIME_PERIOD"])
df = df.pivot(index="TIME_PERIOD", columns="DATA_TYPE_FM", values="OBS_VALUE").sort_index()

dates_m = df.groupby(df.index.to_period("M")).apply(lambda x: x.index[-1]).strftime("%Y-%m-%d")

spot = df[mats].groupby(df.index.to_period("M")).last()
spot.index = dates_m
spot.index.name = "Date"
spot.to_csv("data/processed/bce_courbe_aaa_spot_mensuel.csv", sep=";")

params = df[sv].groupby(df.index.to_period("M")).last()
params.index = dates_m
params.index.name = "Date"
params.to_csv("data/processed/bce_svensson_params_mensuel.csv", sep=";")

d_last = df.index[-1].strftime("%Y-%m-%d")
arrete = pd.DataFrame({"Maturite": mats, "Mois": mois, "Taux_Spot_Pct": df.loc[df.index[-1], mats].values})
arrete.to_csv(f"data/processed/bce_courbe_aaa_arrete_{d_last}.csv", sep=";", index=False)

eur = pd.read_csv("data/raw/Webstat_Export_fr_ECOFI.INR.FR.FID_PA._Z.D.csv", sep=";", usecols=["time_period", "obs_value"], decimal=",")
eur = eur.dropna().rename(columns={"time_period": "Date", "obs_value": "Euribor_3M_Pct"})
eur["Date"] = pd.to_datetime(eur["Date"])
eur = eur.sort_values("Date")
eur.to_csv("data/processed/euribor_3m_quotidien.csv", sep=";", index=False)

eur_m = eur.groupby(eur["Date"].dt.to_period("M")).last()
eur_m.to_csv("data/processed/euribor_3m_mensuel.csv", sep=";", index=False)
