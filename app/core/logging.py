import logging
from app.core.config import settings


def configure_logging() -> None:
    level = settings.LOG_LEVEL
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
