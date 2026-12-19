"""
logger.py – Configuration centralisée du journal d'exécution (module logging).
"""
import logging
from pathlib import Path
from .config import LOG_FILE


def setup_logger(log_file: Path = LOG_FILE, console: bool = True) -> None:
    """Prépare la journalisation dans logs/etl.log et, si demandé, dans le terminal."""
    log_file.parent.mkdir(parents=True, exist_ok=True)

    handlers = [logging.FileHandler(log_file, encoding="utf-8")]
    if console:
        handlers.append(logging.StreamHandler())

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(message)s",
        handlers=handlers,
        force=True,
    )


if __name__ == "__main__":
    setup_logger()
    logging.info("Test du journal : ce message apparaît à l'écran et dans %s", LOG_FILE)
