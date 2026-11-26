import threading
import time


class CommandCancelled(BaseException):
    """Поточну команду зупинено користувачем (кнопка Stop або голос «стоп»)."""


lock = threading.Lock()
cancel_count = 0
command_token = 0
owner = None


def token() -> int:
    return cancel_count


def request_cancel():
    """Просить зупинити поточну команду (і все, що вона зараз робить)."""
    global cancel_count
    with lock:
        cancel_count += 1


def begin_command():
    """Викликається перед початком виконання нової команди (в потоці, що її виконує)."""
    global command_token, owner
    with lock:
        command_token = cancel_count
        owner = threading.get_ident()


def is_cancelled() -> bool:
    return cancel_count != command_token and threading.get_ident() == owner


def raise_if_cancelled():
    """Перериває команду, якщо запрошено зупинку."""
    if cancel_count != command_token and threading.get_ident() == owner:
        raise CommandCancelled()


def sleep(seconds: float, step: float = 0.03):
    """time.sleep, який можна перервати."""
    end = time.time() + seconds
    while True:
        raise_if_cancelled()
        left = end - time.time()
        if left <= 0:
            return
        time.sleep(min(step, left))
