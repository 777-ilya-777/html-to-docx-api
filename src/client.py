
"""HTTP-клиент для взаимодействия с API."""

from dataclasses import is_dataclass

import requests


class APIClient:
    """Клиент для работы с HTTP API."""

    def __init__(self, base_url="http://127.0.0.1:8080"):
        """Инициализирует HTTP-клиент."""
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Content-Type": "text/json",
            "Accept": "text/json",
            "Accept-Language": "ru-RU",
        }

    def _request(self, method, path, params=None, json=None):
        """Отправляет HTTP-запрос и возвращает JSON."""
        response = requests.request(
            method,
            f"{self.base_url}{path}",
            headers=self.headers,
            params=params,
            json=json,
            timeout=10,
        )
        response.raise_for_status()
        return response.json()

    def add(self, entity, record):
        """Добавляет запись через HTTP API."""
        if not is_dataclass(record):
            raise TypeError("record должен быть dataclass")

        if entity == "session":
            return self._request(
                "PUT",
                f"/public/api/session/add/{record.uid}",
                params={"locale": record.locale},
            )

        if entity == "prompt":
            return self._request(
                "PUT",
                f"/public/api/prompt/add/{record.uid}",
                params={
                    "session": record.session,
                    "parameter": record.parameter,
                    "test_mode": "1",
                },
            )

        raise ValueError(
            "Добавление этой сущности не поддерживается API"
        )

    def query(self, entity, uid=None):
        """Получает записи через HTTP API."""
        if entity == "session":
            if uid is None:
                raise ValueError("Для Session необходим uid")
            return self._request(
                "POST",
                "/public/api/session/query",
                params={"uid": uid},
            )

        if entity == "prompt":
            if uid is None:
                raise ValueError(
                    "Для Prompt необходим session uid"
                )
            return self._request(
                "POST",
                f"/public/api/prompt/query/{uid}",
            )

        if entity == "feedback":
            if uid is None:
                raise ValueError(
                    "Для Feedback необходим prompt uid"
                )
            return self._request(
                "POST",
                f"/public/api/feedback/query/{uid}",
            )

        if entity == "report":
            return self._request(
                "POST",
                "/public/api/report/query",
            )

        raise ValueError("Неизвестная сущность")

    def update(self, entity, uid, changes):
        """Обновляет запись через HTTP API."""
        if entity == "session":
            path = "/public/api/session/update"
        elif entity == "prompt":
            path = "/public/api/prompt/update"
        else:
            raise ValueError(
                "Обновление этой сущности не поддерживается API"
            )

        return self._request(
            "POST",
            path,
            params={"uid": uid, **changes},
        )

    def prune(self, entity, uid):
        """Удаляет запись через HTTP API."""
        if entity not in {"session", "prompt"}:
            raise ValueError(
                "Удаление этой сущности не поддерживается API"
            )

        return self._request(
            "POST",
            f"/public/api/{entity}/prune",
            json={"uid": uid},
        )
