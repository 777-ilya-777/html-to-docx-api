"""Интеграционное тестирование веб-приложения."""

import asyncio
from pathlib import Path
from threading import Thread
from time import time
from wsgiref.simple_server import make_server

import pytest
from docx import Document
from requests.exceptions import HTTPError
from websockets.asyncio.server import serve

from src import api, worker, ws_server
from src.client import APIClient
from src.models import Prompt, Session
from src.pony_storage import PonyStorage

HOST = "127.0.0.1"
DYNAMIC_PORT = 0
SESSION_UID = 1
PROMPT_UID = 101
MISSING_UID = 999
HTTP_NOT_FOUND = 404


@pytest.fixture
def storage(tmp_path, monkeypatch):
    """Создаёт изолированную базу SQLite."""
    instance = PonyStorage(tmp_path / "integration.sqlite")
    instance.data_dir = tmp_path
    monkeypatch.setattr(api, "storage", instance)

    yield instance

    instance.db.disconnect()


@pytest.fixture
def client(storage):
    """Запускает настоящий HTTP-сервер Bottle."""
    server = make_server(HOST, DYNAMIC_PORT, api.app)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    host, port = server.server_address

    try:
        yield APIClient(f"http://{host}:{port}")
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def create_session(client):
    """Создаёт сеанс через HTTP-клиент."""
    session = Session(SESSION_UID, int(time()), "ru-RU")
    result = client.add("session", session)
    assert result["uid"] == SESSION_UID
    return session


def test_session_operations(client):
    """Проверяет операции с пользовательским сеансом."""
    create_session(client)

    result = client.query("session", SESSION_UID)
    assert result["locale"] == "ru-RU"

    result = client.update("session", SESSION_UID, {"locale": "en-US"})
    assert result["locale"] == "en-US"

    assert client.prune("session", SESSION_UID)["deleted"]

    with pytest.raises(HTTPError) as error:
        client.query_session(SESSION_UID)

    assert error.value.response.status_code == HTTP_NOT_FOUND


def test_prompt_operations(client):
    """Проверяет операции с вычислительными задачами."""
    create_session(client)

    prompt = Prompt(PROMPT_UID, int(time()), "example.html", SESSION_UID)

    assert client.add("prompt", prompt)["uid"] == PROMPT_UID
    assert client.query("prompt", SESSION_UID)[0]["uid"] == PROMPT_UID

    result = client.update("prompt", PROMPT_UID, {"parameter": "updated.html"})
    assert result["parameter"] == "updated.html"

    assert client.query("feedback", PROMPT_UID) == []
    assert client.query("report") == []
    assert client.prune("prompt", PROMPT_UID)["deleted"]

    with pytest.raises(HTTPError) as error:
        client.update_prompt(MISSING_UID, {"parameter": "missing.html"})

    assert error.value.response.status_code == HTTP_NOT_FOUND


@pytest.mark.parametrize(
    "operation,args",
    [
        ("add", ("unknown", Session(1, 0, "ru-RU"))),
        ("query", ("unknown",)),
        ("update", ("unknown", 1, {})),
        ("prune", ("unknown", 1)),
    ],
)
def test_unknown_entity(client, operation, args):
    """Проверяет отклонение неизвестных сущностей."""
    with pytest.raises(ValueError):
        getattr(client, operation)(*args)


def test_invalid_record(client):
    """Проверяет отклонение объекта без dataclass."""
    with pytest.raises(TypeError):
        client.add("session", {})


async def process_pending(storage):
    """Ожидает задачу и выполняет настоящее преобразование."""
    async with asyncio.timeout(10):
        while True:
            prompts = worker.get_pending_prompts(storage, 0)
            if prompts:
                break
            await asyncio.sleep(0.01)

    for prompt in prompts:
        await asyncio.to_thread(worker.process_prompt, storage, prompt)


async def execute_task(client, storage, prompt):
    """Проверяет обмен между HTTP API, worker и WebSocket."""

    async def handler(websocket):
        """Обрабатывает настоящее WebSocket-подключение."""
        await ws_server.handle_connection(websocket, storage)

    async with serve(handler, HOST, DYNAMIC_PORT) as server:
        port = server.sockets[0].getsockname()[1]
        client.ws_url = f"ws://{HOST}:{port}"

        result, _ = await asyncio.gather(
            client.execute_prompt(prompt),
            process_pending(storage),
        )

    return result


@pytest.mark.parametrize("exists", [True, False])
def test_async_integration(client, storage, tmp_path, exists):
    """Проверяет успешное и ошибочное выполнение через API."""
    create_session(client)
    source = tmp_path / "example.html"

    if exists:
        source.write_text(
            "<html><body><p>Integration test</p></body></html>",
            encoding="utf-8",
        )

    prompt = Prompt(PROMPT_UID, int(time()), str(source), SESSION_UID)

    result = asyncio.run(execute_task(client, storage, prompt))

    assert result["prompt"] == PROMPT_UID
    assert client.query_feedback(PROMPT_UID) == [result]

    if exists:
        assert result["status"] == "success"
        output = Path(result["response"])
        assert output.is_file()
        assert Document(output).paragraphs[0].text == "Integration test"
    else:
        assert result["status"] == "error"
        assert result["error"]
        assert result["response"] == ""
