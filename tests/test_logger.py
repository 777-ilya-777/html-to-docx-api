"""Тестирование настройки журналирования."""

import logging
from unittest.mock import Mock

from src import logger

EXPECTED_HANDLERS = 2


def test_configure_logging(tmp_path, monkeypatch):
    """Проверяет создание журнала и настройку обработчиков."""
    path = tmp_path / "logs" / "journal.log"
    configure = Mock()

    monkeypatch.setattr(logger, "LOG_PATH", path)
    monkeypatch.setattr(logging, "basicConfig", configure)

    logger.configure_logging()

    options = configure.call_args.kwargs
    handlers = options["handlers"]

    try:
        assert path.exists()
        assert options["level"] == logging.INFO
        assert options["format"] == logger.LOG_FORMAT
        assert len(handlers) == EXPECTED_HANDLERS
        assert isinstance(handlers[0], logging.FileHandler)
        assert isinstance(handlers[1], logging.StreamHandler)
    finally:
        for handler in handlers:
            handler.close()
