"""Публічний інтерфейс індексу файлів: фоновий скан у базу і пошук по назві."""
import math
import os
import threading
import time
from difflib import SequenceMatcher

from core.files import file_db, file_scanner
from core.files.file_scanner import normalize

INDEX_REFRESH_SECONDS = 600     
RESCAN_MIN_AGE = 30             
RESCAN_DEADLINE = 60            
FUZZY_THRESHOLD = 0.85
TRANSLIT_THRESHOLD = 0.8
MAX_VERIFIED = 200              

scan_lock = threading.Lock()
last_scan_at = 0.0

SYSTEM_MARKERS = ("\\windows\\", "\\program files", "\\programdata\\", "\\appdata\\", "\\$recycle.bin\\", "/usr/", "/lib/", "/library/", "/system/", "/proc/", "/sys/", "node_modules", "site-packages")


def is_system_path(path: str) -> bool:
    low = path.lower()
    return any(marker in low for marker in SYSTEM_MARKERS)



def run_scan(deadline: float = None, force_full: bool = False):
    """Один скан за раз. Повертає статистику або None, якщо інший скан уже йде."""
    global last_scan_at
    if not scan_lock.acquire(blocking=False):
        return None
    try:
        stats = file_scanner.scan(deadline=deadline, force_full=force_full)
        last_scan_at = time.time()
        return stats
    finally:
        scan_lock.release()


def start_index_async(stdout=None):
    """Фоновий потік: перевіряє зміни на диску (нове додає, видалене прибирає з бази) раз на INDEX_REFRESH_SECONDS."""
    def worker():
        first = True
        while True:
            try:
                if stdout and first:
                    stdout.write(f"Індекс файлів: перевіряю зміни на диску (у базі {file_db.count_entries()} елементів)")
                stats = run_scan()
                if stdout and stats and (first or stats["added"] or stats["removed"]):
                    stdout.write(f"Індекс файлів оновлено: додано {stats['added']}, "
                    f"видалено {stats['removed']}, усього {file_db.count_entries()}")
            except Exception as err:
                if stdout:
                    stdout.write(f"Індекс файлів: помилка сканування: {err}")
            first = False
            time.sleep(INDEX_REFRESH_SECONDS)

    threading.Thread(target=worker, daemon=True).start()


def force_rescan() -> bool:
    """Швидка перевірка змін, коли користувач шукає щось нове. True - перевірка була виконана."""
    if time.time() - last_scan_at < RESCAN_MIN_AGE:
        return False
    return run_scan(deadline=time.time() + RESCAN_DEADLINE) is not None


TRANSLIT_OFFICIAL = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ye", "ж": "zh",
    "з": "z", "и": "y", "і": "i", "ї": "yi", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ь": "", "ю": "yu", "я": "ya", "'": "",
}
TRANSLIT_EASY = dict(TRANSLIT_OFFICIAL, **{"и": "i", "ю": "u", "я": "a", "ц": "c", "х": "h", "є": "e", "ї": "i", "й": "i"})


def transliterate_variants(text: str) -> list:
    text = normalize(text)
    if not any("а" <= ch <= "я" or ch in "іїєґ" for ch in text):
        return []
    result = []
    for table in (TRANSLIT_OFFICIAL, TRANSLIT_EASY):
        value = "".join(table.get(ch, ch) for ch in text)
        if value and value not in result:
            result.append(value)
    return result



def rank(entry, home: str):
    path, depth = entry[3], entry[5]
    return (1 if is_system_path(path) else 0, 0 if path.startswith(home) else 1, depth, len(path))


def verify(entries: list) -> list:
    """Лишає тільки те, що справді є на диску; зниклі записи одразу видаляються з бази."""
    home = os.path.expanduser("~")
    ranked = sorted(entries, key=lambda e: rank(e, home))
    good = []
    for entry in ranked:
        if len(good) >= MAX_VERIFIED:
            break
        if os.path.exists(entry[3]):
            good.append(entry)
        else:
            file_db.delete_path(entry[3])
    return good


def like_escape(word: str) -> str:
    return word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def length_bounds(length: int, threshold: float):
    low = math.ceil(length * threshold / (2 - threshold))
    high = math.floor(length * (2 - threshold) / threshold)
    return low, high


def fuzzy(query: str, want_dir: int, threshold: float) -> list:
    low, high = length_bounds(len(query), threshold)
    rows = file_db.query_entries("is_dir=? AND length(stem_norm) BETWEEN ? AND ?",
    (want_dir, low, high), limit=500000)
    matcher = SequenceMatcher()
    matcher.set_seq2(query)
    found = []
    for row in rows:
        matcher.set_seq1(row[2])  
        if (matcher.real_quick_ratio() >= threshold
                and matcher.quick_ratio() >= threshold
                and matcher.ratio() >= threshold):
            found.append(row)
    return found


def search(name: str, kind: str) -> list:
    """Шукає на диску відповідні файли або папки, відсортовані за релевантністю."""
    query = normalize(name)
    if not query:
        return []

    want_dir = 1 if kind == "folder" else 0

    found = verify(file_db.query_entries("is_dir=? AND stem_norm=?", (want_dir, query)))
    if found:
        return found

    words = query.split()
    where = "is_dir=? AND " + " AND ".join("stem_norm LIKE ? ESCAPE '\\'" for _ in words)
    params = (want_dir, *[f"%{like_escape(w)}%" for w in words])
    rows = [r for r in file_db.query_entries(where, params) if set(words) <= set(r[2].split())]
    found = verify(rows)
    if found:
        return found

    found = verify(fuzzy(query, want_dir, FUZZY_THRESHOLD))
    if found:
        return found

    for latin in transliterate_variants(query):
        found = verify(fuzzy(latin, want_dir, TRANSLIT_THRESHOLD))
        if found:
            return found

    return []
