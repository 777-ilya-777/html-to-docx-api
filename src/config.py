"""Загрузка конфигурации приложения."""

from configparser import ConfigParser
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.ini"
MIN_POLL_INTERVAL = 0


def load_poll_interval():
    """Возвращает интервал ожидания фонового процесса."""
    config = ConfigParser()

    if not config.read(CONFIG_PATH, encoding="utf-8"):
        raise FileNotFoundError(CONFIG_PATH)

    interval = config.getint("worker", "poll_interval")

    if interval <= MIN_POLL_INTERVAL:
        raise ValueError("Интервал ожидания должен быть положительным")

    return interval
