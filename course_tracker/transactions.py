from contextlib import contextmanager


@contextmanager
def transaction(course):
    snapshot = course._capture_state()

    try:
        yield course

    except Exception:
        course._restore_state(snapshot)
        raise

    else:
        course._undo_stack.append(snapshot)
