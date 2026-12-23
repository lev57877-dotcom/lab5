import tracemalloc

from course_tracker.cli import CourseTrackerCLI
from course_tracker.exceptions import CourseTrackerError
from course_tracker.logging_setup import setup_logging


def main():
    tracemalloc.start()

    try:
        setup_logging()
        app = CourseTrackerCLI()
    except (CourseTrackerError, OSError) as error:
        # Файл не перезаписываем: его можно исправить вручную.
        print(f"Не удалось запустить приложение: {error}")
        return

    app.run()


if __name__ == "__main__":
    main()
