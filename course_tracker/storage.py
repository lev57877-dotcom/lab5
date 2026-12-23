import json
import os

from pathlib import Path
from datetime import date, datetime

from course_tracker.course import Course
from course_tracker.models import Student, Laboratory, Submission
from course_tracker.exceptions import StorageError, ValidationError
from course_tracker.decorators import log_operation


def course_to_dict(course):
    return {
        "students": [
            {
                "student_id": student.student_id,
                "full_name": student.full_name,
                "group": student.group,
                "registered_at": student.registered_at.isoformat(),
                "is_active": student.is_active
            }
            for student in course.students.values()
        ],

        "laboratories": [
            {
                "laboratory_id": lab.laboratory_id,
                "title": lab.title,
                "description": lab.description,
                "max_score": lab.max_score,
                "due_date": lab.due_date.isoformat(),
                "tags": sorted(lab.tags)
            }
            for lab in course.laboratories.values()
        ],

        "submissions": [
            {
                "student_id": submission.student_id,
                "laboratory_id": submission.laboratory_id,
                "attempt": submission.attempt,
                "score": submission.score,
                "submitted_at": submission.submitted_at.isoformat(),
                "comment": submission.comment,
                "status": submission.status
            }
            for submission in course.submissions
        ]
    }


def atomic_write(file_path, write):
    """Пишет во временный файл и только потом заменяет им настоящий."""
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")

    try:
        with open(temp_path, "w", encoding="utf-8", newline="") as file:
            write(file)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, path)

    finally:
        if temp_path.exists():
            temp_path.unlink()


@log_operation
def save_course(course, file_path):
    data = course_to_dict(course)

    atomic_write(
        file_path,
        lambda file: json.dump(data, file, ensure_ascii=False, indent=4)
    )


def course_from_dict(data):
    course = Course()

    for item in data["students"]:
        student = Student(
            student_id=item["student_id"],
            full_name=item["full_name"],
            group=item["group"],
            registered_at=datetime.fromisoformat(
                item["registered_at"]
            ),
            is_active=item["is_active"]
        )

        course.add_student(student)

    for item in data["laboratories"]:
        lab = Laboratory(
            laboratory_id=item["laboratory_id"],
            title=item["title"],
            description=item["description"],
            max_score=item["max_score"],
            due_date=date.fromisoformat(item["due_date"]),
            tags=set(item["tags"])
        )

        course.add_laboratory(lab)

    for item in data["submissions"]:
        if item["student_id"] not in course.students:
            raise ValidationError("Студент попытки не найден")

        if item["laboratory_id"] not in course.laboratories:
            raise ValidationError("Лабораторная попытки не найдена")

        lab = course.laboratories[item["laboratory_id"]]

        submission = Submission(
            student_id=item["student_id"],
            laboratory_id=item["laboratory_id"],
            attempt=item["attempt"],
            score=item["score"],
            submitted_at=datetime.fromisoformat(
                item["submitted_at"]
            ),
            comment=item["comment"],
            status=item["status"],
            max_score=lab.max_score
        )

        course.submissions.append(submission)

    return course


@log_operation
def load_course(file_path):
    path = Path(file_path)

    if not path.exists():
        return Course()

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return course_from_dict(data)

    except (ValueError, KeyError, TypeError, AttributeError, ValidationError) as error:
        raise StorageError(f"Файл {path} повреждён: {error}") from error
