import asyncio
import hashlib
import os
import threading
import time
import edge_tts
import pygame

from core import control

pygame.mixer.init()

VOICE = "uk-UA-PolinaNeural"
RATE = "+20%"

CACHE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "tts_cache"
)

speak_listener = None

state_lock = threading.Lock()
speaking_depth = 0
skip_token = 0
speech_log = []
LOG_SIZE = 20
PLAY_POLL = 0.03


playing = False


def is_speaking() -> bool:
    return speaking_depth > 0


def is_playing() -> bool:
    return playing


def interrupt():
    """Перериває поточну фразу асистента."""
    global skip_token
    with state_lock:
        skip_token += 1


def speech_started(text: str):
    with state_lock:
        global speaking_depth
        speaking_depth += 1
        speech_log.append([time.time(), None, text])
        del speech_log[:-LOG_SIZE]
        return speech_log[-1], skip_token, control.token()


def speech_finished(entry):
    global speaking_depth
    with state_lock:
        speaking_depth = max(0, speaking_depth - 1)
        entry[1] = time.time()


def last_speech_start() -> float:
    with state_lock:
        return speech_log[-1][0] if speech_log else 0.0


def was_speaking_at(moment: float, slack: float = 0.25) -> bool:
    """Чи озвучував асистент щось у вказаний момент (з невеликим запасом)."""
    with state_lock:
        for start, end, _ in speech_log:
            if start - slack <= moment <= (end if end is not None else time.time()) + slack:
                return True
    return False


QUESTION_MARKERS = ("?", "назвіть", "скажіть", "уточніть")


def question_at(moment: float, slack: float = 0.25) -> bool:
    """Чи в указаний момент асистент озвучував питання (на яке очікується відповідь)."""
    with state_lock:
        for start, end, text in speech_log:
            if start - slack <= moment <= (end if end is not None else time.time()) + slack:
                low = text.lower()
                if any(marker in low for marker in QUESTION_MARKERS):
                    return True
    return False


def recent_spoken(window: float = 6.0) -> list:
    """Тексти, які асистент озвучував недавно (для виявлення луни в мікрофоні)."""
    now = time.time()
    with state_lock:
        return [text for start, end, text in speech_log if (end if end is not None else now) >= now - window]


def stopped(cancel_token: int, skip: int) -> bool:
    return control.token() != cancel_token or skip_token != skip


def wait_playback(cancel_token: int, skip: int):
    """Чекає кінця відтворення; обривається при Stop або перериванні користувачем."""
    global playing
    playing = True
    try:
        while pygame.mixer.music.get_busy():
            if stopped(cancel_token, skip):
                pygame.mixer.music.stop()
                return
            time.sleep(PLAY_POLL)
    finally:
        playing = False


def set_speak_listener(listener):
    global speak_listener
    speak_listener = listener


def notify_speak(text: str):
    if speak_listener is None:
        return
    try:
        speak_listener(text)
    except Exception:
        pass


def speak_task(text: str, notify: bool = True, display: str = None):
    if notify:
        notify_speak(display or text)
    entry, skip, cancel_token = speech_started(text)
    file_name = f"voice_{int(time.time() * 1000)}.mp3"
    try:
        async def generate():
            communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
            await communicate.save(file_name)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(generate())
        loop.close()

        if os.path.exists(file_name):
            if not stopped(cancel_token, skip):
                pygame.mixer.music.load(file_name)
                pygame.mixer.music.play()
                wait_playback(cancel_token, skip)

            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
            time.sleep(0.05)
            os.remove(file_name)
    except Exception as error:
        print(f'Помилка звуку: {error}')
    finally:
        speech_finished(entry)
        if os.path.exists(file_name):
            try:
                os.remove(file_name)
            except OSError:
                pass


def speak_async(text: str, display: str = None):
    """Озвучує текст до завершення або зупинки."""
    control.raise_if_cancelled()
    cancel_token = control.token()
    thread = threading.Thread(target=speak_task, args=(text, True, display), daemon=True)
    thread.start()
    while thread.is_alive():
        thread.join(PLAY_POLL)
        if control.token() != cancel_token:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            break
    control.raise_if_cancelled()


def cache_path(text: str) -> str:
    key = hashlib.md5(f"{VOICE}|{RATE}|{text}".encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, f"{key}.mp3")


def synthesize(text: str, file_name: str):
    async def generate():
        communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
        await communicate.save(file_name)

    asyncio.run(generate())


def prewarm_cache(phrases):
    """У фоні озвучує фрази заздалегідь, щоб потім відтворювати їх миттєво."""
    def worker():
        os.makedirs(CACHE_DIR, exist_ok=True)
        for text in phrases:
            path = cache_path(text)
            if os.path.exists(path):
                continue
            tmp = path + ".tmp"
            try:
                synthesize(text, tmp)
                os.replace(tmp, path)
            except Exception:
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

    threading.Thread(target=worker, daemon=True).start()


def speak_cached(text: str):
    """Відтворює фразу з кешу; якщо її там немає - озвучує звичайним способом і кешує."""
    control.raise_if_cancelled()
    notify_speak(text)
    path = cache_path(text)

    if not os.path.exists(path):
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            tmp = path + ".tmp"
            synthesize(text, tmp)
            os.replace(tmp, path)
        except Exception as error:
            print(f"Помилка кешу звуку: {error}")
            speak_task(text, notify=False)
            control.raise_if_cancelled()
            return

    entry, skip, cancel_token = speech_started(text)
    try:
        if not stopped(cancel_token, skip):
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
            wait_playback(cancel_token, skip)
        pygame.mixer.music.unload()
    except Exception as error:
        print(f"Помилка звуку: {error}")
    finally:
        speech_finished(entry)
    control.raise_if_cancelled()
