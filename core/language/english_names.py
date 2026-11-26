import itertools
import re
from difflib import SequenceMatcher

DOT_WORDS = {"точка", "крапка", "dot", "point", "дот", "точку", "крапку", "."}

SPOKEN_EXT = {
    "py": ["пай", "пі вай", "пи вай", "пайтон", "пі-вай", "пив", "пі ай", "пі і"],
    "pyw": ["пі вай дабл ю"],
    "txt": ["тхт", "тіхт", "текст", "ті ікс ті", "ті ікс те", "ти икс ти", "тэхэтэ", "тексті"],
    "pdf": ["пдф", "пі ді еф", "пі ді ф", "пэ дэ эф", "пдеф"],
    "doc": ["док", "дос"],
    "docx": ["докс", "док ікс", "докх", "ді о сі ікс", "доксі"],
    "xls": ["ікс елес", "іксел"],
    "xlsx": ["ексель", "іксель", "ікс ел ес ікс", "ікселс", "ексельx", "ікселсх"],
    "ppt": ["ппт", "пі пі ті"],
    "pptx": ["пптх", "пі пі ті ікс", "пптикс"],
    "jpg": ["джпг", "джі пі джі", "джей пі джі", "джейпіджі", "жпг", "джейпег", "джпег", "джипег"],
    "jpeg": ["джейпег", "джпег"],
    "png": ["пнг", "пі ен джі", "пінджі", "пенг"],
    "gif": ["гіф", "джіф", "гиф"],
    "svg": ["свг", "ес ві джі", "есвіджі"],
    "mp3": ["мп3", "мп три", "ем пі три", "емпітрі", "мп-3", "мпз"],
    "mp4": ["мп4", "мп чотири", "ем пі чотири", "мп-4"],
    "wav": ["вав", "вейв"],
    "zip": ["зіп", "зип", "зіпп"],
    "rar": ["рар"],
    "7z": ["сім зет", "сім зед"],
    "exe": ["ексе", "еже", "іксе", "ікс е", "ехе", "еке"],
    "msi": ["мсі", "ем ес ай"],
    "bat": ["бат", "бет", "беш"],
    "js": ["джс", "жс", "джей ес", "джейес", "джаваскрипт"],
    "ts": ["тс", "ті ес", "тайпскрипт"],
    "html": ["хтмл", "аш ті ем ел", "хтм", "ейч ті ем ел", "хтмель"],
    "css": ["цсс", "сі ес ес", "ссс", "цс"],
    "json": ["джейсон", "джисон", "жейсон", "джсон", "джейсан"],
    "xml": ["хмл", "ікс ем ел", "ксмл"],
    "csv": ["сісв", "сі ес ві", "цсв", "ксв"],
    "md": ["мд", "ем ді", "маркдаун"],
    "cpp": ["цпп", "спп", "сі пі пі", "сіплюсплюс", "сі плюс плюс"],
    "c": ["сі", "це"],
    "h": ["аш", "ейч"],
    "java": ["джава", "джав"],
    "cs": ["сі шарп", "сішарп", "цс шарп"],
    "sql": ["ес кью ел", "сіквел", "скл", "ескюел", "секвел"],
    "db": ["дб", "ді бі"],
    "sqlite": ["есківайт", "скулайт", "сквайт"],
    "ini": ["іні", "ини"],
    "log": ["лог"],
    "cfg": ["сіфеджі", "конфіг", "цфг"],
    "yml": ["ямл", "ямель", "ямл"],
    "yaml": ["ямл"],
    "ipynb": ["айпінб", "айпайнб", "ай пі ен бі"],
    "iso": ["ісо", "айсо"],
    "apk": ["апк", "ей пі кей"],
    "rtf": ["ртф"],
    "odt": ["одт"],
    "psd": ["псд"],
    "avi": ["аві"],
    "mkv": ["мкв", "ем кей ві"],
    "mov": ["мов"],
    "webp": ["вебп", "вебпі"],
    "lnk": ["лнк", "ярлик"],
    "dll": ["длл", "ді ел ел"],
    "ps1": ["пс1", "пі ес ван"],
    "sh": ["ш", "ес аш"],
}
SPOKEN_LOOKUP = {}
for ext, forms in SPOKEN_EXT.items():
    for form in forms:
        SPOKEN_LOOKUP.setdefault(tuple(form.lower().replace("-", " ").split()), ext)

KNOWN_EXTS = set(SPOKEN_EXT) | {"jpg", "jpeg", "bin", "dat", "tmp", "gz", "tar", "7z", "toml", "rs", "go", "php", "rb", "kt", "swift", "vue", "jsx", "tsx", "lock", "env", "gitignore", "ico", "ttf", "otf", "woff", "heic", "mp2", "flac", "ogg", "m4a", "docm", "xlsm", "pptm"}
MAX_EXT_WORDS = 4

COMMON_WORDS = {
    "файл": "file", "файли": "files", "файлс": "files", "файлз": "files",
    "фолдер": "folder", "фолдери": "folders", "фолдерс": "folders",
    "тест": "test", "тесты": "tests", "тестс": "tests", "тести": "tests",
    "проджект": "project", "проджекти": "projects", "проект": "project",
    "ворд": "word", "ексель": "excel", "эксель": "excel", "іксель": "excel",
    "пайтон": "python", "пітон": "python", "пайтен": "python", "джава": "java",
    "скрипт": "script", "скриптс": "scripts", "скрипти": "scripts",
    "апп": "app", "ап": "app", "апп": "app", "гейм": "game", "геймс": "games",
    "майн": "main", "мейн": "main", "мейл": "mail", "імейл": "email",
    "дата": "data", "дейта": "data", "бекап": "backup", "бэкап": "backup",
    "дауншоад": "download", "даунлоад": "download", "даунлоадс": "downloads",
    "документс": "documents", "документ": "document", "дока": "docs",
    "пікчерс": "pictures", "фото": "photo", "відео": "video", "мюзік": "music",
    "десктоп": "desktop", "ворк": "work", "воркс": "works", "нотс": "notes",
    "нотатки": "notes", "ноутс": "notes", "рідмі": "readme", "ридми": "readme",
    "конфіг": "config", "конфиг": "config", "сетінгс": "settings", "сетингс": "settings",
    "модуль": "module", "модулс": "modules", "утілс": "utils", "ютілс": "utils",
    "лог": "log", "логс": "logs", "логи": "logs", "тулс": "tools", "тул": "tool",
    "джанго": "django", "фласк": "flask", "флеск": "flask", "реакт": "react",
    "гітхаб": "github", "гітхаб": "github", "гіт": "git", "дискорд": "discord",
    "телеграм": "telegram", "стім": "steam", "хром": "chrome", "кром": "chrome",
    "візуал": "visual", "студіо": "studio", "код": "code", "коуд": "code",
    "мій": "my", "мой": "my", "май": "my", "нью": "new", "олд": "old", "фінал": "final", "файнл": "final",
    "міні": "mini", "макс": "max", "про": "pro", "лайт": "lite", "літ": "lite",
    "бот": "bot", "ботс": "bots", "сервер": "server", "клієнт": "client",
    "клієнт": "client", "юзер": "user", "юзерс": "users", "адмін": "admin",
    "базе": "base", "бейс": "base", "бейз": "base", "індекс": "index", "індекс": "index",
}

EN_A = [
    ("тч", "tch"), ("дж", "j"), ("щ", "sh"), ("ш", "sh"), ("ч", "ch"), ("ж", "zh"),
    ("кс", "x"), ("ай", "ai"), ("ей", "ey"), ("ій", "iy"), ("ой", "oy"), ("ау", "ou"), ("оу", "ow"),
    ("ю", "u"), ("я", "ya"), ("є", "ye"), ("ї", "yi"), ("ц", "ts"), ("х", "h"),
    ("а", "a"), ("б", "b"), ("в", "v"), ("г", "g"), ("ґ", "g"), ("д", "d"), ("е", "e"),
    ("з", "z"), ("и", "i"), ("і", "i"), ("й", "y"), ("к", "k"), ("л", "l"), ("м", "m"),
    ("н", "n"), ("о", "o"), ("п", "p"), ("р", "r"), ("с", "s"), ("т", "t"), ("у", "u"),
    ("ф", "f"), ("ь", ""), ("ъ", ""), ("ы", "y"), ("э", "e"), ("'", ""), ("’", ""),
]
EN_B = [
    ("тч", "tch"), ("дж", "j"), ("щ", "sh"), ("ш", "sh"), ("ч", "ch"), ("ж", "j"),
    ("кс", "x"), ("ай", "i"), ("ей", "a"), ("ій", "y"), ("ой", "oi"), ("ау", "ow"), ("оу", "o"),
    ("ю", "u"), ("я", "ia"), ("є", "e"), ("ї", "i"), ("ц", "c"), ("х", "x"),
    ("а", "a"), ("б", "b"), ("в", "w"), ("г", "h"), ("ґ", "g"), ("д", "d"), ("е", "e"),
    ("з", "s"), ("и", "y"), ("і", "i"), ("й", "j"), ("к", "c"), ("л", "l"), ("м", "m"),
    ("н", "n"), ("о", "o"), ("п", "p"), ("р", "r"), ("с", "s"), ("т", "t"), ("у", "u"),
    ("ф", "f"), ("ь", ""), ("ъ", ""), ("ы", "i"), ("э", "e"), ("'", ""), ("’", ""),
]
EN_C = [("ай", "ie")] + EN_A

LETTER_EQUIV = {
    "а": "a", "б": "b", "в": "vw", "г": "gh", "ґ": "g", "д": "d", "е": "e", "є": "ey", "ж": "jz",
    "з": "z", "и": "iy", "і": "i", "ї": "y", "й": "jy", "к": "kcq", "л": "l", "м": "m", "н": "n",
    "о": "o", "п": "p", "р": "r", "с": "sc", "т": "t", "у": "u", "ф": "f", "х": "hx", "ц": "c",
    "ч": "c", "ш": "s", "щ": "s", "ю": "uy", "я": "y",
}

CYR_RE = re.compile(r"[а-яіїєґё]", re.I)
LAT_RE = re.compile(r"[a-z]", re.I)


def has_cyrillic(text: str) -> bool:
    return bool(CYR_RE.search(text))


def has_latin(text: str) -> bool:
    return bool(LAT_RE.search(text))


def apply_table(word: str, table: list) -> str:
    out, i = [], 0
    word = word.lower()
    while i < len(word):
        for src, dst in table:
            if word.startswith(src, i):
                out.append(dst)
                i += len(src)
                break
        else:
            out.append(word[i])
            i += 1
    return "".join(out)


def latin_variants(word: str, limit: int = 4) -> list:
    """Формує латинські варіанти кириличного слова."""
    word = word.lower().strip()
    if not word:
        return []
    if not has_cyrillic(word):
        return [word]
    result = []
    if word in COMMON_WORDS:
        result.append(COMMON_WORDS[word])
    for table in (EN_C, EN_A, EN_B):
        value = apply_table(word, table)
        if value and value not in result:
            result.append(value)
    if word.endswith("с") and len(word) > 3 and word[:-1] in COMMON_WORDS:
        plural = COMMON_WORDS[word[:-1]] + "s"
        if plural not in result:
            result.insert(0, plural)
    return result[:limit]


def name_variants(name: str, limit: int = 12) -> list:
    """Створює латинські варіанти назви з кириличними словами."""
    words = name.lower().split()
    if not words or not any(has_cyrillic(w) for w in words):
        return []
    options = []
    for word in words:
        if has_cyrillic(word):
            options.append(latin_variants(word, 3))
        else:
            options.append([word])
    result = []
    for combo in itertools.islice(itertools.product(*options), 60):
        text = " ".join(combo)
        if text not in result:
            result.append(text)
        if len(result) >= limit:
            break
    return result


def letter_variants(letter: str) -> list:
    """Літера (кирилична або латинська) → усі літери, на які може починатися назва."""
    letter = letter.lower().strip()
    if not letter:
        return []
    if letter in LETTER_EQUIV:
        return [letter] + list(LETTER_EQUIV[letter])
    return [letter[0]]



def clean_token(token: str) -> str:
    return token.strip(",.!?;:").lower()


def lookup_ext(tokens: list, start: int):
    """Знаходить розширення файлу в послідовності слів."""
    first = clean_token(tokens[start])
    if re.fullmatch(r"[a-z0-9]{1,6}", first) and (first in KNOWN_EXTS or len(first) <= 4):
        return first, 1
    for size in range(min(MAX_EXT_WORDS, len(tokens) - start), 0, -1):
        key = tuple(clean_token(t).replace("-", " ") for t in tokens[start:start + size])
        key = tuple(" ".join(key).split())
        if key in SPOKEN_LOOKUP:
            return SPOKEN_LOOKUP[key], size
    word = first
    if len(word) >= 3 and has_cyrillic(word):
        best, best_ratio = None, 0.0
        for key, ext in SPOKEN_LOOKUP.items():
            if len(key) != 1:
                continue
            ratio = SequenceMatcher(None, word, key[0]).ratio()
            if ratio > best_ratio:
                best, best_ratio = ext, ratio
        if best and best_ratio >= 0.85:
            return best, 1
    return None


def merge_file_extensions(text: str) -> str:
    """Об'єднує усну назву розширення з назвою файлу."""
    if not text:
        return text
    tokens = text.split()
    out = []
    i = 0
    while i < len(tokens):
        word = clean_token(tokens[i]) or tokens[i]
        if word in DOT_WORDS and out and i + 1 < len(tokens):
            found = lookup_ext(tokens, i + 1)
            prev = out[-1]
            if found and prev.strip(",.!?;:") and not prev.endswith("."):
                ext, size = found
                out[-1] = prev.rstrip(",;:") + "." + ext
                i += 1 + size
                continue
        out.append(tokens[i])
        i += 1
    return " ".join(out)


def split_extension(token: str):
    """Відокремлює від назви відоме розширення файлу."""
    token = token.strip(",;:!?")
    if "." not in token.strip("."):
        return token, None
    stem, _, ext = token.rpartition(".")
    ext = ext.lower()
    if stem and re.fullmatch(r"[a-z0-9]{1,8}", ext) and (ext in KNOWN_EXTS or (len(ext) <= 4 and re.search(r"[a-z]", ext))):
        return stem, ext
    return token, None


def split_name_and_ext(name: str):
    """'мій files.py' → ('мій files', 'py'). Розширення беремо лише з останнього слова."""
    words = name.split()
    if not words:
        return "", None
    stem, ext = split_extension(words[-1])
    if ext is None:
        return name, None
    words[-1] = stem
    return " ".join(w for w in words if w), ext
