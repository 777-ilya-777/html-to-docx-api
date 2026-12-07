"""HTTP API асинхронного преобразования HTML в DOCX."""

import json
from dataclasses import asdict
from time import time

from bottle import Bottle, HTTPResponse, request

from src.models import Prompt, Session
from src.pony_storage import PonyStorage

app = Bottle()
storage = PonyStorage()

REPORT_WINDOW_SECONDS = 9 * 60
JSON_CONTENT_TYPE = "text/json"
JSON_RESPONSE_TYPE = "text/json; charset=utf-8"
REQUIRED_LANGUAGE = "ru-RU"


@app.hook("before_request")
def validate_headers():
    """Проверяет обязательные HTTP-заголовки."""
    if request.method in {"POST", "PUT", "PATCH"}:
        if request.get_header("Content-Type") != JSON_CONTENT_TYPE:
            raise HTTPResponse(status=415)

    if request.get_header("Accept") != JSON_CONTENT_TYPE:
        raise HTTPResponse(status=406)

    if request.get_header("Accept-Language") != REQUIRED_LANGUAGE:
        raise HTTPResponse(status=406)


def json_response(data):
    """Формирует JSON-ответ в кодировке UTF-8."""
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")

    return HTTPResponse(
        body=body,
        status=200,
        headers={"Content-Type": JSON_RESPONSE_TYPE},
    )


def get_uid():
    """Получает идентификатор из строки запроса."""
    return get_query_int("uid")


def get_query_int(name):
    """Получает целочисленный параметр запроса."""
    try:
        return int(request.query[name])
    except (KeyError, TypeError, ValueError):
        raise HTTPResponse(status=400) from None


def read_json_body():
    """Читает JSON-тело HTTP-запроса."""
    try:
        data = json.loads(request.body.read().decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPResponse(status=400) from None

    if not isinstance(data, dict):
        raise HTTPResponse(status=400)

    return data


def get_recent_prompts():
    """Возвращает запросы за последние девять минут."""
    cutoff = int(time()) - REPORT_WINDOW_SECONDS

    return [
        prompt
        for prompt in storage.query("prompt")
        if prompt.datetime >= cutoff
    ]


def build_report_rows(prompt, session, feedbacks):
    """Формирует строки отчёта для одного запроса."""
    return [
        {
            "error": feedback.error,
            "parameter": prompt.parameter,
            "locale": session.locale,
        }
        for feedback in feedbacks
        if feedback.prompt == prompt.uid
    ]


def build_report():
    """Соединяет Session, Prompt и Feedback."""
    sessions = {session.uid: session for session in storage.query("session")}

    feedbacks = storage.query("feedback")
    rows = []

    for prompt in get_recent_prompts():
        session = sessions.get(prompt.session)

        if session is not None:
            rows.extend(build_report_rows(prompt, session, feedbacks))

    return rows


@app.put("/public/api/session/add/<uid:int>")
def session_add(uid):
    """Создаёт запись Session."""
    locale = request.query.getunicode("locale")

    if not locale:
        raise HTTPResponse(status=400)

    session = Session(uid, int(time()), locale)

    try:
        storage.add("session", session)
    except ValueError:
        raise HTTPResponse(status=409) from None

    return json_response(asdict(session))


@app.post("/public/api/session/prune")
def session_prune():
    """Удаляет запись Session."""
    data = read_json_body()

    try:
        uid = int(data["uid"])
    except (TypeError, ValueError, KeyError):
        raise HTTPResponse(status=400) from None

    deleted = storage.prune("session", uid)

    return json_response({"deleted": deleted})


@app.post("/public/api/session/query")
def session_query():
    """Ищет запись Session."""
    uid = get_uid()
    session = storage.query("session", uid)

    if session is None:
        raise HTTPResponse(status=404)

    return json_response(asdict(session))


@app.post("/public/api/session/update")
def session_update():
    """Изменяет запись Session."""
    uid = get_uid()
    locale = request.query.getunicode("locale")

    if not locale:
        raise HTTPResponse(status=400)

    try:
        session = storage.update("session", uid, {"locale": locale})
    except ValueError:
        raise HTTPResponse(status=404) from None

    return json_response(asdict(session))


@app.put("/public/api/prompt/add/<uid:int>")
def prompt_add(uid):
    """Сохраняет задачу для асинхронного выполнения."""
    session_uid = get_query_int("session")
    parameter = request.query.getunicode("parameter")
    test_mode = request.query.get("test_mode", "0")

    if not parameter or test_mode not in {"0", "1"}:
        raise HTTPResponse(status=400)

    if storage.query("session", session_uid) is None:
        raise HTTPResponse(status=404)

    prompt = Prompt(uid, int(time()), parameter, session_uid)

    try:
        storage.add("prompt", prompt)
    except ValueError:
        raise HTTPResponse(status=409) from None

    return json_response(asdict(prompt))


@app.post("/public/api/prompt/prune")
def prompt_prune():
    """Удаляет запись Prompt."""
    data = read_json_body()

    try:
        uid = int(data["uid"])
    except (KeyError, TypeError, ValueError):
        raise HTTPResponse(status=400) from None

    deleted = storage.prune("prompt", uid)

    return json_response({"deleted": deleted})


@app.post("/public/api/prompt/query/<session:int>")
def prompt_query(session):
    """Возвращает запросы указанного сеанса."""
    prompts = storage.query("prompt")

    matches = [
        asdict(prompt) for prompt in prompts if prompt.session == session
    ]

    return json_response(matches)


@app.post("/public/api/prompt/update")
def prompt_update():
    """Изменяет параметр существующего Prompt."""
    uid = get_uid()
    parameter = request.query.getunicode("parameter")

    if not parameter:
        raise HTTPResponse(status=400)

    try:
        prompt = storage.update("prompt", uid, {"parameter": parameter})
    except ValueError:
        raise HTTPResponse(status=404) from None

    return json_response(asdict(prompt))


@app.post("/public/api/feedback/query/<prompt:int>")
def feedback_query(prompt):
    """Возвращает результаты обработки указанного Prompt."""
    feedbacks = storage.query("feedback")

    matches = [
        asdict(feedback) for feedback in feedbacks if feedback.prompt == prompt
    ]

    return json_response(matches)


@app.post("/public/api/report/query")
def report_query():
    """Формирует отчёт по трём связанным сущностям."""
    return json_response(build_report())


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=8080,
        debug=True,
    )
