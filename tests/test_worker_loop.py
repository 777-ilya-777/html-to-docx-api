"""Тестирование жизненного цикла фонового процесса."""

import logging
from unittest.mock import Mock

import pytest

from src import worker

POLL_INTERVAL = 5
PROMPT_UID = 101
CURRENT_TIMESTAMP = 100
INITIAL_UPDATED = 0
EXPECTED_PENDING_CALLS = 2


def test_conversion_os_error(monkeypatch):
    """Проверяет исключение при запуске CLI."""
    conversion = Mock(side_effect=OSError("Cannot start CLI"))

    monkeypatch.setattr(worker, "run_conversion", conversion)

    response, status, error = worker.convert_prompt(Mock(), Mock())

    assert response == ""
    assert status == "error"
    assert error == "Cannot start CLI"


def test_worker_empty_queue(monkeypatch):
    """Проверяет ожидание при отсутствии задач."""
    storage = Mock()
    pending = Mock(return_value=[])
    waiting = Mock(side_effect=KeyboardInterrupt)

    monkeypatch.setattr(worker, "get_pending_prompts", pending)
    monkeypatch.setattr(worker, "sleep", waiting)

    with pytest.raises(KeyboardInterrupt):
        worker.run_worker(storage, POLL_INTERVAL)

    assert pending.call_count == EXPECTED_PENDING_CALLS
    pending.assert_called_with(storage, INITIAL_UPDATED)
    waiting.assert_called_once_with(POLL_INTERVAL)


def test_worker_processes_prompt(monkeypatch):
    """Проверяет обработку задачи и обновление времени."""
    storage = Mock()
    prompt = Mock(uid=PROMPT_UID)

    pending = Mock(side_effect=[[prompt], [], []])
    processing = Mock()
    waiting = Mock(side_effect=KeyboardInterrupt)

    monkeypatch.setattr(worker, "get_pending_prompts", pending)
    monkeypatch.setattr(worker, "process_prompt", processing)
    monkeypatch.setattr(worker, "sleep", waiting)
    monkeypatch.setattr(worker, "time", lambda: CURRENT_TIMESTAMP)

    with pytest.raises(KeyboardInterrupt):
        worker.run_worker(storage, POLL_INTERVAL)

    processing.assert_called_once_with(storage, prompt)

    pending.assert_any_call(storage, CURRENT_TIMESTAMP)

    waiting.assert_called_once_with(POLL_INTERVAL)


def test_main_stops_worker(monkeypatch, caplog):
    """Проверяет корректную остановку процесса."""
    storage = Mock()
    running = Mock(side_effect=KeyboardInterrupt)

    monkeypatch.setattr(worker, "configure_logging", Mock())
    monkeypatch.setattr(
        worker,
        "load_poll_interval",
        Mock(return_value=POLL_INTERVAL),
    )
    monkeypatch.setattr(
        worker,
        "PonyStorage",
        Mock(return_value=storage),
    )
    monkeypatch.setattr(worker, "run_worker", running)

    with caplog.at_level(logging.INFO):
        worker.main()

    running.assert_called_once_with(storage, POLL_INTERVAL)

    assert "Worker stopped" in caplog.text


def test_main_handles_error(monkeypatch, caplog):
    """Проверяет журналирование критической ошибки."""
    monkeypatch.setattr(worker, "configure_logging", Mock())
    monkeypatch.setattr(
        worker,
        "load_poll_interval",
        Mock(side_effect=ValueError("Invalid config")),
    )

    with pytest.raises(ValueError):
        worker.main()

    assert "Worker failed" in caplog.text


def test_worker_recovers_pending_prompt(monkeypatch):
    """Проверяет обработку пропущенной по времени задачи."""
    storage = Mock()
    first = Mock()
    second = Mock()
    pending = Mock(side_effect=[[first], [], [second], [], []])
    processing = Mock()
    waiting = Mock(side_effect=KeyboardInterrupt)

    monkeypatch.setattr(worker, "get_pending_prompts", pending)
    monkeypatch.setattr(worker, "process_prompt", processing)
    monkeypatch.setattr(worker, "sleep", waiting)
    monkeypatch.setattr(worker, "time", lambda: CURRENT_TIMESTAMP)

    with pytest.raises(KeyboardInterrupt):
        worker.run_worker(storage, POLL_INTERVAL)

    processing.assert_any_call(storage, first)
    processing.assert_any_call(storage, second)
    pending.assert_any_call(storage, CURRENT_TIMESTAMP)
    waiting.assert_called_once_with(POLL_INTERVAL)
