"""Тестирование конфигурации фонового процесса."""

import pytest

from src import config

VALID_INTERVAL = 5


def write_config(tmp_path, monkeypatch, content):
    """Создаёт временный конфигурационный файл."""
    path = tmp_path / "config.ini"
    path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", path)


def test_valid_config(tmp_path, monkeypatch):
    """Проверяет загрузку корректной конфигурации."""
    write_config(
        tmp_path,
        monkeypatch,
        "[worker]\npoll_interval = 5\n",
    )

    assert config.load_poll_interval() == VALID_INTERVAL


def test_missing_config(tmp_path, monkeypatch):
    """Проверяет отсутствие конфигурационного файла."""
    path = tmp_path / "missing.ini"
    monkeypatch.setattr(config, "CONFIG_PATH", path)

    with pytest.raises(FileNotFoundError):
        config.load_poll_interval()


@pytest.mark.parametrize("interval", ["0", "-5", "abc"])
def test_invalid_interval(tmp_path, monkeypatch, interval):
    """Проверяет некорректные значения интервала."""
    write_config(
        tmp_path,
        monkeypatch,
        f"[worker]\npoll_interval = {interval}\n",
    )

    with pytest.raises(ValueError):
        config.load_poll_interval()
