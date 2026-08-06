from __future__ import annotations

import logging
from logging.config import dictConfig


def configure_logging(level: str = "INFO") -> None:
    """Install a single dictConfig so module loggers actually emit under uvicorn.

    Without this, `logging.getLogger(__name__).info(...)` calls in the app
    modules silently drop because no root handler is attached.
    """
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                }
            },
            "loggers": {
                # Route app loggers through our handler at INFO by default.
                "src": {"handlers": ["console"], "level": level, "propagate": False},
                # Keep uvicorn's own loggers on their default handlers.
                "uvicorn.error": {"level": "INFO"},
                "uvicorn.access": {"level": "WARNING"},
            },
            "root": {"handlers": ["console"], "level": level},
        }
    )
    logging.captureWarnings(True)
