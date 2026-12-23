import logging
from functools import wraps
from time import perf_counter

logger = logging.getLogger("course_tracker")


def log_operation(function):
    """Записывает в журнал результат и длительность операции."""

    @wraps(function)
    def wrapper(*args, **kwargs):
        start = perf_counter()
        try:
            result = function(*args, **kwargs)
        except Exception as error:
            logger.warning("%s: ошибка: %s", function.__name__, error)
            raise
        logger.info(
            "%s: успешно (%.4f с)", function.__name__, perf_counter() - start
        )
        return result

    return wrapper
