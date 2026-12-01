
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
        """Отправляет HTTP-запрос."""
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

    # SESSION

    def add_session(self, record):
        """Создаёт пользовательский сеанс."""
        return self._request(
            "PUT",
            f"/public/api/session/add/{record.uid}",
            params={"locale": record.locale},
        )

    def query_session(self, uid):
        """Получает пользовательский сеанс."""
        return self._request(
            "POST",
            "/public/api/session/query",
            params={"uid": uid},
        )

    def update_session(self, uid, changes):
        """Обновляет пользовательский сеанс."""
        return self._request(
            "POST",
            "/public/api/session/update",
            params={"uid": uid, **changes},
        )

    def prune_session(self, uid):
        """Удаляет пользовательский сеанс."""
        return self._request(
            "POST",
            "/public/api/session/prune",
            json={"uid": uid},
        )

    # PROMPT

    def add_prompt(self, record):
        """Создаёт запрос на преобразование."""
        return self._request(
            "PUT",
            f"/public/api/prompt/add/{record.uid}",
            params={
                "session": record.session,
                "parameter": record.parameter,
                "test_mode": "1",
            },
        )

    def query_prompt(self, session_uid):
        """Получает запросы указанного сеанса."""
        return self._request(
            "POST",
            f"/public/api/prompt/query/{session_uid}",
        )

    def update_prompt(self, uid, changes):
        """Обновляет запрос на преобразование."""
        return self._request(
            "POST",
            "/public/api/prompt/update",
            params={"uid": uid, **changes},
        )

    def prune_prompt(self, uid):
        """Удаляет запрос на преобразование."""
        return self._request(
            "POST",
            "/public/api/prompt/prune",
            json={"uid": uid},
        )

    # FEEDBACK

    def query_feedback(self, prompt_uid):
        """Получает результаты обработки запроса."""
        return self._request(
            "POST",
            f"/public/api/feedback/query/{prompt_uid}",
        )

    # REPORT

    def query_report(self):
        """Получает общий отчёт."""
        return self._request(
            "POST",
            "/public/api/report/query",
        )

    # ОБЩИЕ МЕТОДЫ СОВМЕСТИМОСТИ С STORAGE

    def add(self, entity, record):
        """Добавляет запись соответствующей сущности."""
        if not is_dataclass(record):
            raise TypeError("record должен быть dataclass")

        if entity == "session":
            return self.add_session(record)

        if entity == "prompt":
            return self.add_prompt(record)

        raise ValueError("Добавление этой сущности не поддерживается API")

    def query(self, entity, uid=None):
        """Получает записи соответствующей сущности."""
        if entity == "session":
            return self.query_session(uid)

        if entity == "prompt":
            return self.query_prompt(uid)

        if entity == "feedback":
            return self.query_feedback(uid)

        if entity == "report":
            return self.query_report()

        raise ValueError("Неизвестная сущность")

    def update(self, entity, uid, changes):
        """Обновляет запись соответствующей сущности."""
        if entity == "session":
            return self.update_session(uid, changes)

        if entity == "prompt":
            return self.update_prompt(uid, changes)

        raise ValueError("Обновление этой сущности не поддерживается API")

    def prune(self, entity, uid):
        """Удаляет запись соответствующей сущности."""
        if entity == "session":
            return self.prune_session(uid)

        if entity == "prompt":
            return self.prune_prompt(uid)

        raise ValueError("Удаление этой сущности не поддерживается API")
