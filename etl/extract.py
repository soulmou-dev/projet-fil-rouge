import logging
import pandas as pd
import requests
from .config import SOURCES
from datetime import datetime
import time

def _fetch_ods(url: str, date_col: str | None = None, years: int = 10) -> pd.DataFrame:
    """Récupère les données OpenDataSoft v2.1 (/exports/json) filtrées sur les N dernières années."""
    annee_min = datetime.now().year - years
    params = {}

    if date_col == "date":
        params["where"] = f"date >= '{annee_min}-01-01'"
    elif date_col:
        params["where"] = f"{date_col} >= '{annee_min}'"

    response = requests.get(url, params=params, timeout=120)
    response.raise_for_status()
    return pd.DataFrame(response.json())


def _fetch_tabular(url: str) -> pd.DataFrame:
    """Récupère les enregistrements d'une API Tabulaire data.gouv.fr (liste JSON directe)."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()
    return pd.DataFrame(data)


def _fetch_jsonstat(url: str) -> pd.DataFrame:
    """Décode une réponse JSON-stat 2.0 d'Eurostat en DataFrame plat."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()

    dim_ids = data["id"]
    dim_sizes = data["size"]
    values = data["value"]

    # Extraction et tri des catégories pour chaque dimension
    categories = []
    for dim in dim_ids:
        cat_index = data["dimension"][dim]["category"]["index"]
        sorted_codes = [k for k, _ in sorted(cat_index.items(), key=lambda item: item[1])]
        categories.append(sorted_codes)

    # Reconstruction des coordonnées multidimensionnelles à partir de l'index plat
    rows = []
    for idx_str, val in values.items():
        idx = int(idx_str)
        coords = []
        for size in reversed(dim_sizes):
            coords.append(idx % size)
            idx //= size
        coords.reverse()

        row = {dim_ids[i]: categories[i][coords[i]] for i in range(len(dim_ids))}
        row["value"] = val
        rows.append(row)

    return pd.DataFrame(rows)


def extract_source(source_name: str, years: int = 10) -> pd.DataFrame:
    """Extrait une source unique définie dans config.SOURCES avec gestion des erreurs."""
    if source_name not in SOURCES:
        raise ValueError(f"Source inconnue : {source_name}")

    source_cfg = SOURCES[source_name]
    url = source_cfg["url"]
    fmt = source_cfg["format"]
    date_col=source_cfg.get("date_col")

    start_time = time.perf_counter()  # Démarrage du chronomètre

    try:
        logging.info("Début d'extraction : %s (%s)", source_name, fmt)

        if fmt == "ods":
            df = _fetch_ods(url, date_col, years)
        elif fmt == "tabular":
            df = _fetch_tabular(url)
            df = df.head(5)
        elif fmt == "jsonstat":
            df = _fetch_jsonstat(url)
        else:
            raise ValueError(f"Format non supporté '{fmt}' pour '{source_name}'")

        elapsed = time.perf_counter() - start_time  # Calcul de la durée en secondes
        logging.info("Succès : %s (%d lignes extraites en %.2fs)", source_name, len(df), elapsed)
        return df

    except requests.exceptions.Timeout:
        logging.error("Délai d'attente dépassé (30s) pour la source '%s' : %s", source_name, url)
    except requests.exceptions.HTTPError as e:
        logging.error("Erreur HTTP (%s) pour '%s' : %s", e.response.status_code, source_name, e)
    except requests.exceptions.RequestException:
        logging.exception("Erreur réseau lors de l'appel à '%s'", source_name)
    except (KeyError, ValueError, TypeError):
        logging.exception("Erreur de lecture de la structure JSON pour '%s'", source_name)

    return pd.DataFrame()


def extract_all(years: int = 10) -> dict[str, pd.DataFrame]:
    """Boucle sur l'ensemble des endpoints déclarés dans config.SOURCES."""
    return {
        source_name: extract_source(source_name, years)
        for source_name in SOURCES
    }


if __name__ == "__main__":
    from .logger import setup_logger

    setup_logger()
    all_data = extract_all(years=10)

    for name, df in all_data.items():
        print(f"\n{'='*50}")
        print(f"SOURCE : {name} | Lignes : {len(df)}")
        print(f"{'='*50}")
        if not df.empty:
            print(df.head(5))
