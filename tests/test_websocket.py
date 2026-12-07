"""Тестирование асинхронного клиента и WebSocket."""

import asyncio
from dataclasses import asdict
from unittest.mock import Mock

import pytest
from websockets.asyncio.server import serve

from src.client import APIClient
from src.models import Feedback, Prompt
from src.ws_server import handle_connection, parse_uid

PROMPT_UID = 101
SESSION_UID = 1
TIMESTAMP = 100
DURATION = 50
CACHE_MISS = 0
DYNAMIC_PORT = 0


def test_parse_uid():
    """Проверяет получение идентификатора."""
    assert parse_uid(str(PROMPT_UID)) == PROMPT_UID


@pytest.mark.parametrize("value", ["abc", "0", "-1", "2147483648"])
def test_invalid_uid(value):
    """Проверяет отклонение недопустимых идентификаторов."""
    with pytest.raises(ValueError):
        parse_uid(value)


async def exchange_feedback(monkeypatch, status):
    """Проверяет обмен результатом через WebSocket."""
    prompt = Prompt(PROMPT_UID, TIMESTAMP, "example1.html", SESSION_UID)
    feedback = Feedback(
        PROMPT_UID,
        TIMESTAMP,
        "result.docx",
        status,
        "",
        PROMPT_UID,
        CACHE_MISS,
        DURATION,
    )
    storage = Mock()
    storage.query.side_effect = [None, feedback]

    async def handler(websocket):
        """Передаёт результат тестовому клиенту."""
        await handle_connection(websocket, storage)

    async with serve(handler, "127.0.0.1", DYNAMIC_PORT) as server:
        port = server.sockets[0].getsockname()[1]
        client = APIClient(ws_url=f"ws://127.0.0.1:{port}")
        add_prompt = Mock(return_value=asdict(prompt))
        monkeypatch.setattr(client, "add_prompt", add_prompt)
        result = await client.execute_prompt(prompt)

    assert result == asdict(feedback)
    add_prompt.assert_called_once_with(prompt)
    storage.query.assert_called_with("feedback", PROMPT_UID)


@pytest.mark.parametrize("status", ["success", "error"])
def test_execute_prompt(monkeypatch, status):
    """Проверяет получение успешного и ошибочного результата."""
    asyncio.run(exchange_feedback(monkeypatch, status))
