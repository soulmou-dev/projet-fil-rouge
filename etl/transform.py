import logging
import pandas as pd

# ==============================================================================
# 1. CONSTRUCTION DES 4 DIMENSIONS (d_temps, d_geographie, d_secteur, d_source_energie)
# ==============================================================================

NOMS_MOIS = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril",
    5: "Mai", 6: "Juin", 7: "Juillet", 8: "Août",
    9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre",
}

# Format : (code, nom, type_energie, categorie, filtre_categorie_ademe, mot_cle, unite_exacte, defaut_mwh)
REFERENTIEL_SOURCES = [
    ("NUC", "Nucléaire", "Electricité", "Non-Renouvelable", "Moyen de production > Conventionnels", "nucléaire", "kgCO2e/kWh", 6.0),
    ("SOL", "Solaire", "Electricité", "Renouvelable", "Moyen de production > Renouvelables", "photovoltaïque", "kgCO2e/kWh", 30.0),
    ("EOL", "Éolien", "Electricité", "Renouvelable", "Moyen de production > Renouvelables", "éolien", "kgCO2e/kWh", 15.0),
    ("HYD", "Hydraulique", "Electricité", "Renouvelable", "Moyen de production > Renouvelables", "hydraulique", "kgCO2e/kWh", 6.0),
    ("BIO", "Bioénergies", "Electricité", "Renouvelable", "Moyen de production > Renouvelables", "biomasse", "kgCO2e/kWh", 30.0),
    ("THER_F", "Thermique fossile", "Electricité", "Non-Renouvelable", "Moyen de production > Conventionnels", "gaz", "kgCO2e/kWh", 450.0),
    ("IMP", "Importations / Échanges", "Electricité", "Non-Renouvelable", "Mix réseau électrique > France continentale > Moyen", "Electricité", "kgCO2e/kWh", 52.0),
    ("GAZ_N", "Gaz naturel", "Gaz", "Non-Renouvelable", "Combustibles > Fossiles > Gazeux > Gaz naturel", "Gaz naturel", "kgCO2e/kWh", 227.0),
]


def _get_saison(mois: int) -> str:
    """Retourne la saison météorologique française associée au numéro du mois (1-12)."""
    if mois in (12, 1, 2):
        return "Hiver"
    if mois in (3, 4, 5):
        return "Printemps"
    if mois in (6, 7, 8):
        return "Été"
    return "Automne"


def build_d_temps(mois_keys: list[str]) -> pd.DataFrame:
    """Construit la dimension d_temps (code_date = AAAAMM, mois, annee, saison)."""
    dates = pd.to_datetime(pd.Series(sorted(set(mois_keys))), format="%Y-%m", errors="coerce").dropna()

    return pd.DataFrame({
        "code_date": dates.dt.year * 100 + dates.dt.month,
        "mois": dates.dt.month.map(NOMS_MOIS),
        "annee": dates.dt.year,
        "saison": dates.dt.month.map(_get_saison),
    }).drop_duplicates(subset=["code_date"]).reset_index(drop=True)


def build_d_geographie(df_pop: pd.DataFrame) -> pd.DataFrame:
    """Construit d_geographie avec le dernier millésime de population connu par région."""
    df = df_pop.copy()
    df["annee"] = pd.to_numeric(df["annee"], errors="coerce")
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["code_region"] = df["code_region"].astype(str).str.zfill(2)

    df = (
        df.sort_values("annee")
        .groupby("code_region", as_index=False)
        .last()[["code_region", "nom_region", "population"]]
    )
    return df

def build_d_secteur() -> pd.DataFrame:
    """Construit le référentiel statique des 5 secteurs."""
    return pd.DataFrame([
        {"code_secteur": "RES", "nom_secteur": "Résidentiel"},
        {"code_secteur": "TER", "nom_secteur": "Tertiaire"},
        {"code_secteur": "IND", "nom_secteur": "Industrie"},
        {"code_secteur": "AGR", "nom_secteur": "Agricole"},
        {"code_secteur": "AUT", "nom_secteur": "Autre"},
    ])


def build_d_source_energie() -> pd.DataFrame:
    """Construit la dimension d_source_energie directement depuis le référentiel."""
    # 1. On génère le DataFrame brut et on ne garde que les colonnes 0, 1, 2 et 3
    df = pd.DataFrame(REFERENTIEL_SOURCES)[[0, 1, 2, 3]]

    df.columns = [
        "code_source_energie",
        "nom_source",
        "type_energie",
        "categorie",
    ]

    return df


# ==============================================================================
# 2. CONSTRUCTION DES 4 TABLES DE FAITS
# ==============================================================================

def _compute_sector_ratios(df_epci: pd.DataFrame) -> pd.DataFrame:
    """Calcule les parts annuelles par secteur (RES, TER, IND, AGR, AUT) pour Élec et Gaz."""
    df = df_epci.copy()
    df["annee"] = pd.to_numeric(df["annee"].astype(str).str.slice(0, 4), errors="coerce")
    df = df.dropna(subset=["code_region", "annee"]).copy()
    df["annee"] = df["annee"].astype(int)
    df["code_region"] = df["code_region"].astype(str).str.strip().str.zfill(2)

    for prefix, tot_col in [("elec", "elec_tot"), ("gaz", "gaz_tot")]:
        tot = pd.to_numeric(df[tot_col], errors="coerce").replace(0, pd.NA)
        for sec in ["res", "ter", "ind", "agr", "aut"]:
            df[f"ratio_{prefix}_{sec}"] = (
                pd.to_numeric(df[f"{prefix}_{sec}"], errors="coerce") / tot
            ).fillna(0.2)

    # Déduplication par sécurité sur (code_region, annee)
    return df.drop_duplicates(subset=["code_region", "annee"], keep="last")

def _get_default_ademe_rows(exclude_codes: set[str] | None = None) -> pd.DataFrame:
    """Génère les lignes de secours depuis REFERENTIEL_SOURCES pour les codes non trouvés."""
    exclude_codes = exclude_codes or set()
    return pd.DataFrame([
        {
            "code_source_energie": code,
            "code_date": pd.NA,
            "facteur_emission_co2": defaut_mwh,
            "unite": unite.replace("kWh", "MWh"),
        }
        for code, _, _, _, _, _, unite, defaut_mwh in REFERENTIEL_SOURCES
        if code not in exclude_codes
    ])

def _build_ademe_history(df_ademe: pd.DataFrame) -> pd.DataFrame:
    """Extrait directement l'historique ADEME sous forme de DataFrame."""
    colonnes_finales = [
        "code_source_energie",
        "code_date",
        "facteur_emission_co2",
        "unite",
    ]

    # Cas de secours : on retourne directement les valeurs par défaut du référentiel
    if df_ademe.empty or "Total poste non décomposé" not in df_ademe.columns:
        return _get_default_ademe_rows()

    df = df_ademe.copy()
    mois_to_num = {nom: num for num, nom in NOMS_MOIS.items()}

    # 1. Construction de code_date (AAAAMM)
    # Priorité à l'année explicite dans le nom (ex: "Electricité - 2016"), sinon date de modification/création
    annee_nom = pd.to_numeric(
        df["Nom base français"].astype(str).str.extract(r"-\s*(20\d{2})")[0],
        errors="coerce",
    )
    col_date = "Date de modification" if "Date de modification" in df.columns else "Date de création"
    date_str = df[col_date].astype(str).str.strip()
    annees_meta = pd.to_numeric(date_str.str.extract(r"(\d{4})")[0], errors="coerce")
    mois_noms = date_str.str.extract(r"([A-Za-zÀ-ÿ]+)")[0].str.capitalize()

    annees = annee_nom.fillna(annees_meta)
    # Si l'année vient du libellé ("- 2016"), on fixe le mois à Janvier (01)
    mois_nums = mois_noms.map(mois_to_num).fillna(1).where(annee_nom.isna(), 1)
    df["code_date"] = (annees * 100 + mois_nums).astype("Int64")

    # 2. Nettoyage et conversion du facteur d'émission (kWh -> MWh)
    val_num = pd.to_numeric(
        df["Total poste non décomposé"].astype(str).str.replace(",", "."),
        errors="coerce",
    )
    df["facteur_emission_co2"] = (val_num * 1000.0).round(2)

    # 3. Normalisation de la colonne unité et fusion Nom base + Nom attribut
    unite_brute = df["Unité français"].astype(str).str.strip()
    nom_complet = (
        df["Nom base français"].fillna("").astype(str)
        + " "
        + df.get("Nom attribut français", pd.Series("", index=df.index)).fillna("").astype(str)
    )

    # 4. Association avec le référentiel
    df["code_source_energie"] = pd.NA
    for code, _, _, _, cat_ademe, mot_cle, unite, _ in REFERENTIEL_SOURCES:
        masque_unite = (
            unite_brute.isin(["kgCO2e/kWh", "kgCO2e/kWh PCI"])
            if code == "GAZ_N"
            else (unite_brute == unite)
        )
        masque = (
            df["Code de la catégorie"].astype(str).str.contains(cat_ademe, case=False, na=False, regex=False)
            & nom_complet.str.contains(mot_cle, case=False, na=False, regex=False)
            & masque_unite
        )
        df.loc[masque & df["code_source_energie"].isna(), "code_source_energie"] = code

    # 5. Conversion de la colonne unité
    df["unite"] = unite_brute.str.replace("kWh", "MWh")

    # 6. Filtrage final
    df_final = (
        df.dropna(subset=["code_source_energie", "code_date", "facteur_emission_co2"])
        [colonnes_finales]
        .drop_duplicates(subset=["code_source_energie", "code_date"], keep="last")
        .sort_values(["code_source_energie", "code_date"])
        .reset_index(drop=True)
    )

    # 7. Complément de sécurité si une source du référentiel est absente de df_ademe
    df_manquantes = _get_default_ademe_rows(exclude_codes=set(df_final["code_source_energie"]))
    if not df_manquantes.empty:
        df_final = pd.concat([df_final, df_manquantes], ignore_index=True)

    return df_final


def _get_facteur_emission(
    df_ademe_hist: pd.DataFrame,
    code_source: str,
    code_date: int,
) -> float:
    """Retourne le dernier facteur d'émission ADEME valide à ou avant code_date (AAAAMM)."""
    sub = df_ademe_hist[df_ademe_hist["code_source_energie"] == code_source]
    if sub.empty:
        return 0.0

    # 1. Révision ADEME la plus récente <= code_date
    valides = sub[sub["code_date"].notna() & (sub["code_date"] <= code_date)]
    if not valides.empty:
        return float(valides.iloc[-1]["facteur_emission_co2"])

    # 2. Révision la plus ancienne disponible ou valeur par défaut (code_date = NA)
    return float(sub.iloc[0]["facteur_emission_co2"])


def build_facts_conso_et_pollution(
    df_conso: pd.DataFrame,
    df_eco2mix: pd.DataFrame,
    df_epci: pd.DataFrame,
    df_pop: pd.DataFrame,
    df_ademe: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Génère f_consommation_electricite_france, f_consommation_gaz_france et f_pollution_france."""
    ratios = _compute_sector_ratios(df_epci)

    # Historique mensuel des facteurs ADEME + valeurs de secours issues de REFERENTIEL_SOURCES
    df_ademe_hist = _build_ademe_history(df_ademe)

    pop = df_pop.copy()
    pop["annee"] = pd.to_numeric(pop["annee"], errors="coerce")
    pop = pop.dropna(subset=["code_region", "annee"]).copy()
    pop["annee"] = pop["annee"].astype(int)
    pop["code_region"] = pop["code_region"].astype(str).str.strip().str.zfill(2)
    pop["population"] = pd.to_numeric(pop["population"], errors="coerce").fillna(0)
    pop = pop.drop_duplicates(subset=["code_region", "annee"], keep="last")

    # Fusion consommation brute + mix éCO2mix sur (code_region, mois_key)
    c = df_conso.copy()
    c["code_region"] = c["code_insee_region"].astype(str).str.zfill(2)
    e = df_eco2mix.copy()
    e["code_region"] = e["code_insee_region"].astype(str).str.zfill(2)

    merged = pd.merge(c, e, on=["code_region", "mois_key"], how="left")
    merged["annee"] = pd.to_numeric(merged["mois_key"].astype(str).str.slice(0, 4), errors="coerce")
    merged["mois"] = pd.to_numeric(merged["mois_key"].astype(str).str.slice(5, 7), errors="coerce")
    merged = merged.dropna(subset=["annee", "mois"]).copy()
    merged["annee"] = merged["annee"].astype(int)
    merged["mois"] = merged["mois"].astype(int)
    merged["code_date"] = merged["annee"] * 100 + merged["mois"]


    # Jointure population annuelle et ratios sectoriels annuels
    merged = pd.merge(merged, pop[["code_region", "annee", "population"]], on=["code_region", "annee"], how="left")
    merged = pd.merge(merged, ratios, on=["code_region", "annee"], how="left")

    secteurs = [("RES", "res"), ("TER", "ter"), ("IND", "ind"), ("AGR", "agr"), ("AUT", "aut")]
    filieres_elec = [
        ("NUC", "prod_nuc_mw"),
        ("SOL", "prod_sol_mw"),
        ("EOL", "prod_eol_mw"),
        ("HYD", "prod_hyd_mw"),
        ("BIO", "prod_bio_mw"),
        ("THER_F", "prod_ther_mw"),
    ]

    rows_elec, rows_gaz, rows_poll = [], [], []

    for _, r in merged.iterrows():
        code_reg = r["code_region"]
        mois_num = int(r["mois"])
        code_date = int(r["code_date"])
        saison = _get_saison(mois_num)
        pop_val = float(r["population"]) if pd.notna(r["population"]) else 0.0

        # --- A. GAZ NATUREL (pas horaire -> facteur 1.0) ---
        gaz_mwh_total = float(r.get("gaz_mw") or 0.0) * 1.0
        if gaz_mwh_total > 0:
            fe_gaz = _get_facteur_emission(df_ademe_hist, "GAZ_N", code_date)
            facteur_meteo = (
                float(r["facteur_meteo_gaz"])
                if saison in ("Hiver", "Automne") and pd.notna(r.get("facteur_meteo_gaz"))
                else 1.0
            )
            for code_sec, suffix in secteurs:
                ratio_g = float(r[f"ratio_gaz_{suffix}"]) if pd.notna(r.get(f"ratio_gaz_{suffix}")) else 0.2
                vol_g = round(gaz_mwh_total * ratio_g, 2)
                vol_hab_g = round(vol_g / pop_val, 4) if pop_val > 0 else 0.0
                rows_gaz.append({
                    "volume_mwh": vol_g,
                    "volume_normalise_mwh": round(vol_g * facteur_meteo, 2),
                    "volume_par_habitant_mwh": vol_hab_g,
                    "code_date": code_date,
                    "code_region": code_reg,
                    "code_secteur": code_sec,
                    "code_source_energie": "GAZ_N",
                })
                rows_poll.append({
                    "emission_totale_co2_kg": round(vol_g * fe_gaz, 2),
                    "intensite_carbone_g_kwh": round(fe_gaz, 2),
                    "code_date": code_date,
                    "code_region": code_reg,
                    "code_secteur": code_sec,
                    "code_source_energie": "GAZ_N",
                })

        # --- B. ÉLECTRICITÉ (pas 30 min -> facteur 0.5) ---
        elec_mwh_total = float(r.get("elec_mw") or 0.0) * 0.5
        if elec_mwh_total > 0:
            prods_mwh = {code: max(0.0, float(r.get(col) or 0.0) * 0.5) for code, col in filieres_elec}
            ech_mwh = float(r.get("ech_mw") or 0.0) * 0.5
            # Importations nettes si ech_physiques > 0
            prods_mwh["IMP"] = max(0.0, ech_mwh)
            somme_offre = sum(prods_mwh.values())

            parts = (
                {k: v / somme_offre for k, v in prods_mwh.items()}
                if somme_offre > 0
                else {"NUC": 1.0}
            )

            # Pré-calcul des facteurs d'émission par filière pour le mois en cours
            fe_mois = {
                code_src: _get_facteur_emission(df_ademe_hist, code_src, code_date)
                for code_src in parts
            }

            for code_sec, suffix in secteurs:
                ratio_e = float(r[f"ratio_elec_{suffix}"]) if pd.notna(r.get(f"ratio_elec_{suffix}")) else 0.2
                vol_sec = elec_mwh_total * ratio_e

                for code_src, part_src in parts.items():
                    if part_src <= 0:
                        continue
                    vol_filiere = round(vol_sec * part_src, 2)
                    vol_hab_e = round(vol_filiere / pop_val, 4) if pop_val > 0 else 0.0
                    fe_val = fe_mois[code_src]
                    rows_elec.append({
                        "volume_mwh": vol_filiere,
                        "volume_par_habitant_mwh": vol_hab_e,
                        "code_date": code_date,
                        "code_region": code_reg,
                        "code_secteur": code_sec,
                        "code_source_energie": code_src,
                    })
                    rows_poll.append({
                        "emission_totale_co2_kg": round(vol_filiere * fe_mois[code_src], 2),
                        "intensite_carbone_g_kwh": round(fe_val, 2),
                        "code_date": code_date,
                        "code_region": code_reg,
                        "code_secteur": code_sec,
                        "code_source_energie": code_src,
                    })

    return pd.DataFrame(rows_elec), pd.DataFrame(rows_gaz), pd.DataFrame(rows_poll)

# ==============================================================================
# 3. TARIFS EUROSTAT (ÉLECTRICITÉ & GAZ -> €/MWh SUR LES 5 SECTEURS MENSUELS)
# ==============================================================================

def _normalize_eurostat(
    df_res: pd.DataFrame,
    df_pro: pd.DataFrame,
    res_code: str,
    pro_mapping: dict[str, str],
    type_energie: str,
) -> pd.DataFrame:
    """Harmonise les tarifs Eurostat (€/kWh -> €/MWh) et ventile les semestres en mois."""
    # TTC (I_TAX) pour le résidentiel et Hors TVA (X_TAX) pour les secteurs professionnels
    res = df_res[(df_res["nrg_cons"] == res_code) & (df_res["tax"] == "I_TAX")].copy()
    res["code_secteur"] = "RES"
    res["regime_taxe"] = "I_TAX"

    pro = df_pro[(df_pro["nrg_cons"].isin(pro_mapping.keys())) & (df_pro["tax"] == "X_TAX")].copy()
    pro["code_secteur"] = pro["nrg_cons"].map(pro_mapping)
    pro_agg = (
        pro.groupby(["time", "code_secteur"], as_index=False)["value"]
        .mean()
        .assign(regime_taxe="X_TAX")
    )

    other = (
        pro.groupby(["time"], as_index=False)["value"]
        .mean()
        .assign(code_secteur="AUT", regime_taxe="X_TAX")
    )

    cols = ["time", "code_secteur", "regime_taxe", "value"]
    semestriel = pd.concat([res[cols], pro_agg[cols], other[cols]], ignore_index=True)

    # Ventilation S1 -> mois 01..06 et S2 -> mois 07..12 + conversion €/kWh -> €/MWh (* 1000)
    rows = []
    for _, r in semestriel.iterrows():
        time_str = str(r["time"])  # Ex: "2024-S1"
        if "-S" not in time_str or pd.isna(r["value"]):
            continue
        annee_str, sem_str = time_str.split("-S")
        annee = int(annee_str)
        mois_liste = range(1, 7) if sem_str == "1" else range(7, 13)
        tarif_mwh = round(float(r["value"]) * 1000.0, 2)

        for m in mois_liste:
            rows.append({
                "tarif_reglemente_mwh": tarif_mwh,
                "type_energie": type_energie,
                "regime_taxe": r["regime_taxe"],
                "code_date": annee * 100 + m,
                "code_secteur": r["code_secteur"],
            })

    return pd.DataFrame(rows)


def build_f_tarifs_france(
    df_elec_res: pd.DataFrame,
    df_elec_pro: pd.DataFrame,
    df_gaz_res: pd.DataFrame,
    df_gaz_pro: pd.DataFrame,
) -> pd.DataFrame:
    """Génère la table de faits f_tarifs_france complète (Électricité + Gaz sur 5 secteurs)."""
    mapping_elec = {
        "MWH_LT20": "AGR",
        "MWH20-499": "TER",
        "MWH500-1999": "TER",
        "MWH2000-19999": "IND",
        "MWH20000-69999": "IND",
        "MWH70000-149999": "IND",
        "MWH_GE150000": "IND",
    }
    mapping_gaz = {
        "GJ_LT1000": "AGR",
        "GJ1000-9999": "TER",
        "GJ10000-99999": "TER",
        "GJ100000-999999": "IND",
        "GJ1000000-3999999": "IND",
        "GJ_GE4000000": "IND",
    }

    t_elec = _normalize_eurostat(df_elec_res, df_elec_pro, "KWH2500-4999", mapping_elec, "Electricité")
    t_gaz = _normalize_eurostat(df_gaz_res, df_gaz_pro, "GJ20-199", mapping_gaz, "Gaz")
    return pd.concat([t_elec, t_gaz], ignore_index=True)

# ==============================================================================
# 4. ORCHESTRATEUR DE TRANSFORMATION GLOBALE
# ==============================================================================

def transform_all(raw_data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Transforme l'ensemble des DataFrames extraits en tables prêtes pour MariaDB."""
    logging.info("Début de la phase de transformation (Transform)...")

    # 1. Dimensions indépendantes du temps
    d_geographie = build_d_geographie(raw_data["population_regions"])
    d_secteur = build_d_secteur()
    d_source_energie = build_d_source_energie()

    # 2. Tables de faits
    f_elec, f_gaz, f_poll = build_facts_conso_et_pollution(
        df_conso=raw_data["conso_quotidienne"],
        df_eco2mix=raw_data["eco2mix_regional"],
        df_epci=raw_data["conso_epci"],
        df_pop=raw_data["population_regions"],
        df_ademe=raw_data["base_carbone"],
    )

    f_tarifs = build_f_tarifs_france(
        df_elec_res=raw_data["tarifs_elec_residentiel"],
        df_elec_pro=raw_data["tarifs_elec_pro"],
        df_gaz_res=raw_data["tarifs_gaz_residentiel"],
        df_gaz_pro=raw_data["tarifs_gaz_pro"],
    )

    # 3. Construction de d_temps uniquement sur les mois ayant des mesures de consommation/pollution
    all_codes_date = pd.concat([
        f_elec["code_date"],
        f_gaz["code_date"],
        f_poll["code_date"],
    ]).dropna().unique()
    mois_keys = [f"{int(cd) // 100}-{int(cd) % 100:02d}" for cd in all_codes_date]
    d_temps = build_d_temps(mois_keys)

    # 4. Filtrage de sécurité sur les clés étrangères valides
    valid_dates = set(d_temps["code_date"])
    valid_regions = set(d_geographie["code_region"])

    f_elec = f_elec[f_elec["code_date"].isin(valid_dates) & f_elec["code_region"].isin(valid_regions)]
    f_gaz = f_gaz[f_gaz["code_date"].isin(valid_dates) & f_gaz["code_region"].isin(valid_regions)]
    f_poll = f_poll[f_poll["code_date"].isin(valid_dates) & f_poll["code_region"].isin(valid_regions)]
    f_tarifs = f_tarifs[f_tarifs["code_date"].isin(valid_dates)]

    tables = {
        "d_temps": d_temps,
        "d_geographie": d_geographie,
        "d_secteur": d_secteur,
        "d_source_energie": d_source_energie,
        "f_consommation_electricite_france": f_elec,
        "f_consommation_gaz_france": f_gaz,
        "f_pollution_france": f_poll,
        "f_tarifs_france": f_tarifs,
    }

    for name, df in tables.items():
        logging.info("Table transformée prête : %s (%d lignes)", name, len(df))

    return tables
