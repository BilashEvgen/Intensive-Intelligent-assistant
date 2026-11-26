import json
import os

from core.models import Voice_response
from core.phrases.phrase_db import add_phrase, load_phrases

DEFAULT_DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "fixtures",
    "default_data.json",
)


def read_default_data(path: str = DEFAULT_DATA_PATH) -> dict:
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def load_defaults(path: str = DEFAULT_DATA_PATH) -> tuple:
    """Додає стандартні фрази команд і відповіді з JSON. Нічого не видаляє й не дублює."""
    data = read_default_data(path)

    new_phrases = 0
    for item in data.get("command_phrases", []):
        if add_phrase(item["category"], item["phrase"]):
            new_phrases += 1

    new_responses = 0
    for item in data.get("voice_responses", []):
        _, created = Voice_response.objects.get_or_create(
            key_word=item["key_word"],
            defaults={"response": item["response"]},
        )
        if created:
            new_responses += 1

    return new_phrases, new_responses


def export_defaults(path: str = DEFAULT_DATA_PATH) -> tuple:
    """Зберігає поточні фрази команд і відповіді з бази в JSON (для git)."""
    phrases = [
        {"category": category, "phrase": phrase}
        for category, items in sorted(load_phrases().items())
        for phrase in items
    ]
    responses = [
        {"key_word": row.key_word, "response": row.response}
        for row in Voice_response.objects.order_by("id")
    ]

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        json.dump({"command_phrases": phrases, "voice_responses": responses}, file, ensure_ascii=False, indent=2)
        file.write("\n")

    return len(phrases), len(responses)
