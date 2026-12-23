import csv
import json
from datetime import datetime

from course_tracker.decorators import log_operation
from course_tracker.exceptions import ValidationError
from course_tracker.models import Student
from course_tracker.storage import atomic_write


def _read_rows(file_path, required):
    """Генератор: отдаёт (номер строки, словарь) по одной строке CSV."""
    # utf-8-sig читает и обычный UTF-8, и файл из Excel с BOM
    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValidationError(
                f"В файле нет колонок: {', '.join(sorted(missing))}"
            )

        for row in reader:
            yield reader.line_num, row


def _value(row, name):
    value = (row.get(name) or "").strip()
    if not value:
        raise ValidationError(f"Пустое поле {name}")
    return value


def _import_rows(file_path, required, add_row):
    accepted = 0
    errors = []

    for number, row in _read_rows(file_path, required):
        # try внутри цикла: плохая строка не останавливает остальные
        try:
            add_row(row)
            accepted += 1
        except (ValidationError, ValueError) as error:
            errors.append(f"строка {number}: {error}")

    return accepted, errors


@log_operation
def import_students(course, file_path):
    def add_row(row):
        course.add_student(
            Student(
                _value(row, "student_id"),
                _value(row, "full_name"),
                _value(row, "group"),
            )
        )

    return _import_rows(file_path, ["student_id", "full_name", "group"], add_row)


@log_operation
def import_submissions(course, file_path):
    def add_row(row):
        # Сначала проверяем всё, потом меняем курс
        status = (row.get("status") or "").strip() or "submitted"
        if status not in {"submitted", "accepted", "rejected"}:
            raise ValidationError("Неизвестный статус")

        date_text = (row.get("submitted_at") or "").strip()
        submitted_at = datetime.fromisoformat(date_text) if date_text else None

        submission = course.submit(
            _value(row, "student_id"),
            _value(row, "laboratory_id"),
            float(_value(row, "score")),
            (row.get("comment") or "").strip(),
        )
        submission.status = status
        if submitted_at:
            submission.submitted_at = submitted_at

    return _import_rows(
        file_path, ["student_id", "laboratory_id", "score"], add_row
    )


@log_operation
def export_json(course, file_path):
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "students": list(course.iter_report_rows()),
    }
    atomic_write(
        file_path,
        lambda file: json.dump(report, file, ensure_ascii=False, indent=4),
    )


@log_operation
def export_csv(course, file_path):
    columns = [
        "student_id", "full_name", "group", "is_active", "attempts",
        "completed", "total", "best_result", "average_result", "missing",
    ]

    def write(file):
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for row in course.iter_report_rows():
            row["missing"] = ";".join(row["missing"])
            writer.writerow(row)

    atomic_write(file_path, write)
