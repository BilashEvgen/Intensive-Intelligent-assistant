import os
import platform
import subprocess

MAC_APP_DIRS = (
    "/Applications",
    "/Applications/Utilities",
    "/System/Applications",
    "/System/Applications/Utilities",
    "/System/Library/CoreServices/Applications",
    "~/Applications",
)
MAC_EXTRA_APPS = ("/System/Library/CoreServices/Finder.app",)
MAC_MAX_DEPTH = 2


def iter_mac_apps():
    """Повертає (назва без .app, шлях) для застосунків із стандартних каталогів macOS."""
    for extra in MAC_EXTRA_APPS:
        if os.path.isdir(extra):
            yield os.path.basename(extra)[:-4], extra

    for base in MAC_APP_DIRS:
        base = os.path.expanduser(base)
        if not os.path.isdir(base):
            continue

        base_depth = base.rstrip("/").count("/")
        for root, dirs, _ in os.walk(base):
            depth = root.rstrip("/").count("/") - base_depth
            apps = [d for d in dirs if d.lower().endswith(".app")]
            for app in apps:
                yield app[:-4], os.path.join(root, app)

            # всередину .app не заходимо
            dirs[:] = [d for d in dirs if not d.lower().endswith(".app")]
            if depth + 1 >= MAC_MAX_DEPTH:
                dirs[:] = []


def find_mac_app(app_name: str):
    """Шукає .app за назвою: спочатку точний збіг, потім входження."""
    wanted = app_name.lower().strip()
    if not wanted:
        return None

    partial = None
    for name, path in iter_mac_apps():
        low = name.lower()
        if low == wanted:
            return path
        if partial is None and wanted in low:
            partial = path

    return partial


def find_app_path(app_name: str):
    system = platform.system()

    if app_name.lower().endswith(".exe"):
        app_name = app_name[:-4]
    elif app_name.lower().endswith(".app"):
        app_name = app_name[:-4]

    if system == "Darwin":
        path = find_mac_app(app_name)
        if path:
            return path

    try:
        if system == "Windows":
            command = ["where", app_name]
        else:
            command = ["which", app_name]

        result = subprocess.run(
            command,
            capture_output = True,
            text = True
        )
        if result.returncode == 0 and result.stdout.strip():
            path = result.stdout.strip().split("\n")[0].strip()
            if os.path.exists(path):
                return path
    except:
        pass

    if system == "Windows":
        shortcut_dirs = [
            os.path.expanduser("~\\Desktop"),
            "C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs",
            "C:\\Users\\Public\\Desktop",
            os.path.join(os.environ.get("APPDATA",""),
                "Microsoft\\Windows\\Start Menu\\Programs"
                ),

        ]

        for dir in shortcut_dirs:
            if not os.path.exists(dir):
                continue
            for root, dirs, files in os.walk(dir):
                for file in files:
                    if file.lower().endswith(".lnk") and app_name.lower() in file.lower():
                        return os.path.join(root, file)
        search_dirs =  [
            os.environ.get("ProgramFiles", "C:\\Program Files"),
            os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"),
            os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32"),
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local")),
            os.path.expanduser("~\\AppData\\Roaming")
        ]
        extensions = [".exe"]
    else:
        search_dirs = [
            "/usr/bin",
            "/usr/local/bin",
            "/opt/homebrew/bin",
            "/Applications",
            os.path.expanduser("~/Applications")
        ]
        extensions = [""]

    for root_dir in search_dirs:

        if not os.path.exists(root_dir):
            continue
        for root, dirs, files in os.walk(root_dir):
            for file in files:
                for ext in extensions:
                    if file.lower() == app_name.lower() + ext:
                        return os.path.join(root, file)
            if root.count(os.sep) - root_dir.count(os.sep) > 3:
                dirs[:] = []

    return None
