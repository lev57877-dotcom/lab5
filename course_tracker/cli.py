import csv
import logging
import shlex
from datetime import date

from course_tracker.models import Student, Laboratory
from course_tracker.storage import load_course, save_course
from course_tracker.transactions import transaction
from course_tracker.exceptions import CourseTrackerError
from course_tracker.import_export import (
    export_csv,
    export_json,
    import_students,
    import_submissions,
)
from course_tracker.memory import memory_info, memory_profile


DATA_FILE = "data/course.json"
logger = logging.getLogger("course_tracker")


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
            "import": self.import_command,
            "export": self.export_command,
            "memory": self.memory_command,
            "exit": self.exit_command,
        }

    def run(self):
        print("CourseTracker 1.0")
        print("Введите help для просмотра команд.")

        while True:
            try:
                line = input("\ncourse-tracker> ")
            except (EOFError, KeyboardInterrupt):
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

            logger.info("Команда: %s", line)

            try:
                should_continue = handler(args)
                if not should_continue:
                    break
            except CourseTrackerError as error:
                logger.warning("%s", error)
                print(f"Ошибка: {error}")
            except (TypeError, ValueError, csv.Error) as error:
                logger.warning("%s", error)
                print(f"Некорректные данные: {error}")
            except OSError as error:
                logger.error("%s", error)
                print(f"Ошибка работы с файлом: {error}")

    def help_command(self, args):
        print("""
Команды и примеры:

help
exit
save

student add s001 "Анна Смирнова" P3120
student list [name|group|id]
student show s001
student deactivate s001
student activate s001
student search смир

lab add lab_01 "Базовые типы" 100 2026-10-15 python,types ["Описание"]
lab list
lab show lab_01
lab search python

submit s001 lab_01 87.5 "Первая попытка"
submission accept s001 lab_01 1
submission reject s001 lab_01 1 "Не пройдены проверки"
history s001

report student s001
report group P3120
report lab lab_01
report missing
top 5

import students data/students.csv
import submissions data/submissions.csv
export json exports/report.json
export csv exports/report.csv

snapshot create
snapshot restore
undo
memory
memory profile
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
            if len(args) > 2:
                print("Формат: student list [name|group|id]")
                return True

            sort_by = args[1] if len(args) == 2 else "name"
            students = self.course.list_students(sort_by)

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

            student = self.course.get_student(args[1])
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
                self.course.set_student_active(args[1], action == "activate")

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
            if len(args) not in {6, 7}:
                print(
                    'Формат: lab add ID "Название" '
                    'MAX_SCORE YYYY-MM-DD TAG1,TAG2 ["Описание"]'
                )
                return True

            laboratory_id = args[1]
            title = args[2]
            max_score = float(args[3])
            due_date = date.fromisoformat(args[4])
            tags = args[5].split(",")
            description = args[6] if len(args) == 7 else ""

            laboratory = Laboratory(
                laboratory_id=laboratory_id,
                title=title,
                description=description,
                max_score=max_score,
                due_date=due_date,
                tags=tags
            )

            with transaction(self.course):
                self.course.add_laboratory(laboratory)

            print(f"Лабораторная работа {laboratory_id} добавлена.")

        elif action == "list":
            laboratories = self.course.list_laboratories()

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

            lab = self.course.get_laboratory(args[1])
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
            print(f"Выполнено работ: {stats['completed']}/{stats['total']}")
            print(
                f"Лучший результат: "
                f"{stats['best_result']:.2f}/{stats['best_max_score']:g}"
            )
            print(f"Средний результат: {stats['average_result']:.2f}")

            print("Прогресс по работам:")
            for lab_id, item in stats["progress"].items():
                best = "—" if item["best"] is None else f"{item['best']:g}"
                state = "принята" if item["accepted"] else "не сдана"
                print(
                    f"  {lab_id}: {best}/{item['max_score']:g}, "
                    f"попыток {item['attempts']}, {state}"
                )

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
                    f"Попытки: {stats['attempts']} | "
                    f"Лучший: {stats['best_result']:.2f} | "
                    f"Средний балл: {stats['average_result']:.2f}"
                )

        elif report_type == "lab":
            if len(args) != 2:
                print("Формат: report lab LAB_ID")
                return True

            stats = self.course.get_lab_statistics(args[1])
            lab = stats["laboratory"]

            print(f"Лабораторная: {lab.laboratory_id} — {lab.title}")
            print(f"Количество попыток: {len(stats['submissions'])}")
            print(f"Лучший результат: {stats['best_result']:.2f}/{lab.max_score:g}")
            print(f"Средний результат: {stats['average_result']:.2f}")

            print("Распределение результатов:")
            for name, amount in stats["distribution"].items():
                print(f"  {name}: {amount}")

            for submission in stats["submissions"]:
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

        rating = self.course.get_rating(int(args[0]))

        if not rating:
            print("Студентов пока нет.")

        for place, stats in rating:
            print(
                f"{place}. {stats['student'].full_name} — "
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
            with transaction(self.course):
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

    def import_command(self, args):
        importers = {
            "students": import_students,
            "submissions": import_submissions,
        }
        if len(args) != 2 or args[0] not in importers:
            print("Формат: import students|submissions ПУТЬ")
            return True

        # Транзакция: undo отменит весь импорт целиком
        with transaction(self.course):
            accepted, errors = importers[args[0]](self.course, args[1])

        print(f"Принято записей: {accepted}")
        print(f"Отклонено записей: {len(errors)}")
        for error in errors:
            print(f"  {error}")

        return True

    def export_command(self, args):
        exporters = {"json": export_json, "csv": export_csv}
        if len(args) != 2 or args[0] not in exporters:
            print("Формат: export json|csv ПУТЬ")
            return True

        exporters[args[0]](self.course, args[1])
        print(f"Отчёт сохранён: {args[1]}")
        return True

    def memory_command(self, args):
        if args == ["profile"]:
            statistics, list_peak, generator_peak = memory_profile()
            print("Строки кода, занимающие больше всего памяти:")
            for item in statistics:
                print(f"  {item}")
            print("10000 строк отчёта:")
            print(f"  списком: {list_peak} байт")
            print(f"  генератором: {generator_peak} байт")

        elif not args:
            info = memory_info(self.course)
            print(f"Студенты: {info['students']}")
            print(f"Работы: {info['laboratories']}")
            print(f"Попытки: {info['submissions']}")
            print("Размер внешних коллекций (sys.getsizeof):")
            print(f"  students: {info['students_size']} байт")
            print(f"  laboratories: {info['laboratories_size']} байт")
            print(f"  submissions: {info['submissions_size']} байт")
            print(f"Текущая память: {info['current']} байт")
            print(f"Пиковая память: {info['peak']} байт")
            print("Отчёт по текущим данным:")
            print(f"  списком: {info['list_peak']} байт")
            print(f"  генератором: {info['generator_peak']} байт")

        else:
            print("Формат: memory или memory profile")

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
