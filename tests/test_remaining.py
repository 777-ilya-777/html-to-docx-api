"""Тестирование оставшихся ветвей приложения."""

import runpy
import sys
from unittest.mock import Mock

import pytest
from bottle import Bottle

from src import config, logger, ws_server
from src.storage import FileStorage


def run_entrypoint(monkeypatch, module):
    """Выполняет точку входа без повторного импорта."""
    monkeypatch.delitem(sys.modules, module, raising=False)
    runpy.run_module(module, run_name="__main__")


def test_unknown_file_entity(tmp_path):
    """Проверяет неизвестную сущность JSON-хранилища."""
    storage = FileStorage(tmp_path)

    with pytest.raises(ValueError):
        storage.query("unknown")


def test_api_entrypoint(monkeypatch):
    """Проверяет точку входа HTTP API."""
    running = Mock()
    monkeypatch.setattr(Bottle, "run", running)

    run_entrypoint(monkeypatch, "src.api")

    running.assert_called_once_with(host="127.0.0.1", port=8080, debug=True)


def test_worker_entrypoint(monkeypatch):
    """Проверяет точку входа фонового процесса."""
    monkeypatch.setattr(logger, "configure_logging", Mock())
    monkeypatch.setattr(
        config,
        "load_poll_interval",
        Mock(side_effect=KeyboardInterrupt),
    )

    run_entrypoint(monkeypatch, "src.worker")


def test_websocket_entrypoint(monkeypatch):
    """Проверяет точку входа WebSocket-сервера."""
    running = Mock()

    def stop_run(coroutine):
        """Закрывает корутину перед остановкой."""
        coroutine.close()
        raise KeyboardInterrupt

    running.side_effect = stop_run
    monkeypatch.setattr(ws_server.asyncio, "run", running)

    run_entrypoint(monkeypatch, "src.ws_server")

    running.assert_called_once()


def test_cli_entrypoint(monkeypatch, tmp_path):
    """Проверяет запуск преобразования из командной строки."""
    source = tmp_path / "source.html"
    output = tmp_path / "result.docx"

    source.write_text("<body>Text</body>", encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["cli", str(source), str(output)])

    run_entrypoint(monkeypatch, "src.cli")

    assert output.is_file()
