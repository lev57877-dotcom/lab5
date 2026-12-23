import logging
from pathlib import Path


def setup_logging(log_file="logs/course_tracker.log"):
    path = Path(log_file)
    path.parent.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )

    logger = logging.getLogger("course_tracker")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
