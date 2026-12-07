"""Тестирование результатов преобразования HTML в DOCX."""

from types import SimpleNamespace

import pytest

from src import worker
from src.models import Prompt

PROMPT_UID = 101
SESSION_UID = 1
PROMPT_TIMESTAMP = 100
SUCCESS_RETURN_CODE = 0
ERROR_RETURN_CODE = 1


@pytest.mark.parametrize(
    ("returncode", "stderr", "expected_status"),
    [
        (SUCCESS_RETURN_CODE, "", "success"),
        (ERROR_RETURN_CODE, "Conversion failed", "error"),
    ],
)
def test_convert_prompt(
    monkeypatch, tmp_path, returncode, stderr, expected_status
):
    """Проверяет успешное и ошибочное преобразование."""
    prompt = Prompt(
        uid=PROMPT_UID,
        datetime=PROMPT_TIMESTAMP,
        parameter="example.html",
        session=SESSION_UID,
    )

    output = tmp_path / "result.docx"

    result = SimpleNamespace(
        returncode=returncode,
        stderr=stderr,
    )

    monkeypatch.setattr(
        worker,
        "run_conversion",
        lambda prompt, output: result,
    )

    response, status, error = worker.convert_prompt(prompt, output)

    assert status == expected_status
    assert error == stderr

    if returncode == SUCCESS_RETURN_CODE:
        assert response == str(output)
    else:
        assert response == ""
