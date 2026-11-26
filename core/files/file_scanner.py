import json
import os
import platform
import string
import time

from core.files import file_db
from core.platform_info import IS_MAC

MAX_DEPTH = 40
FULL_RESCAN_DAYS = 7
COMMIT_EVERY = 400

INCLUDE_SYSTEM_DIRS = True

SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata", "appdata",
    "system volume information", "$recycle.bin", "recovery", "node_modules",
    "venv", ".venv", "env", "__pycache__", "site-packages", "library", "proc", "sys",
}
SKIP_EXTENSIONS = {
    ".dll", ".sys", ".tmp", ".pyc", ".pyo", ".log", ".lib", ".obj", ".mui",
    ".manifest", ".cache", ".dat", ".ini",
}


def normalize(text: str) -> str:
    """Нижній регістр, роздільники _ - . замінюються пробілами."""
    text = text.lower().replace("’", "'")
    for ch in "_-.":
        text = text.replace(ch, " ")
    return " ".join(text.split())


# Папки macOS, які не скануються: дублі томів, службові та автомонтовані каталоги.
MAC_SKIP_PATHS = {
    "/System/Volumes", "/Volumes", "/dev", "/cores", "/net", "/home", "/private/var/vm", "/.vol",
    "/.Spotlight-V100", "/.fseventsd", "/.DocumentRevisions-V100", "/.Trashes",
    "/.PKInstallSandboxManager-SystemSoftware",
}


def mac_volumes() -> list:
    """Підключені диски з /Volumes (без символьних посилань і без системного тому, який уже в «/»)."""
    skip_devices = set()
    for path in ("/", os.path.expanduser("~")):
        try:
            skip_devices.add(os.stat(path).st_dev)
        except OSError:
            pass

    volumes = []
    try:
        names = sorted(os.listdir("/Volumes"))
    except OSError:
        return volumes

    for name in names:
        path = os.path.join("/Volumes", name)
        try:
            if os.path.islink(path) or not os.path.isdir(path) or os.stat(path).st_dev in skip_devices:
                continue
        except OSError:
            continue
        volumes.append(path)

    return volumes


def get_roots() -> list:
    if platform.system() == "Windows":
        return [f"{letter}:\\" for letter in string.ascii_uppercase if os.path.exists(f"{letter}:\\")]
    if IS_MAC:
        return ["/"] + mac_volumes()
    return [os.path.expanduser("~")]


def priority_dirs() -> list:
    """Папки, які скануються першими, щоб найчастіші команди працювали вже за секунди."""
    home = os.path.expanduser("~")
    names = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music", "OneDrive"]
    result = [os.path.join(home, n) for n in names if os.path.isdir(os.path.join(home, n))]
    if IS_MAC:
        for extra in ("/Applications", os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs")):
            if os.path.isdir(extra):
                result.append(extra)
    return result + [home]


def should_skip_dir(name: str) -> bool:
    if INCLUDE_SYSTEM_DIRS:
        return False
    low = name.lower()
    return low in SKIP_DIRS or low.startswith(".") or low.startswith("$")


def should_skip_file(name: str) -> bool:
    if INCLUDE_SYSTEM_DIRS:
        return False
    return os.path.splitext(name)[1].lower() in SKIP_EXTENSIONS or name.startswith(".")


def depth(path: str) -> int:
    return path.count(os.sep)


def list_dir(folder: str):
    """Повертає {path: (name, is_dir)} або None, якщо папку не вдалося прочитати."""
    children = {}
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                try:
                    name = entry.name
                    if entry.is_dir(follow_symlinks=False):
                        if IS_MAC and entry.path in MAC_SKIP_PATHS:
                            continue
                        if not should_skip_dir(name):
                            children[entry.path] = (name, True)
                    elif entry.is_file(follow_symlinks=False):
                        if not should_skip_file(name):
                            children[entry.path] = (name, False)
                except OSError:
                    continue
    except (PermissionError, FileNotFoundError, NotADirectoryError, OSError):
        return None
    return children


def make_row(path: str, name: str, is_dir: bool, parent: str):
    norm = normalize(name)
    stem = norm if is_dir else normalize(os.path.splitext(name)[0])
    return (path, name, norm, stem, 1 if is_dir else 0, depth(path), parent)


def remove_vanished_roots(conn, roots: list) -> int:
    """Видаляє з індексу відсутні кореневі диски."""
    removed = 0
    try:
        old_roots = json.loads(file_db.get_meta(conn, "roots", "[]"))
    except ValueError:
        old_roots = []
    for old in old_roots:
        if old not in roots and not os.path.exists(old):
            before = file_db.count_entries(conn)
            file_db.delete_subtree(conn, old)
            removed += before - file_db.count_entries(conn)
    file_db.set_meta(conn, "roots", json.dumps(roots))
    return removed


def reset_if_other_platform(conn) -> bool:
    """Якщо індекс створено в іншій ОС (наприклад, на Windows), очищає його: шляхи там не підходять."""
    current = platform.system()
    saved = file_db.get_meta(conn, "platform")

    if saved is None:
        try:
            old_roots = json.loads(file_db.get_meta(conn, "roots", "[]"))
        except ValueError:
            old_roots = []
        foreign = bool(old_roots) and not all(os.path.isabs(root) for root in old_roots)
        # для Windows-індексу корені виглядають як C:\\ - на macOS/Linux це не абсолютні шляхи
        if current == "Windows":
            foreign = False
    else:
        foreign = saved != current

    if foreign:
        file_db.clear_all(conn)

    file_db.set_meta(conn, "platform", current)
    conn.commit()
    return foreign


def scan(deadline: float = None, force_full: bool = False) -> dict:
    """Оновлює індекс і повертає статистику сканування."""
    conn = file_db.connect()
    stats = {"added": 0, "removed": 0, "dirs_listed": 0, "finished": True}

    try:
        reset_if_other_platform(conn)
        last_full = float(file_db.get_meta(conn, "last_full_scan", 0) or 0)
        full = force_full or (time.time() - last_full) > FULL_RESCAN_DAYS * 86400

        roots = get_roots()
        stats["removed"] += remove_vanished_roots(conn, roots)

        stack = [(r, None) for r in reversed(roots)] + [(p, None) for p in reversed(priority_dirs())]
        visited = set()
        listed_since_commit = 0

        while stack:
            if deadline and time.time() > deadline:
                stats["finished"] = False
                break

            folder, _ = stack.pop()
            key = os.path.normcase(folder)
            if key in visited or depth(folder) > MAX_DEPTH:
                continue
            visited.add(key)

            try:
                mtime = os.stat(folder).st_mtime_ns
            except OSError:
                continue

            row = conn.execute("SELECT mtime_ns FROM dirs WHERE path=?", (folder,)).fetchone()

            if row and row[0] == mtime and not full:
                for (sub,) in conn.execute("SELECT path FROM entries WHERE parent=? AND is_dir=1", (folder,)):
                    stack.append((sub, None))
                continue

            children = list_dir(folder)
            if children is None:
                continue

            stats["dirs_listed"] += 1
            old = {p: d for p, d in conn.execute("SELECT path, is_dir FROM entries WHERE parent=?", (folder,))}

            for path, is_dir in old.items():
                if path not in children or bool(is_dir) != children[path][1]:
                    file_db.delete_subtree(conn, path)
                    stats["removed"] += 1

            rows = []
            for path, (name, is_dir) in children.items():
                if path not in old or bool(old[path]) != is_dir:
                    rows.append(make_row(path, name, is_dir, folder))
                    stats["added"] += 1
                if is_dir:
                    stack.append((path, None))

            if rows:
                conn.executemany("INSERT OR REPLACE INTO entries VALUES (?,?,?,?,?,?,?)", rows)
            conn.execute("INSERT OR REPLACE INTO dirs (path, mtime_ns) VALUES (?, ?)", (folder, mtime))

            listed_since_commit += 1
            if listed_since_commit >= COMMIT_EVERY:
                conn.commit()
                listed_since_commit = 0

        if stats["finished"] and full:
            file_db.set_meta(conn, "last_full_scan", str(time.time()))
        conn.commit()
    finally:
        conn.close()

    return stats
