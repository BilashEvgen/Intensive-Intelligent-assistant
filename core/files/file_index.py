import math
import os
import threading
import time
from difflib import SequenceMatcher

from core import control
from core.files import file_db, file_scanner
from core.files.file_scanner import normalize
from core.language import english_names

INDEX_REFRESH_SECONDS = 600
RESCAN_MIN_AGE = 30
RESCAN_DEADLINE = 60
FUZZY_THRESHOLD = 0.85
TRANSLIT_THRESHOLD = 0.8
MAX_FUZZY_FORMS = 2
MAX_VERIFIED = 200

scan_lock = threading.Lock()
last_scan_at = 0.0

SYSTEM_MARKERS = ("\\windows\\", "\\program files", "\\programdata\\", "\\appdata\\", "\\$recycle.bin\\", "/usr/", "/lib/", "/library/", "/system/", "/proc/", "/sys/", "/private/", "/opt/homebrew", "/cores/", ".app/contents/", "/.trash/", "node_modules", "site-packages")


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
    """Запускає фонове оновлення індексу файлів."""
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
    """Оновлює індекс, якщо минув інтервал між перевірками."""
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
        control.raise_if_cancelled()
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
    for count, row in enumerate(rows):
        if count % 2000 == 0:
            control.raise_if_cancelled()
        matcher.set_seq1(row[2])
        if (matcher.real_quick_ratio() >= threshold
                and matcher.quick_ratio() >= threshold
                and matcher.ratio() >= threshold):
            found.append(row)
    return found


def ext_matches(entry, ext: str) -> bool:
    return entry[4] == 1 or entry[0].lower().endswith("." + ext.lower().lstrip("."))


def search(name: str, kind: str, ext: str = None, fuzzy_ok: bool = True) -> list:
    """Шукає файли або папки, за потреби фільтруючи за розширенням."""
    results = search_name(name, kind, fuzzy_ok)
    if ext and kind != "folder":
        results = [r for r in results if ext_matches(r, ext)]
    return results


def search_name(name: str, kind: str, fuzzy_ok: bool = True) -> list:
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

    if fuzzy_ok:
        found = verify(fuzzy(query, want_dir, FUZZY_THRESHOLD))
        if found:
            return found

    latin_forms = []
    for variant in english_names.name_variants(query) + transliterate_variants(query):
        if variant not in latin_forms:
            latin_forms.append(variant)

    for latin in latin_forms[:12]:
        exact = verify(file_db.query_entries("is_dir=? AND stem_norm=?", (want_dir, normalize(latin))))
        if exact:
            return exact

    if fuzzy_ok:
        for latin in latin_forms[:MAX_FUZZY_FORMS]:
            found = verify(fuzzy(latin, want_dir, TRANSLIT_THRESHOLD))
            if found:
                return found

    return []


SKEL_DIGRAPHS = (("ph", "f"), ("ck", "k"), ("sh", "s"), ("ch", "c"), ("th", "t"), ("ts", "s"), ("kh", "h"),
                 ("кс", "ks"), ("x", "ks"), ("dj", "j"))
SKEL_MAP = {
    "b": "b", "c": "k", "d": "d", "f": "f", "g": "g", "h": "h", "j": "j", "k": "k", "l": "l", "m": "m",
    "n": "n", "p": "p", "q": "k", "r": "r", "s": "s", "t": "t", "v": "v", "w": "v", "z": "s",
    "б": "b", "в": "v", "г": "g", "ґ": "g", "д": "d", "ж": "j", "з": "s", "к": "k", "л": "l", "м": "m",
    "н": "n", "п": "p", "р": "r", "с": "s", "т": "t", "ф": "f", "х": "h", "ц": "s", "ч": "c", "ш": "s", "щ": "s",
}


def skeleton(text: str) -> str:
    """Приголосний «скелет» слова, однаковий для кириличного і латинського написання."""
    text = normalize(text).replace(" ", "")
    for src, dst in SKEL_DIGRAPHS:
        text = text.replace(src, dst)
    out = []
    for ch in text:
        mapped = SKEL_MAP.get(ch)
        if mapped and (not out or out[-1] != mapped):
            out.append(mapped)
    return "".join(out)


def search_phonetic(names: list, kind: str) -> list:
    """Шукає файли та папки за звучанням назви."""
    keys = {skeleton(n) for n in names}
    keys = {k for k in keys if len(k) >= 3}
    if not keys:
        return []
    want_dir = 1 if kind == "folder" else 0
    rows = file_db.query_entries("is_dir=?", (want_dir,), limit=2000000)
    found = []
    for count, row in enumerate(rows):
        if count % 5000 == 0:
            control.raise_if_cancelled()
        if skeleton(row[2]) in keys:
            found.append(row)
    return verify(found)



PREFIX_FETCH = 2000


def prefix_bounds(prefix: str):
    """Повертає межі індексного пошуку за початком назви."""
    return prefix, prefix[:-1] + chr(ord(prefix[-1]) + 1)


def prefix_candidates(prefix: str) -> list:
    """Формує варіанти префікса для пошуку."""
    prefix = normalize(prefix)
    if not prefix:
        return []
    forms = [prefix]
    if english_names.has_cyrillic(prefix):
        if len(prefix) == 1:
            forms += english_names.letter_variants(prefix)[1:]
        else:
            forms += english_names.name_variants(prefix, limit=6)
            forms += transliterate_variants(prefix)
    result = []
    for form in forms:
        form = normalize(form)
        if form and form not in result:
            result.append(form)
    return result


def search_prefix(prefix: str, kind: str, ext: str = None) -> list:
    """Шукає файли або папки за початком назви."""
    forms = prefix_candidates(prefix)
    if not forms:
        return []
    want_dir = 1 if kind == "folder" else 0
    rows = []
    seen = set()
    for form in forms:
        control.raise_if_cancelled()
        low, high = prefix_bounds(form)
        for row in file_db.query_entries("is_dir=? AND stem_norm >= ? AND stem_norm < ?",
                                         (want_dir, low, high), limit=PREFIX_FETCH):
            if row[3] not in seen:
                seen.add(row[3])
                rows.append(row)
    if ext and kind != "folder":
        rows = [r for r in rows if ext_matches(r, ext)]
    return verify(rows)


def letter_of(entry) -> str:
    """Перша літера назви (нижній регістр) для фільтра за літерою."""
    stem = entry[2]
    for ch in stem:
        if ch.isalnum():
            return ch
    return ""


def filter_by_letter(results: list, letter: str) -> list:
    """Фільтрує результати за першою літерою назви."""
    letter = normalize(letter)[:1]
    if not letter:
        return list(results)
    allowed = set(english_names.letter_variants(letter))
    return [r for r in results if letter_of(r) in allowed]


def filter_by_prefix(results: list, prefix: str) -> list:
    forms = prefix_candidates(prefix)
    if not forms:
        return list(results)
    return [r for r in results if any(r[2].startswith(f) for f in forms)]
