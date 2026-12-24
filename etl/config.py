import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = BASE_DIR / "logs" / "etl.log"

DATABASE_URL = (
    f"mysql+pymysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '3306')}"
    f"/{os.getenv('DB_NAME')}?charset=utf8mb4"
)

# Catalogue des flux Open Data pré-agrégés à la maille cible
SOURCES = {
    "conso_epci": {
        "url": f"{os.getenv('ODRE_BASE_URL')}/conso-epci-annuelle/records",
        "format": "ods",
        "date_col": "annee",
        "select": (
            "code_regions as code_region, annee, "
            "sum(e_consoa) as elec_agr, "
            "sum(e_consoi) as elec_ind, "
            "sum(e_consor) as elec_res, "
            "sum(e_consot) as elec_ter, "
            "sum(e_consona) as elec_aut, "
            "sum(e_consototale) as elec_tot, "
            "sum(g_consoa) as gaz_agr, "
            "sum(g_consoi) as gaz_ind, "
            "sum(g_consor) as gaz_res, "
            "sum(g_consot) as gaz_ter, "
            "sum(g_consona) as gaz_aut, "
            "sum(g_consototale) as gaz_tot"
        ),
        "group_by": "code_regions, annee",
    },
    "conso_quotidienne": {
        "url": f"{os.getenv('ODRE_BASE_URL')}/consommation-quotidienne-brute-regionale/records",
        "format": "ods",
        "date_col": "date",
        "select": (
            "code_insee_region, "
            "mois_key, "
            "sum(consommation_brute_electricite_rte) as elec_mw, "
            "sum(consommation_brute_gaz_totale) as gaz_mw"
        ),
        "group_by": "code_insee_region, date_format(date, 'YYYY-MM') as mois_key",
    },
    "eco2mix_regional": {
        "url": f"{os.getenv('ODRE_BASE_URL')}/eco2mix-regional-cons-def/records",
        "format": "ods",
        "date_col": "date_heure",
        "select": (
            "code_insee_region, "
            "mois_key, "
            "sum(nucleaire) as prod_nuc_mw, "
            "sum(solaire) as prod_sol_mw, "
             # Le champ brut 'eolien' est typé en texte (string) par ODRÉ, ce qui bloque sum(eolien) en ODSQL (erreur 400).
            # On additionne donc les deux sous-filières numériques (terrestre + offshore) qui forment la production éolienne totale.
            "sum(eolien_terrestre) + sum(eolien_offshore) as prod_eol_mw, "
            "sum(hydraulique) as prod_hyd_mw, "
            "sum(bioenergies) as prod_bio_mw, "
            "sum(thermique) as prod_ther_mw, "
            "sum(ech_physiques) as ech_mw"
        ),
        "group_by": "code_insee_region, date_format(date_heure, 'YYYY-MM') as mois_key",
    },
    "population_regions": {
        "url": f"{os.getenv('OFGL_BASE_URL')}/populations-ofgl-regions/records",
        "format": "ods",
        "date_col": "annee",
        "select": "annee, insee as code_region, reg_name as nom_region, ptot as population",
    },
    "base_carbone": {
        "url": f"{os.getenv('DATAGOUV_BASE_URL')}/a5393ebb-26cc-4414-bf1c-6c9d60fc0972/data/json/",
        "format": "tabular",
        "params": {
            "Type Ligne__exact": "Elément",
            "Statut de l'élément__contains": "Valide",
            "Localisation géographique__contains": "France",
        },
 },

    "tarifs_elec_residentiel": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_204?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",
    },
    "tarifs_elec_pro": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_205?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",
    },
    "tarifs_gaz_residentiel": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_202?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",
    },
    "tarifs_gaz_pro": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_203?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",

    },
}
