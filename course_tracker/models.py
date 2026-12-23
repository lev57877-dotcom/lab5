import math
from dataclasses import InitVar, dataclass, field
from datetime import date, datetime

from course_tracker.exceptions import ValidationError


@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: datetime = field(default_factory=datetime.now)
    is_active: bool = True

    def __post_init__(self):
        if not self.student_id or self.student_id.strip() == "":
            raise ValidationError("ID студента не может быть пустым")

        if " " in self.student_id:
            raise ValidationError("ID не должен содержать пробелы")

        if not self.full_name or self.full_name.strip() == "":
            raise ValidationError("Имя студента не может быть пустым")

        self.full_name = self.full_name.strip()


@dataclass
class Laboratory:
    laboratory_id: str
    title: str
    description: str
    max_score: float
    due_date: date
    tags: set[str] = field(default_factory=set)

    def __post_init__(self):
        if not self.laboratory_id or not self.laboratory_id.strip():
            raise ValidationError("ID лабораторной не может быть пустым")

        if " " in self.laboratory_id:
            raise ValidationError("ID не должен содержать пробелы")

        if not self.title or not self.title.strip():
            raise ValidationError("Название не может быть пустым")

        if not math.isfinite(self.max_score) or self.max_score <= 0:
            raise ValidationError("Максимальный результат должен быть положительным")

        normalized_tags = set()

        tags = list(self.tags)

        for tag in tags:
            tag = tag.strip().lower()

            if not tag:
                raise ValidationError("Теги не могут быть пустыми")

            normalized_tags.add(tag)

        if len(normalized_tags) != len(tags):
            raise ValidationError("Теги не должны повторяться")

        self.tags = normalized_tags
        self.title = self.title.strip()



@dataclass
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    submitted_at: datetime = field(default_factory=datetime.now)
    comment: str = ""
    status: str = "submitted"
    max_score: InitVar[float] = 100

    def __post_init__(self, max_score):
        if not self.student_id or not self.student_id.strip():
            raise ValidationError("ID студента не может быть пустым")

        if not self.laboratory_id or not self.laboratory_id.strip():
            raise ValidationError("ID лабораторной не может быть пустым")

        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool):
            raise ValidationError("Номер попытки должен быть целым числом")

        if self.attempt <= 0:
            raise ValidationError("Номер попытки должен быть положительным")

        if not isinstance(self.score, (int, float)) or isinstance(self.score, bool):
            raise ValidationError("Результат должен быть числом")

        if not 0 <= self.score <= max_score:
            raise ValidationError(f"Результат должен находиться от 0 до {max_score:g}")

        if self.status not in {"submitted", "accepted", "rejected"}:
            raise ValidationError("Неизвестный статус попытки")
