import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

APP_LOGGER_NAME = "netpulse"
SENSITIVE_KEYS = frozenset({"password", "token", "api_key", "authorization", "secret"})

_configured = False


def redact_sensitive(_logger: Any, _method: str, event_dict: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
    """Last-resort safety net: mask values of known sensitive top-level keys."""
    for key in event_dict:
        if key.lower() in SENSITIVE_KEYS:
            event_dict[key] = "***"
    return event_dict


class _CurrentStdoutHandler(logging.StreamHandler):
    # Resolve sys.stdout on every write so pytest's capsys can capture the JSON lines.
    @property
    def stream(self):
        return sys.stdout

    @stream.setter
    def stream(self, _value):
        pass


def configure_logging(level: int = logging.INFO) -> None:
    global _configured
    if _configured:
        return

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            redact_sensitive,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Own handler on the "netpulse" logger only; Uvicorn's handlers are left untouched.
    handler = _CurrentStdoutHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    app_logger = logging.getLogger(APP_LOGGER_NAME)
    app_logger.handlers = [handler]
    app_logger.setLevel(level)
    app_logger.propagate = False

    _configured = True
