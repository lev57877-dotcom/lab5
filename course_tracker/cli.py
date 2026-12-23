import shlex
from datetime import date

from course_tracker.course import Course
from course_tracker.models import Student, Laboratory
from course_tracker.storage import load_course, save_course
from course_tracker.transactions import transaction
from course_tracker.exceptions import ValidationError


DATA_FILE = "data/course.json"


class CourseTrackerCLI:
    def __init__(self):
        self.course = load_course(DATA_FILE)

        self.commands = {
            "help": self.help_command,
            "student": self.student_command,
            "lab": self.lab_command,
            "submit": self.submit_command,
            "submission": self.submission_command,
            "history": self.history_command,
            "report": self.report_command,
            "top": self.top_command,
            "snapshot": self.snapshot_command,
            "undo": self.undo_command,
            "save": self.save_command,
            "exit": self.exit_command,
        }

    def run(self):
        print("CourseTracker 1.0")
        print("Введите help для просмотра команд.")

        while True:
            try:
                line = input("\ncourse-tracker> ")
            except EOFError:
                print()
                self.save_command([])
                break

            if not line.strip():
                continue

            try:
                parts = shlex.split(line)
            except ValueError:
                print("Ошибка: проверьте кавычки в команде.")
                continue

            command = parts[0].lower()
            args = parts[1:]
            handler = self.commands.get(command)

            if handler is None:
                print("Неизвестная команда. Введите help.")
                continue

            try:
                should_continue = handler(args)
                if not should_continue:
                    break
            except ValidationError as error:
                print(f"Ошибка: {error}")
            except KeyError as error:
                print(f"Не найден объект: {error}")
            except (TypeError, ValueError) as error:
                print(f"Некорректные аргументы команды: {error}")
            except OSError as error:
                print(f"Ошибка работы с файлом: {error}")

    def help_command(self, args):
        print("""
Основные команды:

help
exit
save

student add ID "Имя" GROUP
student list
student show ID
student deactivate ID
student activate ID
student search QUERY

lab add ID "Название" MAX_SCORE YYYY-MM-DD TAGS
lab list
lab show ID
lab search QUERY

submit STUDENT_ID LAB_ID SCORE "Комментарий"
submission accept STUDENT_ID LAB_ID ATTEMPT
submission reject STUDENT_ID LAB_ID ATTEMPT "Комментарий"
history STUDENT_ID

report student STUDENT_ID
report group GROUP
report lab LAB_ID
report missing
top COUNT

snapshot create
snapshot restore
undo
        """)
        return True

    def student_command(self, args):
        if not args:
            print("Укажите подкоманду: add, list, show, search...")
            return True

        action = args[0].lower()

        if action == "add":
            if len(args) != 4:
                print('Формат: student add ID "Имя" GROUP')
                return True

            student = Student(
                student_id=args[1],
                full_name=args[2],
                group=args[3]
            )

            with transaction(self.course):
                self.course.add_student(student)

            print(f"Студент {student.student_id} добавлен.")

        elif action == "list":
            students = sorted(
                self.course.students.values(),
                key=lambda student: student.full_name.lower()
            )

            if not students:
                print("Студентов пока нет.")
                return True

            for student in students:
                status = "активен" if student.is_active else "неактивен"
                print(
                    f"{student.student_id} | "
                    f"{student.full_name} | "
                    f"{student.group} | {status}"
                )

        elif action == "show":
            if len(args) != 2:
                print("Формат: student show ID")
                return True

            student = self.course.students[args[1]]
            print(f"ID: {student.student_id}")
            print(f"Имя: {student.full_name}")
            print(f"Группа: {student.group}")
            print(f"Активен: {student.is_active}")
            print(f"Дата регистрации: {student.registered_at}")

        elif action in {"activate", "deactivate"}:
            if len(args) != 2:
                print(f"Формат: student {action} ID")
                return True

            with transaction(self.course):
                student = self.course.students[args[1]]
                student.is_active = action == "activate"

            print("Статус студента обновлён.")

        elif action == "search":
            if len(args) < 2:
                print("Формат: student search QUERY")
                return True

            query = " ".join(args[1:])
            results = self.course.search_students(query)

            if not results:
                print("Студенты не найдены.")
            else:
                for student in results:
                    print(
                        f"{student.student_id} | "
                        f"{student.full_name} | {student.group}"
                    )
        else:
            print("Неизвестная подкоманда student.")

        return True

    def lab_command(self, args):
        if not args:
            print("Укажите подкоманду: add, list, show, search.")
            return True

        action = args[0].lower()

        if action == "add":
            if len(args) != 6:
                print(
                    'Формат: lab add ID "Название" '
                    'MAX_SCORE YYYY-MM-DD TAG1,TAG2'
                )
                return True

            laboratory_id = args[1]
            title = args[2]
            max_score = float(args[3])
            due_date = date.fromisoformat(args[4])
            tags = set(args[5].split(","))

            laboratory = Laboratory(
                laboratory_id=laboratory_id,
                title=title,
                description=title,
                max_score=max_score,
                due_date=due_date,
                tags=tags
            )

            with transaction(self.course):
                self.course.add_laboratory(laboratory)

            print(f"Лабораторная работа {laboratory_id} добавлена.")

        elif action == "list":
            laboratories = sorted(
                self.course.laboratories.values(),
                key=lambda lab: lab.title.lower()
            )

            if not laboratories:
                print("Лабораторных работ пока нет.")
                return True

            for lab in laboratories:
                print(
                    f"{lab.laboratory_id} | "
                    f"{lab.title} | "
                    f"{lab.max_score:g} баллов | "
                    f"до {lab.due_date}"
                )

        elif action == "show":
            if len(args) != 2:
                print("Формат: lab show ID")
                return True

            lab = self.course.laboratories[args[1]]
            print(f"ID: {lab.laboratory_id}")
            print(f"Название: {lab.title}")
            print(f"Описание: {lab.description}")
            print(f"Максимальный балл: {lab.max_score}")
            print(f"Срок сдачи: {lab.due_date}")
            print(f"Теги: {', '.join(sorted(lab.tags))}")

        elif action == "search":
            if len(args) < 2:
                print("Формат: lab search QUERY")
                return True

            query = " ".join(args[1:])
            results = self.course.search_laboratories(query)

            if not results:
                print("Лабораторные работы не найдены.")
            else:
                for lab in results:
                    print(f"{lab.laboratory_id} | {lab.title}")
        else:
            print("Неизвестная подкоманда lab.")

        return True

    def submit_command(self, args):
        if len(args) not in {3, 4}:
            print('Формат: submit STUDENT_ID LAB_ID SCORE "Комментарий"')
            return True

        student_id = args[0]
        laboratory_id = args[1]
        score = float(args[2])
        comment = args[3] if len(args) == 4 else ""

        with transaction(self.course):
            submission = self.course.submit(
                student_id,
                laboratory_id,
                score,
                comment
            )

        print(f"Сохранена попытка № {submission.attempt}.")
        return True

    def submission_command(self, args):
        if len(args) < 4:
            print(
                'Формат: submission accept STUDENT_ID LAB_ID ATTEMPT\n'
                'или: submission reject STUDENT_ID LAB_ID ATTEMPT "Комментарий"'
            )
            return True

        action = args[0].lower()
        student_id = args[1]
        laboratory_id = args[2]
        attempt = int(args[3])
        comment = " ".join(args[4:])

        if action == "accept":
            if len(args) != 4:
                print("Формат: submission accept STUDENT_ID LAB_ID ATTEMPT")
                return True
            status = "accepted"
        elif action == "reject":
            status = "rejected"
        else:
            print("Доступные действия: accept, reject.")
            return True

        with transaction(self.course):
            self.course.update_submission_status(
                student_id,
                laboratory_id,
                attempt,
                status,
                comment
            )

        if status == "accepted":
            print("Попытка принята.")
        else:
            print("Попытка отклонена.")

        return True

    def history_command(self, args):
        if len(args) != 1:
            print("Формат: history STUDENT_ID")
            return True

        history = self.course.get_student_history(args[0])

        if not history:
            print("История попыток пуста.")
            return True

        for submission in history:
            print(
                f"{submission.laboratory_id} | "
                f"Попытка № {submission.attempt} | "
                f"{submission.score:g} баллов | "
                f"{submission.status} | "
                f"{submission.submitted_at}"
            )

        return True

    def report_command(self, args):
        if not args:
            print("Формат: report student ID / group GROUP / lab ID / missing")
            return True

        report_type = args[0].lower()

        if report_type == "student":
            if len(args) != 2:
                print("Формат: report student STUDENT_ID")
                return True

            stats = self.course.get_student_statistics(args[1])
            student = stats["student"]

            print(f"\n{student.full_name}")
            print(f"Группа: {student.group}")
            print(f"Количество попыток: {stats['attempts']}")
            print(
                f"Выполнено работ: "
                f"{stats['completed']}/{stats['total']}"
            )
            print(f"Лучший результат: {stats['best_result']:.2f}")
            print(f"Средний результат: {stats['average_result']:.2f}")

            if stats["missing"]:
                print("Не сданы:", ", ".join(stats["missing"]))
            else:
                print("Все лабораторные работы выполнены.")

        elif report_type == "group":
            if len(args) != 2:
                print("Формат: report group GROUP")
                return True

            results = self.course.get_group_statistics(args[1])
            if not results:
                print("В этой группе нет студентов.")
                return True

            for stats in results:
                student = stats["student"]
                print(
                    f"{student.full_name} | "
                    f"Работы: {stats['completed']}/{stats['total']} | "
                    f"Средний балл: {stats['average_result']:.2f}"
                )

        elif report_type == "lab":
            if len(args) != 2:
                print("Формат: report lab LAB_ID")
                return True

            lab_id = args[1]
            if lab_id not in self.course.laboratories:
                raise ValidationError("Лабораторная работа не найдена")

            submissions = [
                submission for submission in self.course.submissions
                if submission.laboratory_id == lab_id
            ]

            print(f"Лабораторная: {lab_id}")
            print(f"Количество попыток: {len(submissions)}")
            for submission in submissions:
                print(
                    f"{submission.student_id} | "
                    f"{submission.score:g} | {submission.status}"
                )

        elif report_type == "missing":
            if len(args) != 1:
                print("Формат: report missing")
                return True

            found = False
            for student in self.course.students.values():
                stats = self.course.get_student_statistics(student.student_id)
                if stats["missing"]:
                    found = True
                    print(
                        f"{student.full_name}: "
                        f"{', '.join(stats['missing'])}"
                    )

            if not found:
                print("Несданных лабораторных работ нет.")

        else:
            print("Неизвестный тип отчёта.")

        return True

    def top_command(self, args):
        if len(args) != 1:
            print("Формат: top COUNT")
            return True

        count = int(args[0])
        if count <= 0:
            print("Количество должно быть положительным.")
            return True

        results = [
            self.course.get_student_statistics(student_id)
            for student_id in self.course.students
        ]
        results.sort(
            key=lambda stats: stats["average_result"],
            reverse=True
        )

        if not results:
            print("Студентов пока нет.")
            return True

        for position, stats in enumerate(results[:count], start=1):
            student = stats["student"]
            print(
                f"{position}. {student.full_name} — "
                f"{stats['average_result']:.2f}"
            )

        return True

    def snapshot_command(self, args):
        if len(args) != 1:
            print("Формат: snapshot create или snapshot restore")
            return True

        if args[0] == "create":
            self.course.create_snapshot()
            print("Снимок состояния создан.")
        elif args[0] == "restore":
            self.course.restore_snapshot()
            print("Последний снимок восстановлен.")
        else:
            print("Неизвестная команда snapshot.")

        return True

    def undo_command(self, args):
        if args:
            print("Формат: undo")
            return True

        self.course.undo()
        print("Последнее изменение отменено.")
        return True

    def save_command(self, args):
        if args:
            print("Формат: save")
            return True

        save_course(self.course, DATA_FILE)
        print("Данные сохранены.")
        return True

    def exit_command(self, args):
        if args:
            print("Формат: exit")
            return True

        self.save_command([])
        print("Работа завершена.")
        return False
