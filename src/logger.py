"""Настройка журналирования фонового процесса."""

import logging
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "journal.log"

LOG_FORMAT = "%(asctime)s %(levelname)s %(message)s"


def configure_logging():
    """Настраивает вывод сообщений в файл и терминал."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
