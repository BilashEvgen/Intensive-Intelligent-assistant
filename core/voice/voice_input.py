import time

ENERGY_THRESHOLD = 200
PAUSE_THRESHOLD = 0.6
PHRASE_THRESHOLD = 0.1
NON_SPEAKING_DURATION = 0.3
LANGUAGE = "uk-UA"

answer_provider = None


def set_answer_provider(provider):
    global answer_provider
    answer_provider = provider


def configure_recognizer(recognizer):
    """Налаштовує розпізнавач для коротких фраз."""
    recognizer.dynamic_energy_threshold = False
    recognizer.energy_threshold = ENERGY_THRESHOLD
    recognizer.pause_threshold = PAUSE_THRESHOLD
    recognizer.phrase_threshold = PHRASE_THRESHOLD
    recognizer.non_speaking_duration = NON_SPEAKING_DURATION


def recognize_variants(recognizer, audio, language: str = LANGUAGE) -> list:
    """Розпізнає аудіо одним запитом і повертає варіанти тексту (найкращий перший)."""
    result = recognizer.recognize_google(audio, language=language, show_all=True)
    alternatives = result.get("alternative", []) if isinstance(result, dict) else []

    variants = []
    for alternative in alternatives:
        text = (alternative.get("transcript") or "").lower().strip()
        if text and text not in variants:
            variants.append(text)

    return variants


def recognize_english(recognizer, audio) -> list:
    """Розпізнає той самий аудіозапис англійською."""
    try:
        result = recognizer.recognize_google(audio, language="en-US", show_all=True)
    except Exception:
        return []
    alternatives = result.get("alternative", []) if isinstance(result, dict) else []
    variants = []
    for alternative in alternatives:
        text = (alternative.get("transcript") or "").lower().strip()
        if text and text not in variants:
            variants.append(text)
    return variants


def get_voice_variants(
    source,
    recognizer,
    phrase_time_limit: int = 5,
    pre_delay: float = 0.15,
    stdout=None,
) -> list:
    """Записує фразу та повертає варіанти її розпізнавання."""
    if answer_provider is not None:
        return answer_provider.get_variants()

    try:
        if pre_delay:
            time.sleep(pre_delay)

        configure_recognizer(recognizer)

        if stdout:
            stdout.write("Слухаю відповідь ...")

        audio = recognizer.listen(source, timeout=None, phrase_time_limit=phrase_time_limit)
        return recognize_variants(recognizer, audio)

    except Exception as err:
        if stdout:
            stdout.write(f"Не вдалося розпізнати відповідь: {err}")
        return []


def get_voice_input(
    source,
    recognizer,
    phrase_time_limit: int = 6,
    pre_delay: float = 0.4,
    stdout=None,
    recalibrate: bool = False,
):
    """Слухає один голосовий запит і повертає текст або None."""
    if answer_provider is not None:
        variants = answer_provider.get_variants()
        return variants[0] if variants else None

    try:
        time.sleep(pre_delay)

        configure_recognizer(recognizer)

        if stdout:
            stdout.write("Слухаю відповідь ...")

        audio = recognizer.listen(source, timeout=None, phrase_time_limit=phrase_time_limit)
        variants = recognize_variants(recognizer, audio)

        if not variants:
            if stdout:
                stdout.write("Не вдалося розпізнати відповідь")
            return None

        return variants[0]

    except Exception as err:
        if stdout:
            stdout.write(f"Не вдалося розпізнати відповідь: {err}")
        return None
