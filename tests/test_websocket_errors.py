"""Тестирование ошибок WebSocket-сервера."""

import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosedOK

from src import ws_server
from src.client import APIClient
from src.models import Prompt

SHORT_TIMEOUT = 0.01
PROMPT_UID = 101
SESSION_UID = 1
INVALID_DATA = 1008
DYNAMIC_PORT = 0


def test_invalid_message():
    """Проверяет закрытие соединения при неверном UID."""
    websocket = AsyncMock()
    websocket.recv.return_value = "invalid"

    asyncio.run(ws_server.handle_connection(websocket, Mock()))

    websocket.close.assert_awaited_once_with(INVALID_DATA, "Invalid prompt UID")


def test_feedback_timeout(monkeypatch):
    """Проверяет превышение времени ожидания результата."""
    monkeypatch.setattr(ws_server, "WAIT_TIMEOUT", SHORT_TIMEOUT)

    storage = Mock()
    storage.query.return_value = None

    websocket = AsyncMock()
    websocket.recv.return_value = str(PROMPT_UID)

    asyncio.run(ws_server.handle_connection(websocket, storage))

    websocket.send.assert_awaited_once_with(json.dumps({"status": "timeout"}))


def test_connection_closed():
    """Проверяет отключение клиента."""
    websocket = AsyncMock()
    websocket.recv.side_effect = ConnectionClosedOK(None, None)

    asyncio.run(ws_server.handle_connection(websocket, Mock()))

    websocket.send.assert_not_awaited()


async def exchange_timeout(monkeypatch):
    """Передаёт клиенту уведомление об истечении времени."""

    async def handler(websocket):
        """Отправляет сообщение timeout."""
        await websocket.recv()
        await websocket.send(json.dumps({"status": "timeout"}))

    async with serve(handler, "127.0.0.1", DYNAMIC_PORT) as server:
        port = server.sockets[0].getsockname()[1]
        client = APIClient(ws_url=f"ws://127.0.0.1:{port}")

        monkeypatch.setattr(client, "add_prompt", Mock())

        prompt = Prompt(PROMPT_UID, 100, "example.html", SESSION_UID)

        with pytest.raises(TimeoutError):
            await client.execute_prompt(prompt)


def test_client_timeout(monkeypatch):
    """Проверяет обработку тайм-аута асинхронным клиентом."""
    asyncio.run(exchange_timeout(monkeypatch))


def test_server_interrupt(monkeypatch):
    """Проверяет корректную остановку WebSocket-сервера."""
    monkeypatch.setattr(ws_server, "PonyStorage", Mock())
    monkeypatch.setattr(
        ws_server,
        "run_server",
        Mock(side_effect=KeyboardInterrupt),
    )

    ws_server.main()


def test_run_server(monkeypatch):
    """Проверяет запуск сервера и обработчика подключения."""
    storage = Mock()
    websocket = AsyncMock()
    connection = AsyncMock()

    async def serve_forever():
        """Вызывает зарегистрированный обработчик."""
        handler = factory.call_args.args[0]
        await handler(websocket)

    server = AsyncMock()
    server.serve_forever.side_effect = serve_forever

    context = AsyncMock()
    context.__aenter__.return_value = server
    factory = Mock(return_value=context)

    monkeypatch.setattr(ws_server, "serve", factory)
    monkeypatch.setattr(ws_server, "handle_connection", connection)

    asyncio.run(ws_server.run_server(storage))

    connection.assert_awaited_once_with(websocket, storage)
    server.serve_forever.assert_awaited_once()
