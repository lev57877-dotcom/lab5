from course_tracker.models import Student, Laboratory, Submission
from course_tracker.exceptions import ValidationError

from course_tracker.iterators import SubmissionHistory

from copy import deepcopy

class Course:

    def __init__(self):
        self.students = {}
        self.laboratories = {}
        self.submissions = []

        self._snapshots = []
        self._undo_stack = []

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
            comment=comment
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
        if student_id not in self.students:
            raise ValidationError("Студент не найден")

        history = self.get_student_history(student_id)

        best_scores = {}
        completed_labs = set()

        for submission in history:
            lab_id = submission.laboratory_id

            if lab_id not in best_scores:
                best_scores[lab_id] = submission.score
            else:
                best_scores[lab_id] = max(
                    best_scores[lab_id],
                    submission.score
                )

            if submission.status == "accepted":
                completed_labs.add(lab_id)

        best_result = max(best_scores.values(), default=0)

        average_result = (
            sum(best_scores.values()) / len(best_scores)
            if best_scores else 0
        )

        missing_labs = [
            lab_id
            for lab_id in self.laboratories
            if lab_id not in completed_labs
        ]

        return {
            "student": self.students[student_id],
            "attempts": len(history),
            "best_result": best_result,
            "average_result": average_result,
            "completed": len(completed_labs),
            "total": len(self.laboratories),
            "missing": missing_labs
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

    def restore_snapshot(self, snapshot=None):
        if snapshot is None:
            if not self._snapshots:
                raise ValidationError("Нет доступных снимков")

            snapshot = self._snapshots[-1]

        self._restore_state(snapshot)

    def undo(self):
        if not self._undo_stack:
            raise ValidationError("Нет изменений для отмены")

        snapshot = self._undo_stack.pop()

        self._restore_state(snapshot)
