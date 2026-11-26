from core.dialog.answer_classify import is_cancel, normalize_words
from core.dialog.clarify import FILLER_WORDS, is_refusal
from core.files import file_index
from core.files.file_actions import open_path, reveal_in_folder
from core.language.english_names import merge_file_extensions, split_name_and_ext
from core.language.fuzzy_match import POLITE_WORDS, similarity
from core.voice.spelling import LETTER_NAMES, parse_number
from core.voice.voice_engine import speak_async
from core.voice.voice_input import get_voice_input, get_voice_variants

WORD_THRESHOLD = 0.85
MAX_OPTIONS = 10
CHOICE_ATTEMPTS = 3

FOLDER_WORDS = ["попку", "попка", "паку", "пабку", "папка", "папку", "папки", "папці", "тека", "теку", "теки", "директорія", "директорію", "каталог"]
FILE_WORDS = ["файл", "файли", "файлу", "файла"]
FIND_VERBS = ["знайди", "знайти", "знайдіть", "зайди", "зайти", "найди", "шукай", "пошукай", "покажи", "покажіть"]
EXTRA_FILLERS = {"що", "які", "яка", "який", "котрі", "де", "в", "на", "у", "з", "мені", "пк", "компі", "компʼютері", "комп'ютері", "комп'ютер", "будь", "ласка"}

LETTER_MARKERS = ["букву", "літеру", "літера", "літери", "буква", "букви", "буквы"]
PREFIX_MARKERS = ["починається", "починаються", "починаючи", "початку", "начинается", "начинаются"]
MARKER_PREPOSITIONS = {"на", "з", "із", "від", "с", "со", "по"}
RESET_WORDS = {"всі", "усі", "все", "скинь", "скинути", "спочатку", "reset"}
NEXT_WORDS = {"далі", "дальше", "ще", "наступні", "наступна", "next"}
NAME_TO_LETTER = {name: letter for letter, name in LETTER_NAMES.items() if len(letter) == 1 and letter.isalpha()}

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


def latin_service_word(word: str, kind: str = None) -> bool:
    """Перевіряє, чи є слово розпізнаним латинським службовим словом."""
    from core.language.english_names import has_cyrillic
    if has_cyrillic(word) or not word.isascii():
        return False
    pool = list(LATIN_VERBS) + (LATIN_FOLDER_WORDS if kind != "file" else []) + (LATIN_FILE_WORDS if kind != "folder" else [])
    return word in pool or any(similarity(word, k) >= 0.8 for k in pool)


def strip_tokens(words: list, open_verbs: list, kind: str = None) -> str:
    """Видаляє службові слова команди та повертає назву."""
    kind_words = FOLDER_WORDS if kind == "folder" else FILE_WORDS if kind == "file" else FOLDER_WORDS + FILE_WORDS
    verbs = [v.lower().split()[0] for v in open_verbs] + FIND_VERBS
    stop = verbs + kind_words

    start = next((i for i, w in enumerate(words) if close_to(w, kind_words) or latin_service_word(w, kind) and w not in verbs), None)
    if start is None:
        start = next((i for i, w in enumerate(words) if close_to(w, verbs)), None)
    if start is not None:
        words = words[start + 1:]
    skip = set(FILLER_WORDS) | EXTRA_FILLERS | POLITE_WORDS
    rest, first_service = [], None
    for w in words:
        if not w or w in skip:
            continue
        if close_to(w, stop) or latin_service_word(w, kind):
            if first_service is None:
                first_service = len(rest)
            continue
        rest.append(w)
    if first_service and len(rest) > first_service:
        rest = rest[first_service:]
    return " ".join(rest).strip()


def extract_name(text: str, open_verbs: list, kind: str = None) -> str:
    return strip_tokens(normalize_words(merge_file_extensions(text)), open_verbs, kind)


def letter_from_token(token: str):
    """Одна літера з голосу: «п», «пе», «a» → літера, інакше None."""
    token = token.strip(",.!?;:").lower()
    if len(token) == 1 and token.isalpha():
        return token
    return NAME_TO_LETTER.get(token)


def find_marker(words: list, markers: list):
    for index, word in enumerate(words):
        if close_to(word, markers):
            return index
    return None


def parse_filter_words(words: list):
    """Визначає фільтр за літерою або початком назви."""
    words = [w for w in words if w]
    while len(words) > 1 and words[0] in MARKER_PREPOSITIONS:
        words = words[1:]
    if not words:
        return None
    if len(words) == 1:
        letter = letter_from_token(words[0])
        if letter:
            return "letter", letter
    return "prefix", " ".join(words)


def split_filter(words: list):
    """Відокремлює від команди фразу-фільтр. Повертає (слова команди, фільтр або None)."""
    for markers in (LETTER_MARKERS, PREFIX_MARKERS):
        index = find_marker(words, markers)
        if index is not None:
            parsed = parse_filter_words(words[index + 1:])
            if parsed:
                head = words[:index]
                if head and head[-1] in MARKER_PREPOSITIONS:
                    head = head[:-1]
                return head, parsed
    return words, None


def parse_file_command(texts: list, open_verbs: list, english: list = None):
    """Розбирає команду пошуку або відкриття файлів і папок."""
    primary = normalize_words(texts[0]) if texts else []
    kind = detect_kind(primary)
    verb = detect_verb(primary, open_verbs)

    if not kind or not verb:
        return None

    names, exts, flt = [], {}, None
    for text in texts:
        words, found = split_filter(normalize_words(merge_file_extensions(text)))
        flt = flt or found
        name = strip_tokens(words, open_verbs, kind)
        ext = None
        if name and kind == "file":
            name, ext = split_name_and_ext(name)
        if name and name not in names:
            names.append(name)
            if ext:
                exts[name] = ext
        elif name and ext and name not in exts:
            exts[name] = ext

    if english and not flt:
        front = []
        from core.files.file_index import transliterate_variants
        uk_latin = [v for n in names for v in transliterate_variants(n)]
        for name in english_name_candidates(english, kind):
            if any(similarity(name, v) >= 0.6 for v in uk_latin):
                continue
            ext = None
            if kind == "file":
                name, ext = split_name_and_ext(name)
            if name and name not in front:
                front.append(name)
                if ext:
                    exts[name] = ext
        names = front + [n for n in names if n not in front]

    return {"kind": kind, "verb": verb, "names": names, "exts": exts, "filter": flt}


LATIN_KIND_WORDS = ["papku", "papka", "pavku", "pabku", "paku", "popku", "teku", "teka", "folder", "folders",
                    "file", "files", "fail", "fayl", "fayly", "faily", "directory"]
LATIN_FOLDER_WORDS = ["papku", "papka", "pavku", "pabku", "paku", "popku", "teku", "teka", "folder", "folders", "directory"]
LATIN_FILE_WORDS = ["file", "files", "fail", "fayl", "fayly", "faily"]
LATIN_VERBS = ["vidkryi", "vidkrii", "vidkry", "vidkrij", "open", "zapusty", "zapusti", "znaidy", "znaydi", "find", "show"]
LATIN_NOISE = {"the", "a", "to", "please", "my", "in", "on"}


def english_name_candidates(variants: list, kind: str) -> list:
    """Витягує назву з англомовного розпізнавання."""
    from core.language.english_names import merge_file_extensions
    result = []
    for text in variants[:3]:
        words = [w for w in merge_file_extensions(text).split() if w.strip(",.!?")]
        words = [w.strip(",.!?").lower() for w in words]
        marker = None
        own_words = LATIN_FOLDER_WORDS if kind == "folder" else LATIN_FILE_WORDS
        for index, word in enumerate(words):
            if any(similarity(word, k) >= 0.62 for k in own_words):
                marker = index
        if marker is None:
            continue
        tail = words[marker + 1:]
        own_kind = LATIN_FOLDER_WORDS if kind == "folder" else LATIN_FILE_WORDS
        tail = [w for w in tail if w not in own_kind and not any(similarity(w, k) >= 0.8 for k in own_kind)]
        tail = [w for w in tail if w not in LATIN_NOISE and not any(similarity(w, v) >= 0.7 for v in LATIN_VERBS)]
        name = " ".join(tail).strip()
        if len(name) >= 2 and not name.isdigit() and name not in result:
            result.append(name)
    return result


def parent_label(path: str) -> str:
    import os
    parent = os.path.dirname(path)
    return os.path.basename(parent) or parent


def build_label(entry, kind: str, results: list) -> str:
    """Формує підпис результату пошуку."""
    import os
    name, _, _, path, is_dir, _ = entry
    shown = name
    if not is_dir:
        stem = os.path.splitext(name)[0]
        same = [r for r in results if not r[4] and os.path.splitext(r[0])[0] == stem
                and os.path.dirname(r[3]) == os.path.dirname(path)]
        shown = name if len(same) > 1 else stem
    return f"знайшла {KIND_TITLES[kind]['found']} {shown} в папці {parent_label(path)}"


def describe_filter(flt) -> str:
    if not flt:
        return ""
    kind, value = flt
    return f"на літеру «{value}»" if kind == "letter" else f"на «{value}»"


def parse_filter_answer(answer: str):
    """Визначає дію за відповіддю під час вибору зі списку."""
    words = [w for w in normalize_words(answer) if w]
    if not words:
        return None
    if any(w in RESET_WORDS for w in words) and len(words) <= 3:
        return "reset", None
    if any(w in NEXT_WORDS for w in words) and len(words) <= 2:
        return "next", None
    _, found = split_filter(words)
    if found:
        return found
    if len(words) == 1:
        letter = letter_from_token(words[0])
        if letter:
            return "letter", letter
    return None


def apply_filter(results: list, flt):
    kind, value = flt
    if kind == "letter":
        return file_index.filter_by_letter(results, value)
    return file_index.filter_by_prefix(results, value)


def print_options(cmd, shown: list, total: int, offset: int, kind: str, note: str = ""):
    if note:
        cmd.stdout.write(note)
    for i, entry in enumerate(shown, start=1):
        cmd.stdout.write(f"{i} - '{build_label(entry, kind, shown)}'  [{entry[3]}]")
    rest = total - offset - len(shown)
    if rest > 0:
        cmd.stdout.write(f"... і ще {rest}")


def choose_result(cmd, results: list, kind: str, source, recognizer):
    """Показує результати та запитує вибір користувача."""
    current = list(results)
    offset = 0
    flt = None

    def page():
        return current[offset:offset + MAX_OPTIONS]

    print_options(cmd, page(), len(current), offset, kind)
    speak_async("Знайшла кілька збігів, вони в консолі. Назвіть номер")

    failures = 0
    while failures < CHOICE_ATTEMPTS:
        answer = get_voice_input(source, recognizer, stdout=cmd.stdout)

        if answer is None:
            failures += 1
            speak_async("Назвіть номер")
            continue

        if is_cancel(answer, cmd.default_commands):
            speak_async("Гаразд")
            return None

        shown = page()
        position = parse_number(answer)
        if position and 1 <= position <= len(shown):
            return shown[position - 1]

        action = parse_filter_answer(answer)
        if action:
            what, value = action
            if what == "reset":
                current, offset, flt = list(results), 0, None
                print_options(cmd, page(), len(current), offset, kind, "Фільтр скинуто")
            elif what == "next":
                if offset + MAX_OPTIONS >= len(current):
                    speak_async("Це всі результати")
                    continue
                offset += MAX_OPTIONS
                print_options(cmd, page(), len(current), offset, kind, f"Показую {offset + 1}-{offset + len(page())}")
            else:
                narrowed = apply_filter(current, (what, value))
                if not narrowed:
                    speak_async("Нічого не починається на цю літеру" if what == "letter" else "Таких назв немає")
                    continue
                current, offset, flt = narrowed, 0, (what, value)
                if len(current) == 1:
                    return current[0]
                print_options(cmd, page(), len(current), offset, kind,
                              f"Фільтр {describe_filter(flt)}: знайдено {len(current)}")
                speak_async(f"Лишилось {len(current)}. Назвіть номер")
            continue

        failures += 1
        speak_async(f"Назвіть номер від 1 до {len(shown)}")

    speak_async("Я вас не чую, спробуйте ще раз")
    return None


def ask_name(cmd, kind: str, verb: str, source, recognizer):
    """Якщо назву не почули - питаємо окремо. Повертає (назви, {назва: розширення})."""
    open_verbs = cmd.default_commands["open"]

    for _ in range(2):
        action = "знайти" if verb == "find" else "відкрити"
        question = f"{'Яку папку' if kind == 'folder' else 'Який файл'} {action}?"
        speak_async(question)
        variants = get_voice_variants(source, recognizer, stdout=cmd.stdout)

        if not variants:
            continue

        if is_refusal(variants[0], cmd.default_commands):
            speak_async("Гаразд")
            return [], {}

        names, exts = [], {}
        english = english_name_candidates(getattr(cmd, "english_variants", []) or [], kind)
        for text in english + variants:
            name = extract_name(text, open_verbs, kind)
            ext = None
            if name and kind == "file":
                name, ext = split_name_and_ext(name)
            if name and name not in names:
                names.append(name)
            if name and ext:
                exts.setdefault(name, ext)

        if names:
            return names, exts

    speak_async("Не почула назву. Скажіть команду ще раз")
    return [], {}


def search_names(names: list, kind: str, exts: dict = None, flt=None) -> list:
    """Шукає відповідні файли чи папки за варіантами назви."""
    exts = exts or {}

    def keep(results, name=None):
        ext = exts.get(name) if name else next(iter(exts.values()), None)
        if ext and kind != "folder":
            results = [r for r in results if file_index.ext_matches(r, ext)]
        return apply_filter(results, flt) if flt else results

    for name in names:
        results = keep(file_index.search(name, kind, exts.get(name), fuzzy_ok=False), name)
        if results:
            return results

    results = keep(file_index.search_phonetic(names, kind))
    if results:
        return results

    from core.language.english_names import has_cyrillic
    for name in sorted(names, key=lambda n: not has_cyrillic(n)):
        results = keep(file_index.search(name, kind, exts.get(name)), name)
        if results:
            return results
    return []


def search_by_prefix(kind: str, flt, exts: dict) -> list:
    ext = next(iter(exts.values()), None)
    return file_index.search_prefix(flt[1], kind, ext)


def handle_file_command(cmd, command_text: str, source, recognizer) -> bool:
    """Повертає True, якщо команда була про файли/папки і її оброблено."""
    texts = [command_text] + [item.get("transcript", "") for item in getattr(cmd, "text_variants", [])]
    parsed = parse_file_command(texts, cmd.default_commands["open"], getattr(cmd, "english_variants", []))

    if not parsed:
        return False

    kind, verb, names = parsed["kind"], parsed["verb"], parsed["names"]
    exts, flt = parsed["exts"], parsed["filter"]

    if not names and not flt:
        names, exts = ask_name(cmd, kind, verb, source, recognizer)
        if not names:
            return True

    def run_search():
        if names:
            return search_names(names, kind, exts, flt)
        return search_by_prefix(kind, flt, exts)

    if names:
        shown_ext = f".{next(iter(exts.values()))}" if exts else ""
        cmd.stdout.write(f"Шукаю {KIND_TITLES[kind]['acc']}: {names[0]}{shown_ext}"
                         + (f" ({describe_filter(flt)})" if flt else ""))
    else:
        cmd.stdout.write(f"Шукаю {KIND_TITLES[kind]['acc'] if kind == 'folder' else 'файли'} {describe_filter(flt)}")

    results = run_search()

    if not results and file_index.force_rescan():
        speak_async("Не знайшла. Оновлюю список файлів")
        results = run_search()

    if not results:
        label = names[0] + (f".{exts[names[0]]}" if names and names[0] in exts else "") if names else describe_filter(flt)
        speak_async(f"Я не знайшла {KIND_TITLES[kind]['acc']}", display=f"Я не знайшла {KIND_TITLES[kind]['acc']} {label}")
        return True

    entry = results[0] if len(results) == 1 else choose_result(cmd, results, kind, source, recognizer)
    if not entry:
        return True

    name, _, _, path, is_dir, _ = entry

    try:
        if kind == "folder":
            speak_async("Відкриваю папку", display=f"Відкриваю папку {name}")
            open_path(path)
        elif verb == "open":
            speak_async("Запускаю файл", display=f"Запускаю файл {name}")
            open_path(path)
        else:
            speak_async("Знайшла файл, відкриваю папку", display=f"Знайшла файл {name}, відкриваю папку")
            reveal_in_folder(path)
    except Exception as err:
        cmd.stdout.write(cmd.style.ERROR(f"Помилка відкриття {path}: {err}"))
        speak_async("Не вдалося відкрити")

    return True
