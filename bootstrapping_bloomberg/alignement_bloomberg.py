import datetime
import openpyxl
import pandas as pd


def lire_bloomberg_aligne(chemin_xlsx, nom_feuille):
    wb = openpyxl.load_workbook(chemin_xlsx, read_only=True, data_only=True)
    rows = list(wb[nom_feuille].iter_rows(values_only=True))
    r1 = rows[0]

    series = {}
    for c in range(0, len(r1), 2):
        t = r1[c]
        if not t:
            continue
        code = str(t).replace(" Curncy", "").strip()
        if code in series:
            continue
        d_v = {}
        for r in rows[2:]:
            if c + 1 < len(r) and isinstance(r[c], datetime.datetime) and isinstance(r[c + 1], (int, float)):
                d_v[r[c]] = float(r[c + 1])
        series[code] = pd.Series(d_v)

    df = pd.DataFrame(series).sort_index()
    df.index.name = "Date"
    return df


def nettoyer_piliers(df, methode_trous="ffill"):
    piliers_liquides = [
        "EUSWEA", "EUSWEB", "EUSWEC", "EUSWED", "EUSWEE", "EUSWEF",
        "EUSWEG", "EUSWEH", "EUSWEI", "EUSWEJ", "EUSWEK", "EUSWE1",
        "EUSWE2", "EUSWE3", "EUSWE4", "EUSWE5", "EUSWE6", "EUSWE7",
        "EUSWE8", "EUSWE9", "EUSWE10", "EUSWE11", "EUSWE12", "EUSWE15", "EUSWE20"
    ]
    df_clean = df[piliers_liquides].copy()

    if methode_trous == "ffill":
        df_clean = df_clean.ffill().bfill()
    elif methode_trous == "bfill":
        df_clean = df_clean.bfill().ffill()
    elif methode_trous == "interpolate":
        df_clean = df_clean.interpolate(method="time").ffill().bfill()

    df_clean["EUSWE13"] = df_clean["EUSWE12"] + (df_clean["EUSWE15"] - df_clean["EUSWE12"]) * (1 / 3)
    df_clean["EUSWE14"] = df_clean["EUSWE12"] + (df_clean["EUSWE15"] - df_clean["EUSWE12"]) * (2 / 3)
    df_clean["EUSWE16"] = df_clean["EUSWE15"] + (df_clean["EUSWE20"] - df_clean["EUSWE15"]) * (1 / 5)
    df_clean["EUSWE17"] = df_clean["EUSWE15"] + (df_clean["EUSWE20"] - df_clean["EUSWE15"]) * (2 / 5)
    df_clean["EUSWE18"] = df_clean["EUSWE15"] + (df_clean["EUSWE20"] - df_clean["EUSWE15"]) * (3 / 5)
    df_clean["EUSWE19"] = df_clean["EUSWE15"] + (df_clean["EUSWE20"] - df_clean["EUSWE15"]) * (4 / 5)

    ordre = piliers_liquides[:-2] + ["EUSWE13", "EUSWE14", "EUSWE15", "EUSWE16", "EUSWE17", "EUSWE18", "EUSWE19", "EUSWE20"]
    return df_clean[ordre]


if __name__ == "__main__":
    df1 = lire_bloomberg_aligne("raw/Bloomberg_Histo4Y_SwapOIS_au14112013.xlsx", "Bloomberg")
    df1_propre = nettoyer_piliers(df1, methode_trous="ffill")
    df1_propre.to_csv("processed/bloomberg_histo4y_aligne_quotidien.csv", sep=";")

    df2 = lire_bloomberg_aligne("raw/Données Bloomberg.xlsx", "bloomberg")
    df2_propre = nettoyer_piliers(df2, methode_trous="ffill")
    df2_propre.to_csv("processed/bloomberg_donnees_aligne_quotidien.csv", sep=";")

    print("Histo4Y aligne :", df1_propre.shape, "| NaN :", int(df1_propre.isna().sum().sum()))
    print("Donnees aligne :", df2_propre.shape, "| NaN :", int(df2_propre.isna().sum().sum()))
