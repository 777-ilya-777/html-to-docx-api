"""Тестирование фонового процесса."""

from time import time

import pytest
from docx import Document

from src.models import Prompt, Session
from src.pony_storage import PonyStorage
from src.worker import get_pending_prompts, process_prompt

SESSION_UID = 1
PROMPT_UID = 101
INITIAL_UPDATED = 0
CACHE_MISS = 0
MIN_DURATION = 0


@pytest.fixture
def storage(tmp_path):
    """Создаёт временную базу данных для тестирования."""
    database = tmp_path / "test.sqlite"
    instance = PonyStorage(database)
    instance.data_dir = tmp_path

    session = Session(
        uid=SESSION_UID,
        datetime=int(time()),
        locale="ru-RU",
    )

    instance.add("session", session)

    yield instance

    instance.db.disconnect()


def create_prompt(storage, parameter):
    """Создаёт вычислительную задачу."""
    prompt = Prompt(
        uid=PROMPT_UID,
        datetime=int(time()),
        parameter=str(parameter),
        session=SESSION_UID,
    )

    storage.add("prompt", prompt)

    return prompt


def test_pending_prompts(storage):
    """Проверяет получение необработанных задач."""
    prompt = create_prompt(storage, "example.html")

    prompts = get_pending_prompts(storage, INITIAL_UPDATED)

    assert prompts == [prompt]


def test_empty_queue(storage):
    """Проверяет получение пустого списка задач."""
    assert not get_pending_prompts(storage, INITIAL_UPDATED)


def test_old_prompt(storage):
    """Проверяет исключение старых задач."""
    prompt = create_prompt(storage, "example.html")

    assert not get_pending_prompts(storage, prompt.datetime)


def test_successful_conversion(storage, tmp_path):
    """Проверяет успешное преобразование HTML в DOCX."""
    source = tmp_path / "example.html"
    source.write_text(
        "<html><body><p>Hello</p></body></html>",
        encoding="utf-8",
    )

    prompt = create_prompt(storage, source)

    process_prompt(storage, prompt)

    feedback = storage.query("feedback", PROMPT_UID)
    output = tmp_path / f"prompt_{PROMPT_UID}.docx"

    assert feedback is not None
    assert feedback.status == "success"
    assert feedback.response == str(output)
    assert feedback.error == ""
    assert feedback.prompt == PROMPT_UID
    assert feedback.cache_hit == CACHE_MISS
    assert feedback.duration >= MIN_DURATION
    assert output.exists()

    document = Document(output)

    assert any(paragraph.text == "Hello" for paragraph in document.paragraphs)


def test_failed_conversion(storage, tmp_path):
    """Проверяет обработку отсутствующего HTML-файла."""
    source = tmp_path / "missing.html"
    prompt = create_prompt(storage, source)

    process_prompt(storage, prompt)

    feedback = storage.query("feedback", PROMPT_UID)

    assert feedback is not None
    assert feedback.status == "error"
    assert feedback.response == ""
    assert feedback.error
    assert feedback.prompt == PROMPT_UID


def test_completed_prompt(storage, tmp_path):
    """Проверяет исключение обработанных задач."""
    source = tmp_path / "example.html"
    source.write_text(
        "<html><body><p>Test</p></body></html>",
        encoding="utf-8",
    )

    prompt = create_prompt(storage, source)

    process_prompt(storage, prompt)

    assert not get_pending_prompts(storage, INITIAL_UPDATED)
