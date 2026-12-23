class SubmissionIterator:
    def __init__(self, submissions):
        self.submissions = submissions
        self.index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self.index >= len(self.submissions):
            raise StopIteration

        submission = self.submissions[self.index]
        self.index += 1

        return submission


class SubmissionHistory:
    def __init__(self, submissions):
        self.submissions = submissions

    def __iter__(self):
        return SubmissionIterator(self.submissions)

