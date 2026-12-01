
"""Модельное тестирование HTTP-клиента через Hypothesis."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from hypothesis import settings, strategies as st
from hypothesis.stateful import (
    RuleBasedStateMachine,
    invariant,
    rule,
)

from src.client import APIClient
from src.models import Session


HTTP_OK = 200
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_METHOD_NOT_ALLOWED = 405

UIDS = st.integers(min_value=1, max_value=20)
LOCALES = st.sampled_from(["ru-RU", "en-US"])


class SessionHandler(BaseHTTPRequestHandler):
    """Тестовый HTTP-сервер для проверки клиента Session."""

    sessions = {}

    def send_json(self, status, data):
        """Отправляет JSON-ответ."""
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_PUT(self):
        """Обрабатывает создание Session."""
        parsed = urlparse(self.path)

        if not parsed.path.startswith("/public/api/session/add/"):
            self.send_json(HTTP_METHOD_NOT_ALLOWED, {})
            return

        uid = int(parsed.path.rsplit("/", 1)[-1])
        params = parse_qs(parsed.query)
        locale = params.get("locale", [None])[0]

        if not locale:
            self.send_json(400, {})
            return

        if uid in self.sessions:
            self.send_json(HTTP_CONFLICT, {})
            return

        self.sessions[uid] = locale
        self.send_json(
            HTTP_OK,
            {"uid": uid, "locale": locale},
        )

    def do_POST(self):
        """Обрабатывает обновление Session."""
        parsed = urlparse(self.path)

        if parsed.path != "/public/api/session/update":
            self.send_json(HTTP_NOT_FOUND, {})
            return

        params = parse_qs(parsed.query)

        try:
            uid = int(params["uid"][0])
            locale = params["locale"][0]
        except (KeyError, IndexError, ValueError):
            self.send_json(400, {})
            return

        if uid not in self.sessions:
            self.send_json(HTTP_NOT_FOUND, {})
            return

        self.sessions[uid] = locale
        self.send_json(
            HTTP_OK,
            {"uid": uid, "locale": locale},
        )

    def log_message(self, format_string, *args):
        """Отключает журналирование тестового сервера."""


class SessionClientStateMachine(RuleBasedStateMachine):
    """Проверяет операции Session через APIClient."""

    def __init__(self):
        """Создаёт сервер, клиент и модель состояния."""
        super().__init__()

        SessionHandler.sessions = {}

        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            SessionHandler,
        )

        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.thread.start()

        host, port = self.server.server_address
        self.client = APIClient(f"http://{host}:{port}")

        self.sessions = {}

    def teardown(self):
        """Останавливает тестовый HTTP-сервер."""
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    @rule(uid=UIDS, locale=LOCALES)
    def add_session(self, uid, locale):
        """Создаёт Session через HTTP-клиент."""
        if uid in self.sessions:
            return

        record = Session(
            uid=uid,
            datetime=0,
            locale=locale,
        )

        result = self.client.add_session(record)

        assert result["uid"] == uid
        assert result["locale"] == locale

        self.sessions[uid] = locale

    @rule(uid=UIDS, locale=LOCALES)
    def update_session(self, uid, locale):
        """Обновляет Session через HTTP-клиент."""
        if uid not in self.sessions:
            return

        result = self.client.update_session(
            uid,
            {"locale": locale},
        )

        assert result["uid"] == uid
        assert result["locale"] == locale

        self.sessions[uid] = locale

    @invariant()
    def stored_sessions_match_model(self):
        """Сравнивает серверные данные с моделью."""
        assert SessionHandler.sessions == self.sessions


TestSessionClientStateMachine = SessionClientStateMachine.TestCase

TestSessionClientStateMachine.settings = settings(
    max_examples=25,
    stateful_step_count=20,
    deadline=None,
)
