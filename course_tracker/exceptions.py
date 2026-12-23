class CourseTrackerError(Exception):
    pass


class ValidationError(CourseTrackerError):
    pass


class StorageError(CourseTrackerError):
    pass
