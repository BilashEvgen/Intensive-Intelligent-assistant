"""Голосові команди для роботи з файлами та папками."""
from core.dialog.answer_classify import is_cancel, normalize_words
from core.dialog.clarify import FILLER_WORDS, is_refusal
from core.files import file_index
from core.files.file_actions import open_path, reveal_in_folder
from core.language.fuzzy_match import similarity
from core.voice.spelling import parse_number
from core.voice.voice_engine import speak_async
from core.voice.voice_input import get_voice_input, get_voice_variants

WORD_THRESHOLD = 0.85
MAX_OPTIONS = 10
CHOICE_ATTEMPTS = 3

FOLDER_WORDS = ["папка", "папку", "папки", "папці", "тека", "теку", "теки", "директорія", "директорію", "каталог"]
FILE_WORDS = ["файл", "файли", "файлу", "файла"]
FIND_VERBS = ["знайди", "знайти", "знайдіть", "найди", "шукай", "пошукай", "покажи", "покажіть"]
EXTRA_FILLERS = {"в", "на", "у", "з", "мені", "пк", "компі", "компʼютері", "комп'ютері", "комп'ютер", "будь", "ласка"}

KIND_TITLES = {
    "folder": {"acc": "папку", "ask": "Яку папку?", "found": "папку"},
    "file": {"acc": "файл", "ask": "Який файл?", "found": "файл"},
}


def close_to(word: str, options: list) -> bool:
    return any(word == opt or similarity(word, opt) >= WORD_THRESHOLD for opt in options)


def detect_kind(words: list):
    """Повертає 'folder' / 'file' за першим словом-типом у фразі."""
    for word in words:
        if close_to(word, FOLDER_WORDS):
            return "folder"
        if close_to(word, FILE_WORDS):
            return "file"
    return None


def detect_verb(words: list, open_verbs: list):
    """'open' (відкрий, запусти) має пріоритет над 'find' (знайди, покажи)."""
    open_words = [v.lower().split()[0] for v in open_verbs]
    if any(close_to(w, open_words) for w in words):
        return "open"
    if any(close_to(w, FIND_VERBS) for w in words):
        return "find"
    return None


def extract_name(text: str, open_verbs: list) -> str:
    """Прибирає дієслова, слова 'папка'/'файл' і службові слова - лишається назва."""
    stop = [v.lower().split()[0] for v in open_verbs] + FIND_VERBS + FOLDER_WORDS + FILE_WORDS
    skip = set(FILLER_WORDS) | EXTRA_FILLERS
    rest = [w for w in normalize_words(text) if w and w not in skip and not close_to(w, stop)]
    return " ".join(rest).strip()


def parse_file_command(texts: list, open_verbs: list):
    """Розбирає команду. Повертає dict(kind, verb, names) або None, якщо це не команда про файли/папки."""
    primary = normalize_words(texts[0]) if texts else []
    kind = detect_kind(primary)
    verb = detect_verb(primary, open_verbs)

    if not kind or not verb:
        return None

    names = []
    for text in texts:
        name = extract_name(text, open_verbs)
        if name and name not in names:
            names.append(name)

    return {"kind": kind, "verb": verb, "names": names}


def parent_label(path: str) -> str:
    import os
    parent = os.path.dirname(path)
    return os.path.basename(parent) or parent


def build_label(entry, kind: str, results: list) -> str:
    """'знайшла файл app в папці rule' (розширення додаємо, лише якщо в одній папці є однакові назви)."""
    import os
    name, _, _, path, is_dir, _ = entry
    shown = name
    if not is_dir:
        stem = os.path.splitext(name)[0]
        same = [r for r in results if not r[4] and os.path.splitext(r[0])[0] == stem
                and os.path.dirname(r[3]) == os.path.dirname(path)]
        shown = name if len(same) > 1 else stem
    return f"знайшла {KIND_TITLES[kind]['found']} {shown} в папці {parent_label(path)}"


def choose_result(cmd, results: list, kind: str, source, recognizer):
    """Показує нумерований список у консолі та питає номер голосом. Повертає запис або None."""
    shown = results[:MAX_OPTIONS]

    for i, entry in enumerate(shown, start=1):
        cmd.stdout.write(f"{i} - '{build_label(entry, kind, shown)}'  [{entry[3]}]")

    if len(results) > MAX_OPTIONS:
        cmd.stdout.write(f"... і ще {len(results) - MAX_OPTIONS}, показано перші {MAX_OPTIONS}")

    speak_async("Знайшла кілька збігів, вони в консолі. Назвіть номер")

    for _ in range(CHOICE_ATTEMPTS):
        answer = get_voice_input(source, recognizer, stdout=cmd.stdout)

        if answer is None:
            speak_async("Назвіть номер")
            continue

        if is_cancel(answer, cmd.default_commands):
            speak_async("Гаразд")
            return None

        position = parse_number(answer)
        if position and 1 <= position <= len(shown):
            return shown[position - 1]

        speak_async(f"Назвіть номер від 1 до {len(shown)}")

    speak_async("Я вас не чую, спробуйте ще раз")
    return None


def ask_name(cmd, kind: str, verb: str, source, recognizer) -> list:
    """Якщо назву не почули - питаємо окремо."""
    open_verbs = cmd.default_commands["open"]

    for _ in range(2):
        speak_async(KIND_TITLES[kind]["ask"])
        variants = get_voice_variants(source, recognizer, stdout=cmd.stdout)

        if not variants:
            continue

        if is_refusal(variants[0], cmd.default_commands):
            speak_async("Гаразд")
            return []

        names = []
        for text in variants:
            name = extract_name(text, open_verbs)
            if name and name not in names:
                names.append(name)

        if names:
            return names

    speak_async("Не почула назву. Скажіть команду ще раз")
    return []


def search_names(names: list, kind: str) -> list:
    for name in names:
        results = file_index.search(name, kind)
        if results:
            return results
    return []


def handle_file_command(cmd, command_text: str, source, recognizer) -> bool:
    """Повертає True, якщо команда була про файли/папки і її оброблено."""
    texts = [command_text] + [item.get("transcript", "") for item in getattr(cmd, "text_variants", [])]
    parsed = parse_file_command(texts, cmd.default_commands["open"])

    if not parsed:
        return False

    kind, verb, names = parsed["kind"], parsed["verb"], parsed["names"]

    if not names:
        names = ask_name(cmd, kind, verb, source, recognizer)
        if not names:
            return True

    cmd.stdout.write(f"Шукаю {KIND_TITLES[kind]['acc']}: {', '.join(names)}")
    results = search_names(names, kind)

    if not results and file_index.force_rescan():
        speak_async("Не знайшла. Оновлюю список файлів")
        results = search_names(names, kind)

    if not results:
        speak_async(f"Я не знайшла {KIND_TITLES[kind]['acc']} {names[0]}")
        return True

    entry = results[0] if len(results) == 1 else choose_result(cmd, results, kind, source, recognizer)
    if not entry:
        return True

    name, _, _, path, is_dir, _ = entry

    try:
        if kind == "folder":
            speak_async(f"Відкриваю папку {name}")
            open_path(path)
        elif verb == "open":
            speak_async(f"Запускаю файл {name}")
            open_path(path)
        else:
            speak_async(f"Знайшла файл {name}, відкриваю папку")
            reveal_in_folder(path)
    except Exception as err:
        cmd.stdout.write(cmd.style.ERROR(f"Помилка відкриття {path}: {err}"))
        speak_async("Не вдалося відкрити")

    return True
