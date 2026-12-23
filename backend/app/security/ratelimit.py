import time
from collections import defaultdict
from threading import Lock

MAX_FAILS = 5          # itni galat koshishon ke baad block
WINDOW_SECONDS = 600   # 10 minute

_fails: dict[str, list[float]] = defaultdict(list)
_lock = Lock()


def _recent(key: str) -> list[float]:
    now = time.time()
    _fails[key] = [t for t in _fails[key] if now - t < WINDOW_SECONDS]
    return _fails[key]


def is_blocked(key: str) -> bool:
    with _lock:
        return len(_recent(key)) >= MAX_FAILS


def record_failure(key: str) -> None:
    with _lock:
        _recent(key).append(time.time())


def clear(key: str) -> None:
    with _lock:
        _fails.pop(key, None)


def reset_all() -> None:
    with _lock:
        _fails.clear()
