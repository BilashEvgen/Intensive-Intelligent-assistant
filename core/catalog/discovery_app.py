import os
import threading

from core.models import App_command, App_usage, Discovered_app
from core.platform_info import IS_MAC, IS_WINDOWS
from core.catalog.system_apps import list_installed_apps


def is_store_app_path(path: str) -> bool:
    """Перевіряє, чи є шлях ідентифікатором застосунку Windows Store."""
    low = (path or "").strip().lower()
    if low.startswith("shell:") or low.startswith("{"):
        return True
    if "\\" in low or "/" in low:
        return False
    return "!" in low or not low.endswith((".exe", ".lnk", ".bat", ".cmd"))


def is_missing_file_path(path: str) -> bool:
    """True, якщо це абсолютний шлях до файлу, якого вже немає на диску."""
    path = (path or "").strip()
    return bool(path) and not is_store_app_path(path) and os.path.isabs(path) and not os.path.exists(path)


def remove_missing_apps(fresh_apps: list, stdout = None) -> int:
    """Видаляє з бази відсутні застосунки та їхню статистику запусків."""
    fresh_pairs = {(app.get("name"), app.get("path")) for app in fresh_apps if app.get("name") and app.get("path")}
    if not fresh_pairs:
        return 0

    store_scan_ok = any(is_store_app_path(path) for _, path in fresh_pairs)
    removed = 0

    for row in Discovered_app.objects.all():
        if is_store_app_path(row.path):
            gone = store_scan_ok and (row.name, row.path) not in fresh_pairs
        else:
            gone = is_missing_file_path(row.path)

        if gone:
            row.delete()
            removed += 1
            if stdout:
                stdout.write(f"Застосунок більше не знайдено, видалено з бази: {row.name}")

    for usage in App_usage.objects.all():
        if is_missing_file_path(usage.path):
            usage.delete()

    return removed


def foreign_paths(queryset):
    """Записи зі шляхами іншої ОС: на Windows це шляхи macOS (/...), на macOS - усе, що не починається з /."""
    if IS_WINDOWS:
        return queryset.filter(path__startswith = "/")
    return queryset.exclude(path__startswith = "/")


def purge_foreign_apps(stdout = None) -> int:
    """Прибирає шляхи з іншої ОС, якщо базу (db.sqlite3) перенесли між Windows і macOS.

    Результати сканування видаляються (вони створюються заново), а голосові команди зберігаються:
    у них лише очищається шлях, і програма знаходиться заново за назвою.
    Статистика запусків не чіпається: застосунки з чужих шляхів просто не пропонуються.
    """
    removed = foreign_paths(Discovered_app.objects.all()).delete()[0]
    commands = App_command.objects.exclude(path__isnull = True).exclude(path = "")
    reset = foreign_paths(commands).update(path = None)

    if stdout and (removed or reset):
        stdout.write(f"Прибрано шляхи з іншої системи: записів {removed}, команд зі скинутим шляхом {reset}")

    return removed + reset


def scan_and_store_apps(stdout = None):
    if not (IS_WINDOWS or IS_MAC):
        if stdout:
            stdout.write("Сканування застосунків підтримується на Windows і macOS, пропускаємо")
        return True

    purge_foreign_apps(stdout)
    if stdout:
        stdout.write("Сканує застосунки на комп'ютері")

    apps = list_installed_apps()
    exciting_pairs = set(Discovered_app.objects.values_list("name", "path",))

    added_count = 0
    for app in apps:
        name = app.get("name")
        path = app.get("path")
        if not name or not path:
            continue
        if (name, path) in exciting_pairs:
            continue
        Discovered_app.objects.create(name = name, path = path)
        exciting_pairs.add((name, path))
        added_count += 1
        message = f"Знайдено новий застосунок: {name}"
        if stdout:
            stdout.write(message)

    removed_count = remove_missing_apps(apps, stdout)

    summary = (f"Сканування завершено: знайдено {len(apps)} застосунків, "
               f"додано нових {added_count}, видалено зниклих {removed_count}")
    if stdout:
        stdout.write(summary)

def scan_and_store_apps_async(stdout = None):
    thread = threading.Thread(target = scan_and_store_apps, args = (stdout,), daemon = True)
    thread.start()
    return thread
