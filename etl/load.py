import logging
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.dialects.mysql import insert
from .config import BASE_DIR, DATABASE_URL

ORDRE_DIMENSIONS = ["d_temps", "d_geographie", "d_secteur", "d_source_energie"]
ORDRE_FAITS = [
    "f_consommation_electricite_france",
    "f_consommation_gaz_france",
    "f_pollution_france",
    "f_tarifs_france",
]

def _mysql_upsert(table, conn, keys, data_iter):
    """Callback interne pour exécuter INSERT ... ON DUPLICATE KEY UPDATE sur MariaDB."""
    records = [dict(zip(keys, row)) for row in data_iter]
    if not records:
        return

    stmt = insert(table.table).values(records)
    pk_cols = {col.name for col in table.table.primary_key}
    update_cols = {col: stmt.inserted[col] for col in keys if col not in pk_cols}

    conn.execute(stmt.on_duplicate_key_update(**update_cols))

def init_schema(schema_path: Path = BASE_DIR / "sql" / "schema.sql"):
    """Crée la base si nécessaire et exécute schema.sql proprement, puis retourne l'engine."""
    # 1. Connexion au serveur sans base cible pour garantir que la DB existe
    server_url = DATABASE_URL.rsplit("/", 1)[0] + "?charset=utf8mb4"
    db_name = DATABASE_URL.rsplit("/", 1)[1].split("?")[0]
    root_engine = create_engine(server_url)
    with root_engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
    root_engine.dispose()

    # 2. Connexion à la base cible et exécution des CREATE TABLE IF NOT EXISTS
    engine = create_engine(DATABASE_URL)
    if not schema_path.exists():
        logging.warning("Fichier schema.sql introuvable à %s, création ignorée.", schema_path)
        return engine

    raw_sql = schema_path.read_text(encoding="utf-8")
    # Nettoyage des lignes de commentaires '--' avant découpage par ';'
    clean_lines = [line for line in raw_sql.splitlines() if not line.strip().startswith("--")]
    clean_sql = "\n".join(clean_lines)

    with engine.begin() as conn:
        for statement in clean_sql.split(";"):
            stmt = statement.strip()
            if stmt:
                conn.execute(text(stmt))

    logging.info("Schéma MariaDB vérifié/initialisé avec succès.")
    return engine

def clear_tables(engine) -> None:
    """Vide toutes les tables de faits puis de dimensions proprement."""
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table_name in ORDRE_FAITS + ORDRE_DIMENSIONS:
            conn.execute(text(f"TRUNCATE TABLE `{table_name}`"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    logging.info("Toutes les tables de l'entrepôt ont été vidées (mode clear).")

def load_all(tables: dict[str, pd.DataFrame], mode: str = "upsert") -> None:
    """Charge les 4 dimensions puis les 4 tables de faits dans MariaDB."""
    engine = init_schema()

    if mode == "clear":
        clear_tables(engine)

    insert_method = _mysql_upsert if mode == "upsert" else "multi"

    for table_name in ORDRE_DIMENSIONS + ORDRE_FAITS:
        df = tables.get(table_name, pd.DataFrame())
        if df.empty:
            logging.warning("Table vide ignorée lors du chargement : %s", table_name)
            continue

        df.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            chunksize=1000,
            method=insert_method,
        )
        logging.info("Chargement MariaDB réussi : %s (%d lignes en mode %s)", table_name, len(df), mode)
