"""Запущені застосунки macOS (лише .app із графічним інтерфейсом) без додаткових бібліотек."""
import functools
import os
import plistlib
import re

import psutil

APP_EXE = re.compile(r"^(/.+?\.app)/Contents/MacOS/[^/]+$")

IGNORED_APPS = {
    "python", "pythonw", "terminal", "iterm", "iterm2", "finder", "dock", "systemuiserver",
    "loginwindow", "windowserver", "controlcenter", "notificationcenter", "universalaccessauthwarn",
}
NEVER_QUIT = {"finder", "dock", "systemuiserver", "loginwindow", "windowserver"}


def truthy(value) -> bool:
    return value is True or value in (1, "1", "true", "True", "YES", "yes")


@functools.lru_cache(maxsize=1024)
def bundle_info(bundle: str) -> dict:
    """Читає Info.plist застосунку; для невдачі повертає порожній словник."""
    try:
        with open(os.path.join(bundle, "Contents", "Info.plist"), "rb") as file:
            return plistlib.load(file)
    except Exception:
        return {}


def running_gui_apps() -> list:
    """Повертає [{pid, path, name, id}] для запущених застосунків, які мають інтерфейс (не службові агенти)."""
    apps = []

    for proc in psutil.process_iter(["pid", "exe"]):
        exe = proc.info.get("exe")
        if not exe:
            continue

        match = APP_EXE.match(exe)
        if not match:
            continue

        bundle = match.group(1)
        if ".app/" in bundle:
            continue

        info = bundle_info(bundle)
        if truthy(info.get("LSUIElement")) or truthy(info.get("LSBackgroundOnly")):
            continue

        apps.append({
            "pid": proc.info["pid"],
            "path": bundle,
            "name": os.path.basename(bundle)[:-4],
            "id": info.get("CFBundleIdentifier", ""),
        })

    return apps


def snapshot() -> dict:
    """Повертає {pid: (шлях до .app, назва)} для стеження за запусками."""
    own_pid = os.getpid()
    result = {}

    for app in running_gui_apps():
        if app["pid"] == own_pid or app["name"].lower() in IGNORED_APPS:
            continue
        result[app["pid"]] = (app["path"], app["name"])

    return result


def any_alive(pids) -> bool:
    return any(psutil.pid_exists(pid) for pid in pids)


def terminate(pids, timeout: float = 3.0) -> bool:
    """Надсилає SIGTERM і чекає завершення; True, якщо хоч один процес зупинено."""
    procs = []
    for pid in pids:
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            procs.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not procs:
        return False

    gone, _ = psutil.wait_procs(procs, timeout=timeout)
    return bool(gone)
