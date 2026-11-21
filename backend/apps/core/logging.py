import json
import logging
import time


class JSONFormatter(logging.Formatter):
    """One JSON object per line — the format most log aggregators
    (CloudWatch, Datadog, Loki, ...) expect to ingest without a custom
    parser. Intentionally minimal: level, logger name, message, timestamp,
    and exception info when present. Anything passed via `extra=` on a
    log call is merged in automatically, since that's the normal way to
    attach structured context (e.g. `logger.info("...", extra={"user_id": user.id})`)
    without needing every call site to know about this formatter.
    """

    RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()) | {"message", "asctime"}

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime_iso(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        for key, value in record.__dict__.items():
            if key not in self.RESERVED:
                try:
                    json.dumps(value)  # only include values that are actually JSON-serializable
                    payload[key] = value
                except (TypeError, ValueError):
                    payload[key] = repr(value)

        return json.dumps(payload, default=str)

    @staticmethod
    def formatTime_iso(record: logging.LogRecord) -> str:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + f".{int(record.msecs):03d}Z"
