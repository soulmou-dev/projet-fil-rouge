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

# Catalogue des flux Open Data
SOURCES = {
    "conso_epci": {
        "url": f"{os.getenv('ODRE_BASE_URL')}/conso-epci-annuelle/exports/json",
        "format": "ods",
        "date_col": "annee",
        "table": "conso_epci_annuelle",
    },
    "conso_quotidienne": {
        "url": f"{os.getenv('ODRE_BASE_URL')}/consommation-quotidienne-brute-regionale/exports/json",
        "format": "ods",
        "date_col": "date",
        "table": "conso_quotidienne_regionale",
    },
    "conso_region_annuelle": {
        "url": f"{os.getenv('DATAGOUV_BASE_URL')}/20cbe478-4ee4-42e7-ad54-174f7e1f3a40/data/json/",
        "format": "tabular",   # Liste JSON directe [...]
        "table": "conso_region_annuelle",
    },
    "base_carbone": {
        "url": f"{os.getenv('DATAGOUV_BASE_URL')}/a5393ebb-26cc-4414-bf1c-6c9d60fc0972/data/json/",
        "format": "tabular",
        "table": "base_carbone_ademe",
    },
    "population_regions": {
        "url": f"{os.getenv('OFGL_BASE_URL')}/populations-ofgl-regions/exports/json",
        "format": "ods",
        "date_col": "annee",
        "table": "population_regions",
    },
    "tarifs_elec_residentiel": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_204?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",  # JSON-stat 2.0 (Eurostat Ménages)
        "table": "tarifs_elec_residentiel",
    },
    "tarifs_elec_pro": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_205?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",  # JSON-stat 2.0 (Eurostat Industrie, Tertiaire, Agricole, Autre)
        "table": "tarifs_elec_pro",
    },
    "tarifs_gaz_residentiel": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_202?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",  # JSON-stat 2.0 (Eurostat Ménages Gaz)
        "table": "tarifs_gaz_residentiel",
    },
    "tarifs_gaz_pro": {
        "url": f"{os.getenv('EUROSTAT_BASE_URL')}/nrg_pc_203?geo=FR&currency=EUR&unit=KWH",
        "format": "jsonstat",  # JSON-stat 2.0 (Eurostat Non-ménages Gaz)
        "table": "tarifs_gaz_pro",
    },
}
