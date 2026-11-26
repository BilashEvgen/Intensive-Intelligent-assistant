import os
import platform
import subprocess
import time

import psutil

from core.launcher import mac_tools
from core.models import App_command
from core.processes import mac_apps
from core.processes.process_watcher import resolve_shortcut_target
from core.processes.running_apps import snapshot_window_details, send_close, protected_pids
from core.catalog.system_apps import app_match_score
from core.launcher.system_launcher import find_system_target, SYSTEM_MATCH_LOOSE, SYSTEM_PROCESSES
from core.platform_info import IS_MAC

CLOSE_THRESHOLD = 0.8
COMMAND_MATCH_THRESHOLD = 0.8
CLOSE_WAIT_SECONDS = 2.5

BROWSER_EXES = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "vivaldi.exe"}
SHELL_TITLES = {"program manager"}
NEVER_KILL = {"explorer.exe"}


def is_shell_window(window: dict) -> bool:
    """Перевіряє, чи є вікно робочим столом Windows."""
    return window["title"].lower().strip() in SHELL_TITLES and os.path.basename(window["exe"]).lower() == "explorer.exe"


def command_exes(candidates: list) -> set:
    """Повертає імена exe команд із бази, назва яких збігається з почутою."""
    exes = set()

    for app in App_command.objects.all():
        names = [name for name in (app.app_name, app.key_word) if name]
        matched = any(
            app_match_score(candidate, name) >= COMMAND_MATCH_THRESHOLD
            for candidate in candidates for name in names
        )
        if not matched:
            continue

        path = app.path or ""
        if path.lower().endswith(".lnk"):
            path = resolve_shortcut_target(path)
        if path.lower().endswith(".exe"):
            exes.add(os.path.basename(path).lower())

    return exes


def window_score(window: dict, names: list, exes: set) -> float:
    """Оцінює, наскільки вікно підходить під почуту назву."""
    exe_base = os.path.basename(window["exe"]).lower()

    if exe_base in exes:
        return 1.0

    title = window["title"].lower().strip()
    use_title = exe_base not in BROWSER_EXES and title not in SHELL_TITLES
    best = 0.0

    for name in names:
        best = max(best, app_match_score(name, window["name"]))
        if use_title and title:
            best = max(best, app_match_score(name, title))

    return best


def find_windows_to_close(names: list, exes: set, windows: list) -> list:
    """Повертає вікна однієї програми, яка найкраще підходить під назву."""
    best = None
    best_score = 0.0

    windows = [window for window in windows if not is_shell_window(window)]

    for window in windows:
        score = window_score(window, names, exes)
        if score >= CLOSE_THRESHOLD and score > best_score:
            best, best_score = window, score

    if best is None:
        return []

    if best["host"]:
        return [w for w in windows if w["hwnd"] == best["hwnd"] or (w["host"] and w["title"] == best["title"])]

    return [w for w in windows if w["exe"] == best["exe"]]


def mac_command_names(candidates: list) -> set:
    """Повертає назви застосунків (без .app) із команд у базі, що збігаються з почутою назвою."""
    names = set()

    for app in App_command.objects.all():
        keys = [name for name in (app.app_name, app.key_word) if name]
        matched = any(
            app_match_score(candidate, key) >= COMMAND_MATCH_THRESHOLD
            for candidate in candidates for key in keys
        )
        if not matched or not app.path:
            continue

        base = os.path.basename(app.path.rstrip("/"))
        names.add(os.path.splitext(base)[0].lower())

    return names


def find_mac_app(names: list, command_names: set, apps: list):
    """Повертає запущений застосунок, який найкраще підходить під назву."""
    best = None
    best_score = 0.0

    for app in apps:
        low = app["name"].lower()
        if low in mac_apps.NEVER_QUIT:
            continue

        score = 1.0 if low in command_names else max(app_match_score(name, low) for name in names)
        if score >= CLOSE_THRESHOLD and score > best_score:
            best, best_score = app, score

    return best


def wait_mac_closed(pids: list, timeout: float = CLOSE_WAIT_SECONDS) -> bool:
    """Чекає, поки процеси завершаться; True, якщо всі закрилися."""
    end = time.time() + timeout
    while time.time() < end:
        if not mac_apps.any_alive(pids):
            return True
        time.sleep(0.1)
    return not mac_apps.any_alive(pids)


def close_by_voice_mac(candidates: list):
    """Закриває застосунок на macOS: спочатку як Cmd+Q (із запитом на збереження), потім SIGTERM."""
    entry = find_system_target(candidates, SYSTEM_MATCH_LOOSE)
    label = entry["title"] if entry else candidates[0]
    names = [candidate.lower() for candidate in candidates]
    system_names = set()

    if entry:
        names += [name.lower() for name in entry["names"]] + [entry["title"].lower()]
        system_names = {name.lower() for name in SYSTEM_PROCESSES.get(entry["title"], ())}
        names += list(system_names)

    protected = protected_pids()
    apps = [app for app in mac_apps.running_gui_apps() if app["pid"] not in protected]
    command_names = mac_command_names(candidates) | system_names
    app = find_mac_app(names, command_names, apps)

    if app:
        pids = [item["pid"] for item in apps if item["path"] == app["path"]]

        if mac_tools.quit_app(app["path"]):
            return ("closed" if wait_mac_closed(pids) else "pending"), label

        if not mac_apps.any_alive(pids):
            return "closed", label

        mac_apps.terminate(pids)
        return ("pending" if mac_apps.any_alive(pids) else "killed"), label

    targets = {name.lower() for name in command_names if name}
    if not targets:
        return "not_found", label

    pids = []
    for proc in psutil.process_iter(["pid", "name"]):
        proc_name = (proc.info.get("name") or "").lower()
        if proc.info["pid"] in protected or proc_name in mac_apps.NEVER_QUIT:
            continue
        if os.path.splitext(proc_name)[0] in targets:
            pids.append(proc.info["pid"])

    return ("killed" if pids and mac_apps.terminate(pids) else "not_found"), label


def close_by_voice(candidates: list):
    """Закриває застосунок і повертає статус операції та його назву."""
    if IS_MAC:
        return close_by_voice_mac(candidates)

    if platform.system() != "Windows":
        return "unsupported", ""

    entry = find_system_target(candidates, SYSTEM_MATCH_LOOSE)
    label = entry["title"] if entry else candidates[0]
    names = [candidate.lower() for candidate in candidates]

    if entry:
        names += [name.lower() for name in entry["names"]] + [entry["title"].lower()]

    exes = command_exes(candidates)
    group = find_windows_to_close(names, exes, snapshot_window_details())

    if group:
        for window in group:
            send_close(window["hwnd"])

        time.sleep(CLOSE_WAIT_SECONDS)
        still_open = {window["hwnd"] for window in snapshot_window_details()}
        pending = [window for window in group if window["hwnd"] in still_open]
        return ("pending" if pending else "closed"), label

    processes = set(exes)
    if entry:
        processes.update(SYSTEM_PROCESSES.get(entry["title"], ()))
    processes = {name for name in processes if name.lower() not in NEVER_KILL}

    killed = False
    for process in processes:
        result = subprocess.run(["taskkill", "/IM", process, "/F"], capture_output=True)
        killed = killed or result.returncode == 0

    return ("killed" if killed else "not_found"), label
