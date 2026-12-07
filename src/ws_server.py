"""WebSocket-сервер уведомлений о завершении задач."""

import asyncio
import json
from dataclasses import asdict

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from src.pony_storage import PonyStorage

HOST = "127.0.0.1"
PORT = 8765
CHECK_INTERVAL = 0.2
WAIT_TIMEOUT = 60
MAX_UID = 2147483647
MIN_UID = 1
INVALID_DATA = 1008


def parse_uid(message):
    """Проверяет идентификатор вычислительной задачи."""
    uid = int(message)

    if not MIN_UID <= uid <= MAX_UID:
        raise ValueError("Invalid prompt UID")

    return uid


async def wait_feedback(storage, uid):
    """Ожидает появления результата в базе данных."""
    async with asyncio.timeout(WAIT_TIMEOUT):
        while True:
            feedback = storage.query("feedback", uid)

            if feedback is not None:
                return asdict(feedback)

            await asyncio.sleep(CHECK_INTERVAL)


async def handle_connection(websocket, storage):
    """Передаёт клиенту результат выполнения задачи."""
    try:
        message = await websocket.recv()
        uid = parse_uid(message)
        feedback = await wait_feedback(storage, uid)
        await websocket.send(json.dumps(feedback, ensure_ascii=False))
    except ValueError:
        await websocket.close(INVALID_DATA, "Invalid prompt UID")
    except TimeoutError:
        await websocket.send(json.dumps({"status": "timeout"}))
    except ConnectionClosed:
        return


async def run_server(storage):
    """Запускает сервер уведомлений."""

    async def handler(websocket):
        """Обрабатывает подключение клиента."""
        await handle_connection(websocket, storage)

    async with serve(handler, HOST, PORT) as server:
        await server.serve_forever()


def main():
    """Запускает WebSocket-сервер."""
    try:
        asyncio.run(run_server(PonyStorage()))
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
