"""Допоміжні функції для macOS: відкриття застосунків і коректне закриття через AppleScript."""
import platform
import subprocess


def mac_major() -> int:
    """Повертає головну версію macOS (13 = Ventura) або 0, якщо визначити не вдалося."""
    try:
        return int(platform.mac_ver()[0].split(".")[0])
    except (ValueError, IndexError):
        return 0


def run_open(args: list):
    """Запускає команду open і піднімає OSError з текстом помилки, якщо вона не вдалася."""
    result = subprocess.run(["open", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise OSError(result.stderr.strip() or f"open завершився з кодом {result.returncode}")


def open_path(path: str):
    """Відкриває .app, папку або файл так само, як подвійний клік у Finder."""
    run_open([path])


def open_app_by_name(name: str):
    """Відкриває застосунок за назвою (наприклад, Calculator)."""
    run_open(["-a", name])


def open_url(url: str):
    """Відкриває URL, зокрема x-apple.systempreferences: для Системних налаштувань."""
    run_open([url])


def applescript_quote(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"')


def quit_app(target: str) -> bool:
    """Просить застосунок завершитися (як Cmd+Q, із запитом на збереження змін).

    target - шлях до .app або назва застосунку. Повертає False, якщо osascript не впорався
    (наприклад, немає дозволу Automation для Terminal).
    """
    script = f'tell application "{applescript_quote(target)}" to quit'
    try:
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return False
    return result.returncode == 0
