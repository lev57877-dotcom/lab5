import pytest
from datetime import date

from course_tracker.course import Course
from course_tracker.models import Student, Laboratory
from course_tracker.storage import save_course, load_course
from course_tracker.transactions import transaction
from course_tracker.exceptions import StorageError, ValidationError
from course_tracker.import_export import import_submissions


def create_course():
    course = Course()

    course.add_student(
        Student("s001", "Анна Смирнова", "P3120")
    )

    course.add_laboratory(
        Laboratory(
            "lab_01",
            "Базовые типы",
            "Изучение Python",
            100,
            date(2026, 10, 15),
            {"python", "types"}
        )
    )

    course.submit("s001", "lab_01", 85, "Хорошая работа")

    return course


def test_save_and_load_course(tmp_path):
    course = create_course()

    file_path = tmp_path / "course.json"

    save_course(course, file_path)

    loaded_course = load_course(file_path)

    assert len(loaded_course.students) == 1
    assert len(loaded_course.laboratories) == 1
    assert len(loaded_course.submissions) == 1

    assert loaded_course.students["s001"].full_name == "Анна Смирнова"
    assert loaded_course.submissions[0].score == 85
    assert loaded_course.submissions[0].comment == "Хорошая работа"


def test_load_missing_file(tmp_path):
    file_path = tmp_path / "missing.json"

    course = load_course(file_path)

    assert len(course.students) == 0
    assert len(course.laboratories) == 0
    assert len(course.submissions) == 0



def test_snapshot_restore():
    course = create_course()

    snapshot = course.create_snapshot()

    course.students["s001"].full_name = "Другое имя"

    course.restore_snapshot(snapshot)

    assert course.students["s001"].full_name == "Анна Смирнова"


def test_snapshot_is_independent():
    course = create_course()

    snapshot = course.create_snapshot()

    course.students["s001"].full_name = "Новое имя"

    assert snapshot["students"]["s001"].full_name == "Анна Смирнова"



def test_transaction_rollback():
    course = create_course()

    with pytest.raises(ValidationError):
        with transaction(course):
            course.submit("s001", "lab_01", 90)
            course.submit("s999", "lab_01", 80)

    assert len(course.submissions) == 1


def test_transaction_commit():
    course = create_course()

    with transaction(course):
        course.submit("s001", "lab_01", 95)

    assert len(course.submissions) == 2


def test_undo():
    course = create_course()

    with transaction(course):
        course.submit("s001", "lab_01", 95)

    course.undo()

    assert len(course.submissions) == 1


def test_undo_without_changes():
    course = create_course()

    with pytest.raises(ValidationError):
        course.undo()


def test_import_skips_bad_rows(tmp_path):
    course = create_course()
    file_path = tmp_path / "submissions.csv"
    file_path.write_text(
        "student_id,laboratory_id,score\n"
        "s001,lab_01,90\n"
        "s999,lab_01,50\n"
        "s001,lab_01,abc\n"
        "s001,lab_01\n",
        encoding="utf-8",
    )

    accepted, errors = import_submissions(course, file_path)

    assert accepted == 1
    assert len(errors) == 3
    assert len(course.submissions) == 2


def test_load_broken_file(tmp_path):
    file_path = tmp_path / "course.json"
    file_path.write_text("{bad", encoding="utf-8")

    with pytest.raises(StorageError):
        load_course(file_path)
