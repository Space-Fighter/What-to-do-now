"""One line of JSON for each event, with the number of the request it belongs to."""
import json
import logging
from contextvars import ContextVar

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


class AsJson(logging.Formatter):
    def format(self, record):
        line = {"time": self.formatTime(record), "level": record.levelname,
                "event": record.getMessage(), "request": request_id.get(),
                **getattr(record, "facts", {})}
        if record.exc_info:
            line["error"] = self.formatException(record.exc_info)
        return json.dumps(line, default=str)


log = logging.getLogger("daypilot")
log.setLevel(logging.INFO)
log.propagate = False
_out = logging.StreamHandler()
_out.setFormatter(AsJson())
log.addHandler(_out)


def note(event: str, **facts):
    """Never pass keys, titles, notes or messages in here."""
    log.info(event, extra={"facts": facts})
