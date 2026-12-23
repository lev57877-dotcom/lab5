import json
import os

from pathlib import Path
from datetime import date, datetime

from course_tracker.course import Course
from course_tracker.models import Student, Laboratory, Submission
from course_tracker.exceptions import ValidationError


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


def save_course(course, file_path):
    path = Path(file_path)

    path.parent.mkdir(parents=True, exist_ok=True)

    temp_path = path.with_name(path.name + ".tmp")

    data = course_to_dict(course)

    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4
            )

            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, path)

    finally:
        if temp_path.exists():
            temp_path.unlink()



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
        submission = Submission(
            student_id=item["student_id"],
            laboratory_id=item["laboratory_id"],
            attempt=item["attempt"],
            score=item["score"],
            submitted_at=datetime.fromisoformat(
                item["submitted_at"]
            ),
            comment=item["comment"],
            status=item["status"]
        )

        if submission.student_id not in course.students:
            raise ValidationError("Студент попытки не найден")

        if submission.laboratory_id not in course.laboratories:
            raise ValidationError("Лабораторная попытки не найдена")

        lab = course.laboratories[submission.laboratory_id]

        if submission.score > lab.max_score:
            raise ValidationError("Результат превышает максимум лабораторной")

        course.submissions.append(submission)

    return course


def load_course(file_path):
    path = Path(file_path)

    if not path.exists():
        return Course()

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    return course_from_dict(data)

