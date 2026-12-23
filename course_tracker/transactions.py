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
        # Если ничего не изменилось, отменять нечего.
        if course._capture_state() != snapshot:
            course._undo_stack.append(snapshot)
