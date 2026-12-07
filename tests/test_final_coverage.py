"""Проверка оставшихся ветвей приложения."""

from unittest.mock import Mock

import pytest

from src import worker
from src.models import Session
from src.storage import FileStorage

SESSION_UID = 101
TIMESTAMP = 100
POLL_INTERVAL = 5
EXPECTED_SLEEP_CALLS = 2


def test_file_storage_update(tmp_path):
    """Проверяет обновление существующей записи JSON."""
    storage = FileStorage(tmp_path)
    session = Session(SESSION_UID, TIMESTAMP, "ru-RU")

    storage.add("session", session)

    updated = storage.update("session", SESSION_UID, {"locale": "en-US"})

    expected = Session(SESSION_UID, TIMESTAMP, "en-US")

    assert updated == expected

    reopened = FileStorage(tmp_path)
    assert reopened.query("session", SESSION_UID) == expected


def test_worker_continues_after_sleep(monkeypatch):
    """Проверяет повторение цикла после ожидания задач."""
    storage = Mock()
    pending = Mock(return_value=[])
    sleeping = Mock(side_effect=[None, KeyboardInterrupt])

    monkeypatch.setattr(worker, "get_pending_prompts", pending)
    monkeypatch.setattr(worker, "sleep", sleeping)

    with pytest.raises(KeyboardInterrupt):
        worker.run_worker(storage, POLL_INTERVAL)

    assert sleeping.call_count == EXPECTED_SLEEP_CALLS
    sleeping.assert_called_with(POLL_INTERVAL)
