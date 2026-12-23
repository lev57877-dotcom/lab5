from course_tracker.course import Course
from course_tracker.models import Student
from course_tracker.storage import save_course, load_course

course = Course()

course.add_student(
    Student("s001", "Анна Смирнова", "P3120")
)

save_course(course, "data/course.json")

print("Данные сохранены")

loaded_course = load_course("data/course.json")

print("Данные загружены")
print(loaded_course.students["s001"].full_name)