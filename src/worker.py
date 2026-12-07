"""Фоновый процесс преобразования HTML в DOCX."""

import logging
import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep, time

from src.config import load_poll_interval
from src.logger import configure_logging
from src.models import Feedback
from src.pony_storage import PonyStorage

INITIAL_UPDATED = 0
SUCCESS_RETURN_CODE = 0
MILLISECONDS_PER_SECOND = 1000
CACHE_MISS = 0

logger = logging.getLogger(__name__)


def get_pending_prompts(storage, updated):
    """Получает новые задачи без сохранённого результата."""
    completed = {feedback.prompt for feedback in storage.query("feedback")}

    return [
        prompt
        for prompt in storage.query("prompt")
        if prompt.datetime > updated and prompt.uid not in completed
    ]


def run_conversion(prompt, output):
    """Запускает утилиту командной строки."""
    command = [
        sys.executable,
        "-m",
        "src.cli",
        str(Path(prompt.parameter)),
        str(output),
    ]

    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )


def convert_prompt(prompt, output):
    """Возвращает результат преобразования."""
    try:
        result = run_conversion(prompt, output)
    except OSError as error:
        return "", "error", str(error)

    if result.returncode != SUCCESS_RETURN_CODE:
        return "", "error", result.stderr

    return str(output), "success", ""


def log_result(feedback):
    """Записывает результат выполнения задачи в журнал."""
    if feedback.status == "success":
        logger.info(
            "Prompt %s completed: %s ms",
            feedback.prompt,
            feedback.duration,
        )
    else:
        logger.error(
            "Prompt %s failed: %s",
            feedback.prompt,
            feedback.error,
        )


def process_prompt(storage, prompt):
    """Выполняет задачу и сохраняет результат."""
    logger.info("Processing prompt %s", prompt.uid)

    started = monotonic()
    output = storage.data_dir / f"prompt_{prompt.uid}.docx"

    response, status, error = convert_prompt(prompt, output)

    duration = int((monotonic() - started) * MILLISECONDS_PER_SECOND)

    feedback = Feedback(
        uid=prompt.uid,
        datetime=int(time()),
        response=response,
        status=status,
        error=error,
        prompt=prompt.uid,
        cache_hit=CACHE_MISS,
        duration=duration,
    )

    storage.add("feedback", feedback)
    logger.info("Feedback saved for prompt %s", prompt.uid)
    log_result(feedback)


def run_worker(storage, poll_interval):
    """Выполняет цикл обработки новых задач."""
    updated = INITIAL_UPDATED

    logger.info("Worker started")
    logger.info("Poll interval: %s seconds", poll_interval)

    while True:
        prompts = get_pending_prompts(storage, updated)

        if not prompts:
            prompts = get_pending_prompts(storage, INITIAL_UPDATED)

        if not prompts:
            sleep(poll_interval)
            continue

        started = int(time())

        logger.info("Found %s pending prompts", len(prompts))

        for prompt in prompts:
            process_prompt(storage, prompt)

        updated = started


def main():
    """Настраивает и запускает фоновый процесс."""
    configure_logging()

    try:
        poll_interval = load_poll_interval()
        storage = PonyStorage()
        run_worker(storage, poll_interval)
    except KeyboardInterrupt:
        logger.info("Worker stopped")
    except Exception:
        logger.exception("Worker failed")
        raise


if __name__ == "__main__":
    main()
