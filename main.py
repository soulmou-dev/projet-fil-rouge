import argparse
import time
import logging
from etl import extract_all, load_all, setup_logger, transform_all

def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline ETL Énergie France (ODRE / Eurostat / ADEME)")
    parser.add_argument(
        "--mode",
        choices=["upsert", "clear"],
        default="upsert",
        help="Mode de chargement : 'upsert' (mise à jour incrémentale) ou 'clear' (vidage complet avant insertion).",
    )
    parser.add_argument(
        "--years",
        type=int,
        default=10,
        help="Nombre d'années historiques à extraire (défaut : 10).",
    )
    args = parser.parse_args()

    setup_logger()
    start = time.perf_counter()
    logging.info("=== DÉMARRAGE DU PIPELINE ETL (mode=%s, années=%d) ===", args.mode, args.years)

    raw_data = extract_all(years=args.years)
    tables = transform_all(raw_data)
    load_all(tables, mode=args.mode)

    logging.info("=== PIPELINE ETL TERMINÉ EN %.2fs ===", time.perf_counter() - start)

if __name__ == "__main__":
    main()
