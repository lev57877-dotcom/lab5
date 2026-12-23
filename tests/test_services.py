import pytest
from datetime import date

from course_tracker.course import Course
from course_tracker.models import Student, Laboratory
from course_tracker.exceptions import ValidationError


def create_course():
    course = Course()

    student = Student(
        "s001",
        "Анна Смирнова",
        "P3120"
    )

    lab = Laboratory(
        "lab_01",
        "Базовые типы",
        "Изучение типов Python",
        100,
        date(2026, 10, 15),
        {"python", "types"}
    )

    course.add_student(student)
    course.add_laboratory(lab)

    return course


def test_add_student():
    course = Course()
    student = Student("s001", "Анна Смирнова", "P3120")

    course.add_student(student)

    assert "s001" in course.students


def test_duplicate_student():
    course = Course()

    student = Student("s001", "Анна Смирнова", "P3120")

    course.add_student(student)

    with pytest.raises(ValidationError):
        course.add_student(student)


def test_submit_creates_attempt():
    course = create_course()

    submission = course.submit("s001", "lab_01", 85)

    assert submission.attempt == 1
    assert submission.score == 85


def test_multiple_attempts():
    course = create_course()

    first = course.submit("s001", "lab_01", 70)
    second = course.submit("s001", "lab_01", 90)

    assert first.attempt == 1
    assert second.attempt == 2


def test_submit_unknown_student():
    course = create_course()

    with pytest.raises(ValidationError):
        course.submit("s999", "lab_01", 80)


def test_submit_score_above_maximum():
    course = create_course()

    with pytest.raises(ValidationError):
        course.submit("s001", "lab_01", 150)


def test_student_statistics():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    statistics = course.get_student_statistics("s001")

    assert statistics["attempts"] == 2
    assert statistics["best_result"] == 90
    assert statistics["average_result"] == 90


def test_search_students():
    course = create_course()

    results = course.search_students("смир")

    assert len(results) == 1
    assert results[0].student_id == "s001"


def test_missing_laboratories():
    course = create_course()

    statistics = course.get_student_statistics("s001")

    assert statistics["missing"] == ["lab_01"]


def test_submission_history_iterator():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    history = course.iter_student_history("s001")

    results = [submission.score for submission in history]

    assert results == [70, 90]


def test_submission_history_repeated_iteration():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    history = course.iter_student_history("s001")

    first_pass = [item.score for item in history]
    second_pass = [item.score for item in history]

    assert first_pass == [70, 90]
    assert second_pass == [70, 90]


def test_student_history_generator():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    history = course.generate_student_history("s001")

    results = [item.score for item in history]

    assert results == [70, 90]


def test_accepted_submissions_generator():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.update_submission_status(
        "s001", "lab_01", 1, "accepted"
    )

    course.submit("s001", "lab_01", 90)

    accepted = list(course.generate_accepted_submissions())

    assert len(accepted) == 1
    assert accepted[0].score == 70


def test_high_scores_generator():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    results = list(course.generate_high_scores(80))

    assert len(results) == 1
    assert results[0].score == 90

