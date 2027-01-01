import logging, threading, time
from contextlib import contextmanager
from logging.handlers import RotatingFileHandler

FORMAT = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")

def _setup():  # runs once, on first import
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    for handler in (logging.StreamHandler(),
                    RotatingFileHandler("app.log", maxBytes=1_000_000,
                                        backupCount=3, encoding="utf-8")):
        handler.setFormatter(FORMAT)
        root.addHandler(handler)

_setup()

@contextmanager
def capture(write):
    """Also send this request's log lines to `write`, with seconds elapsed."""
    start, thread, lines = time.perf_counter(), threading.get_ident(), []

    class Live(logging.Handler):
        def emit(self, record):
            if record.thread == thread:
                lines.append(f"{time.perf_counter() - start:6.1f}s  "
                             f"{record.levelname}  {record.getMessage()}")
                write(lines[-1])

    handler = Live(logging.INFO)
    logging.getLogger().addHandler(handler)
    try:
        yield lines
    finally:
        logging.getLogger().removeHandler(handler)
