from core.language.english_names import merge_file_extensions
from core.voice.punctuation import apply_voice_punctuation

STOP_WORDS = {"стоп", "стій", "стій-стій", "зупинись", "зупиніться", "зупини", "зупинити", "припини", "досить", "stop", "стоп-стоп"}
STOP_MAX_WORDS = 4


def postprocess(text: str) -> str:
    """Обробляє розширення файлів і голосову пунктуацію."""
    return apply_voice_punctuation(merge_file_extensions(text))


def is_stop_phrase(text: str) -> bool:
    """Коротка фраза зі словом «стоп» (також «зупини команду»)."""
    from core.language.fuzzy_match import similarity
    words = [w.strip(",.!?;:").lower() for w in (text or "").split()]
    words = [w for w in words if w]
    if not words or len(words) > STOP_MAX_WORDS:
        return False
    return any(w in STOP_WORDS or any(similarity(w, s) >= 0.86 for s in STOP_WORDS) for w in words)
