import os
from core.phrases.phrase_db import load_phrases
DEFAULT_COMMANDS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "default_commands.json",
)
def load_default_commands():
    commands = load_phrases()
    if not commands.get("open"):
        # порожня база (свіжий клон без db.sqlite3): підтягуємо стандартні фрази
        from core.phrases.seed import load_defaults
        load_defaults()
        commands = load_phrases()
    return commands