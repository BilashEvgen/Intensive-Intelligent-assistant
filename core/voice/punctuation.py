import re

PHRASES = [
    (("крапка", "з", "комою"), ";", "close"),
    (("точка", "с", "запятой"), ";", "close"),
    (("точка", "з", "комою"), ";", "close"),
    (("знак", "питання"), "?", "close"),
    (("питальний", "знак"), "?", "close"),
    (("вопросительный", "знак"), "?", "close"),
    (("вопросительный",), "?", "close"),
    (("знак", "оклику"), "!", "close"),
    (("окличний", "знак"), "!", "close"),
    (("восклицательный", "знак"), "!", "close"),
    (("восклицательный",), "!", "close"),
    (("три", "крапки"), "…", "close"),
    (("трикрапка",), "…", "close"),
    (("многоточие",), "…", "close"),
    (("багатокрапка",), "…", "close"),
    (("відкрити", "дужку"), "(", "open"),
    (("відкрита", "дужка"), "(", "open"),
    (("открыть", "скобку"), "(", "open"),
    (("закрити", "дужку"), ")", "close"),
    (("закрита", "дужка"), ")", "close"),
    (("закрыть", "скобку"), ")", "close"),
    (("відкрити", "лапки"), "«", "open"),
    (("открыть", "кавычки"), "«", "open"),
    (("закрити", "лапки"), "»", "close"),
    (("закрыть", "кавычки"), "»", "close"),
    (("двокрапка",), ":", "close"),
    (("двоеточие",), ":", "close"),
    (("тире",), "—", "mid"),
    (("крапка",), ".", "close"),
    (("точка",), ".", "close"),
    (("кома",), ",", "close"),
    (("коми",), ",", "close"),
    (("запятая",), ",", "close"),
    (("запятую",), ",", "close"),
    (("оклик",), "!", "close"),
]
TAIL_ONLY = {
    ("питання",): "?",
    ("вопрос",): "?",
}

MAX_PHRASE = max(len(p[0]) for p in PHRASES)
WORD_RE = re.compile(r"\S+")


def clean(token: str) -> str:
    return token.strip(",.!?;:").lower()


def match_at(tokens: list, i: int, last_allowed: bool):
    """Повертає (довжина фрази, символ, вид) для токенів з позиції i або None."""
    for size in range(min(MAX_PHRASE, len(tokens) - i), 0, -1):
        chunk = tuple(clean(t) for t in tokens[i:i + size])
        for words, mark, kind in PHRASES:
            if chunk == words:
                return size, mark, kind
        if i + size == len(tokens) and chunk in TAIL_ONLY:
            return size, TAIL_ONLY[chunk], "close"
    return None


def join(pieces: list) -> str:
    """pieces: список (текст, вид) → рядок із правильними пробілами."""
    out = ""
    glue_next = False
    for text, kind in pieces:
        if kind == "close":
            out = out.rstrip() + text + " "
            glue_next = False
        elif kind == "open":
            out += text
            glue_next = True
        elif kind == "mid":
            out = out.rstrip() + " " + text + " "
            glue_next = False
        else:
            out += text + " "
            glue_next = False
    return out.strip()


def apply_voice_punctuation(text: str) -> str:
    """«привіт кома як справи знак питання» → «привіт, як справи?»"""
    if not text:
        return text
    tokens = WORD_RE.findall(text)
    pieces = []
    i = 0
    changed = False
    while i < len(tokens):
        found = match_at(tokens, i, True)
        if found:
            size, mark, kind = found
            pieces.append((mark, kind))
            i += size
            changed = True
        else:
            pieces.append((tokens[i], "word"))
            i += 1
    return join(pieces) if changed else text
