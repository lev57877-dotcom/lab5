import sys
import tracemalloc


def _report_line(number):
    return f"Запись {number}: " + "-" * 50


def _measure(action):
    """Сколько дополнительной памяти требовалось на пике во время action."""
    tracemalloc.reset_peak()
    before, _ = tracemalloc.get_traced_memory()
    action()
    _, peak = tracemalloc.get_traced_memory()
    return peak - before


def _as_list(count):
    lines = [_report_line(number) for number in range(count)]
    for _ in lines:
        pass


def _as_generator(count):
    for _ in (_report_line(number) for number in range(count)):
        pass


def compare_list_and_generator(count):
    return _measure(lambda: _as_list(count)), _measure(lambda: _as_generator(count))


def compare_course_report(course):
    def as_list():
        rows = list(course.iter_report_rows())
        for _ in rows:
            pass

    def as_generator():
        for _ in course.iter_report_rows():
            pass

    return _measure(as_list), _measure(as_generator)


def memory_info(course):
    if not tracemalloc.is_tracing():
        tracemalloc.start()

    # Запоминаем до сравнения, потому что _measure сбрасывает пик
    current, peak = tracemalloc.get_traced_memory()
    list_peak, generator_peak = compare_course_report(course)

    return {
        "students": len(course.students),
        "laboratories": len(course.laboratories),
        "submissions": len(course.submissions),
        "students_size": sys.getsizeof(course.students),
        "laboratories_size": sys.getsizeof(course.laboratories),
        "submissions_size": sys.getsizeof(course.submissions),
        "current": current,
        "peak": peak,
        "list_peak": list_peak,
        "generator_peak": generator_peak,
    }


def memory_profile(count=10000, top=5):
    if not tracemalloc.is_tracing():
        tracemalloc.start()

    statistics = tracemalloc.take_snapshot().statistics("lineno")[:top]
    list_peak, generator_peak = compare_list_and_generator(count)

    return statistics, list_peak, generator_peak
