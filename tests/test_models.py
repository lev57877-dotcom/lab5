import pytest
from datetime import date

from course_tracker.models import Student, Laboratory, Submission
from course_tracker.exceptions import ValidationError


def test_student_creation():
    student = Student("s001", "Анна Смирнова", "P3120")

    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.is_active is True


def test_student_rejects_empty_id():
    with pytest.raises(ValidationError):
        Student("", "Анна Смирнова", "P3120")


def test_student_rejects_empty_name():
    with pytest.raises(ValidationError):
        Student("s001", "", "P3120")


def test_laboratory_creation():
    lab = Laboratory(
        "lab_01",
        "Базовые типы",
        "Изучение типов Python",
        100,
        date(2026, 10, 15),
        {"Python", "types"}
    )

    assert lab.laboratory_id == "lab_01"
    assert lab.max_score == 100
    assert len(lab.tags) == 2


def test_submission_creation():
    submission = Submission("s001", "lab_01", 1, 87.5)

    assert submission.attempt == 1
    assert submission.score == 87.5
    assert submission.status == "submitted"


def test_submission_rejects_invalid_score():
    with pytest.raises(ValidationError):
        Submission("s001", "lab_01", 1, 101)


def test_submission_rejects_invalid_attempt():
    with pytest.raises(ValidationError):
        Submission("s001", "lab_01", 0, 87.5)
