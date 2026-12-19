import pandas as pd


def _normalize_eurostat(
    df_res: pd.DataFrame,
    df_pro: pd.DataFrame,
    res_code: str,
    pro_mapping: dict[str, str],
) -> pd.DataFrame:
    """Harmonise les séries Eurostat Ménages et Non-ménages sur les 5 secteurs cibles."""
    # 1. Secteur Résidentiel
    res = df_res[df_res["nrg_cons"] == res_code].copy()
    res["secteur"] = "Résidentiel"

    # 2. Secteurs Agricole, Tertiaire et Industrie
    pro = df_pro[df_pro["nrg_cons"].isin(pro_mapping.keys())].copy()
    pro["secteur"] = pro["nrg_cons"].map(pro_mapping)
    pro_agg = pro.groupby(["time", "tax", "secteur"], as_index=False)["value"].mean()

    # 3. Secteur "Autre" : moyenne globale des tranches pro valides par période
    other = (
        pro.groupby(["time", "tax"], as_index=False)["value"]
        .mean()
        .assign(secteur="Autre")
    )

    return pd.concat([res[["time", "tax", "secteur", "value"]], pro_agg, other], ignore_index=True)


def normalize_elec_sectors(df_res: pd.DataFrame, df_pro: pd.DataFrame) -> pd.DataFrame:
    """Applique le mapping des 5 secteurs pour les tarifs d'électricité Eurostat."""
    mapping_elec_pro = {
        "MWH_LT20": "Agricole",
        "MWH20-499": "Tertiaire",
        "MWH500-1999": "Tertiaire",
        "MWH2000-19999": "Industrie",
        "MWH20000-69999": "Industrie",
        "MWH70000-149999": "Industrie",
        "MWH_GE150000": "Industrie",
    }
    return _normalize_eurostat(df_res, df_pro, res_code="KWH2500-4999", pro_mapping=mapping_elec_pro)


def normalize_gas_sectors(df_res: pd.DataFrame, df_pro: pd.DataFrame) -> pd.DataFrame:
    """Applique le mapping des 5 secteurs pour les tarifs de gaz Eurostat."""
    mapping_gas_pro = {
        "GJ_LT1000": "Agricole",
        "GJ1000-9999": "Tertiaire",
        "GJ10000-99999": "Tertiaire",
        "GJ100000-999999": "Industrie",
        "GJ1000000-3999999": "Industrie",
        "GJ_GE4000000": "Industrie",
    }
    return _normalize_eurostat(df_res, df_pro, res_code="GJ20-199", pro_mapping=mapping_gas_pro)
