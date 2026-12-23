from course_tracker.models import Student, Laboratory, Submission
from course_tracker.exceptions import ValidationError
from course_tracker.decorators import log_operation

from course_tracker.iterators import SubmissionHistory

from copy import deepcopy

class Course:

    def __init__(self):
        self.students = {}
        self.laboratories = {}
        self.submissions = []

        self._snapshots = []
        self._undo_stack = []

    # Специальные методы: len(course), "s001" in course, for student in course
    def __len__(self):
        return len(self.students)

    def __contains__(self, student_id):
        return student_id in self.students

    def __iter__(self):
        return iter(self.students.values())

    def get_student(self, student_id):
        if student_id not in self.students:
            raise ValidationError("Студент не найден")
        return self.students[student_id]

    def get_laboratory(self, laboratory_id):
        if laboratory_id not in self.laboratories:
            raise ValidationError("Лабораторная работа не найдена")
        return self.laboratories[laboratory_id]

    def list_students(self, sort_by="name"):
        keys = {
            "name": lambda student: student.full_name.lower(),
            "group": lambda student: (student.group.lower(), student.full_name.lower()),
            "id": lambda student: student.student_id,
        }
        if sort_by not in keys:
            raise ValidationError("Сортировка: name, group или id")
        return sorted(self.students.values(), key=keys[sort_by])

    def list_laboratories(self):
        return sorted(self.laboratories.values(), key=lambda lab: lab.title.lower())

    @log_operation
    def set_student_active(self, student_id, is_active):
        self.get_student(student_id).is_active = is_active

    def add_student(self, student):
        if not isinstance(student, Student):
            raise ValidationError("Ожидается объект Student")

        if student.student_id in self.students:
            raise ValidationError("Студент с таким ID уже существует")

        self.students[student.student_id] = student

        return student


    def add_laboratory(self, laboratory):
        if not isinstance(laboratory, Laboratory):
            raise ValidationError("Ожидается объект Laboratory")

        if laboratory.laboratory_id in self.laboratories:
            raise ValidationError("Такая лабораторная уже существует")

        self.laboratories[laboratory.laboratory_id] = laboratory

        return laboratory


    @log_operation
    def submit(self, student_id, laboratory_id, score, comment=""):
        if student_id not in self.students:
            raise ValidationError("Студент не найден")

        if laboratory_id not in self.laboratories:
            raise ValidationError("Лабораторная работа не найдена")

        student = self.students[student_id]

        if not student.is_active:
            raise ValidationError("Студент неактивен")

        laboratory = self.laboratories[laboratory_id]

        attempts = [
            submission
            for submission in self.submissions
            if submission.student_id == student_id
            and submission.laboratory_id == laboratory_id
        ]

        attempt_number = len(attempts) + 1

        submission = Submission(
            student_id=student_id,
            laboratory_id=laboratory_id,
            attempt=attempt_number,
            score=score,
            comment=comment,
            max_score=laboratory.max_score
        )

        if submission.score > laboratory.max_score:
            raise ValidationError("Результат превышает максимум лабораторной")

        self.submissions.append(submission)

        return submission


    def search_students(self, query):
        query = query.lower().strip()

        return [
            student
            for student in self.students.values()
            if query in student.student_id.lower()
            or query in student.full_name.lower()
            or query in student.group.lower()
        ]


    def search_laboratories(self, query):
        query = query.lower().strip()

        return [
            laboratory
            for laboratory in self.laboratories.values()
            if query in laboratory.title.lower()
            or query in laboratory.description.lower()
            or any(query in tag for tag in laboratory.tags)
        ]


    def get_student_history(self, student_id):
        if student_id not in self.students:
            raise ValidationError("Студент не найден")

        return [
            submission
            for submission in self.submissions
            if submission.student_id == student_id
        ]


    def get_student_statistics(self, student_id):
        student = self.get_student(student_id)
        history = self.get_student_history(student_id)

        progress = {
            lab_id: {
                "attempts": 0,
                "best": None,
                "max_score": lab.max_score,
                "accepted": False,
            }
            for lab_id, lab in self.laboratories.items()
        }

        for submission in history:
            item = progress[submission.laboratory_id]
            item["attempts"] += 1
            if item["best"] is None or submission.score > item["best"]:
                item["best"] = submission.score
            if submission.status == "accepted":
                item["accepted"] = True

        done = [item for item in progress.values() if item["best"] is not None]
        best = max(done, key=lambda item: item["best"], default=None)

        return {
            "student": student,
            "attempts": len(history),
            "best_result": best["best"] if best else 0,
            "best_max_score": best["max_score"] if best else 0,
            "average_result": (
                sum(item["best"] for item in done) / len(done) if done else 0
            ),
            "completed": sum(item["accepted"] for item in progress.values()),
            "total": len(self.laboratories),
            "missing": [
                lab_id for lab_id, item in progress.items() if not item["accepted"]
            ],
            "progress": progress,
        }


    def get_lab_statistics(self, laboratory_id):
        laboratory = self.get_laboratory(laboratory_id)
        submissions = [
            submission
            for submission in self.submissions
            if submission.laboratory_id == laboratory_id
        ]
        scores = [submission.score for submission in submissions]

        # Диапазоны в процентах от максимального балла работы
        distribution = {"0-49%": 0, "50-69%": 0, "70-84%": 0, "85-100%": 0}
        for score in scores:
            percent = score / laboratory.max_score * 100
            if percent < 50:
                distribution["0-49%"] += 1
            elif percent < 70:
                distribution["50-69%"] += 1
            elif percent < 85:
                distribution["70-84%"] += 1
            else:
                distribution["85-100%"] += 1

        return {
            "laboratory": laboratory,
            "submissions": submissions,
            "best_result": max(scores, default=0),
            "average_result": sum(scores) / len(scores) if scores else 0,
            "distribution": distribution,
        }


    def get_rating(self, count):
        """Первые count мест. Равные результаты делят одно место."""
        if count <= 0:
            raise ValidationError("Количество должно быть положительным")

        results = sorted(
            (self.get_student_statistics(student_id) for student_id in self.students),
            key=lambda stats: stats["average_result"],
            reverse=True,
        )

        rating = []
        place = 0
        previous = None

        for stats in results:
            # round убирает погрешности вещественных чисел при сравнении
            average = round(stats["average_result"], 6)
            if average != previous:
                place += 1
                previous = average
            if place > count:
                break
            rating.append((place, stats))

        return rating


    def iter_report_rows(self):
        """Генератор строк отчёта: по одной на студента."""
        for student_id in self.students:
            stats = self.get_student_statistics(student_id)
            student = stats["student"]
            yield {
                "student_id": student.student_id,
                "full_name": student.full_name,
                "group": student.group,
                "is_active": student.is_active,
                "attempts": stats["attempts"],
                "completed": stats["completed"],
                "total": stats["total"],
                "best_result": stats["best_result"],
                "average_result": round(stats["average_result"], 2),
                "missing": stats["missing"],
            }


    def get_group_statistics(self, group):
        students = [
            student
            for student in self.students.values()
            if student.group.lower() == group.lower()
        ]

        results = []

        for student in students:
            statistics = self.get_student_statistics(
                student.student_id
            )

            results.append(statistics)

        return results




    @log_operation
    def update_submission_status(
        self,
        student_id,
        laboratory_id,
        attempt,
        status,
        comment=""
    ):
        if status not in {"submitted", "accepted", "rejected"}:
            raise ValidationError("Неизвестный статус")

        for submission in self.submissions:
            if (
                submission.student_id == student_id
                and submission.laboratory_id == laboratory_id
                and submission.attempt == attempt
            ):
                submission.status = status

                if comment:
                    submission.comment = comment

                return submission

        raise ValidationError("Попытка не найдена")


    def iter_student_history(self, student_id):
        if student_id not in self.students:
            raise ValidationError("Студент не найден")

        submissions = [
            submission
            for submission in self.submissions
            if submission.student_id == student_id
        ]

        return SubmissionHistory(submissions)


    def generate_student_history(self, student_id):
        if student_id not in self.students:
            raise ValidationError("Студент не найден")

        for submission in self.submissions:
            if submission.student_id == student_id:
                yield submission


    def generate_accepted_submissions(self):
        for submission in self.submissions:
            if submission.status == "accepted":
                yield submission


    def generate_high_scores(self, minimum_score):
        for submission in self.submissions:
            if submission.score >= minimum_score:
                yield submission


    def _capture_state(self):
        return deepcopy({
            "students": self.students,
            "laboratories": self.laboratories,
            "submissions": self.submissions
        })

    def _restore_state(self, snapshot):
        state = deepcopy(snapshot)

        self.students = state["students"]
        self.laboratories = state["laboratories"]
        self.submissions = state["submissions"]

    def create_snapshot(self):
        snapshot = self._capture_state()

        self._snapshots.append(snapshot)

        return snapshot

    @log_operation
    def restore_snapshot(self, snapshot=None):
        if snapshot is None:
            if not self._snapshots:
                raise ValidationError("Нет доступных снимков")

            snapshot = self._snapshots[-1]

        self._restore_state(snapshot)

    @log_operation
    def undo(self):
        if not self._undo_stack:
            raise ValidationError("Нет изменений для отмены")

        snapshot = self._undo_stack.pop()

        self._restore_state(snapshot)
