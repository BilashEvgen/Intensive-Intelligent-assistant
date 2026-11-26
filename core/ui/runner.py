import os
import queue
import threading
import time
from collections import namedtuple

from core import control
from core.language.fuzzy_match import similarity
from core.voice import listener, voice_engine, voice_input
from core.voice.text_post import is_stop_phrase, postprocess

Item = namedtuple("Item", "ts variants source barge extra", defaults=((),))

ANSWER_TIMEOUT = 15
POST_SPEECH_DELAY = 0.3
PHRASE_LIMIT = 8
DEBUG_MIC = bool(os.environ.get("VA_DEBUG"))
BARGE_IN = True
ECHO_RATIO = 0.75


def words_of(text: str) -> list:
    return [w.strip(",.!?;:«»()—…").lower() for w in (text or "").split() if w.strip(",.!?;:«»()—…")]


class AssistantRunner:
    def __init__(self, cmd, on_user, on_assistant):
        self.cmd = cmd
        self.on_user = on_user
        self.on_assistant = on_assistant

        self.inbox = queue.Queue()
        self.audio_q = queue.Queue()
        self.mic_on = True
        self.busy = False
        self.awaiting = False
        self.started_at = 0.0
        self.listen_from = 0.0
        self.last_text = ""

        self.recognizer = None
        self.mic = None
        self.mic_source = None


    def submit_text(self, text: str):
        text = text.strip()
        if not text:
            return
        if (self.busy or voice_engine.is_speaking()) and is_stop_phrase(text):
            self.stop()
            return
        self.last_text = text
        self.inbox.put(Item(time.time(), [text.lower()], "text", False, []))

    def repeat_last(self):
        if self.last_text and not self.busy:
            self.submit_text(self.last_text)

    def stop(self):
        """Негайно перериває поточну команду: озвучення, очікування відповіді, пошук."""
        control.request_cancel()
        voice_engine.interrupt()
        while True:
            try:
                self.inbox.get_nowait()
            except queue.Empty:
                break

    def start(self):
        voice_input.set_answer_provider(self)
        threading.Thread(target=self.processor, daemon=True).start()
        threading.Thread(target=self.listener, daemon=True).start()


    def get_variants(self) -> list:
        begin = time.time()
        voice_from = begin + POST_SPEECH_DELAY
        prompt_from = voice_engine.last_speech_start() - 0.05
        self.listen_from = voice_from
        self.awaiting = True
        try:
            deadline = begin + ANSWER_TIMEOUT
            while True:
                control.raise_if_cancelled()
                remaining = deadline - time.time()
                if remaining <= 0:
                    return []
                try:
                    item = self.inbox.get(timeout=min(0.1, remaining))
                except queue.Empty:
                    continue
                if item.source == "text":
                    limit = begin
                elif item.barge:
                    limit = prompt_from
                else:
                    limit = voice_from
                if item.ts >= limit:
                    self.cmd.english_variants = list(item.extra)
                    return item.variants
        finally:
            self.awaiting = False


    def processor(self):
        cmd = self.cmd
        try:
            cmd.text_variants = []
            cmd.start_services()
        except Exception as err:
            self.on_assistant(f"Помилка запуску: {err}")
            return

        while True:
            item = self.inbox.get()
            control.begin_command()
            self.started_at = time.time()
            self.busy = True
            try:
                cmd.text_variants = [{"transcript": text} for text in item.variants]
                cmd.english_variants = list(item.extra)
                cmd.process_command(item.variants[0], self.mic_source, self.recognizer)
            except control.CommandCancelled:
                self.on_assistant("Команду зупинено")
            except Exception as err:
                self.on_assistant(f"Помилка: {err}")
            finally:
                self.busy = False
                self.awaiting = False
                self.listen_from = time.time() + POST_SPEECH_DELAY


    def listener(self):
        try:
            import speech_recognition as sr
            self.sr = sr
            self.recognizer = sr.Recognizer()
            voice_input.configure_recognizer(self.recognizer)
            self.mic = sr.Microphone()
        except Exception as err:
            self.on_assistant(f"Мікрофон недоступний ({err}). Працюю лише з текстовим введенням.")
            return

        try:
            with self.mic as source:
                self.mic_source = source
                self.on_assistant("Слухаю ...")
                threading.Thread(target=self.recognizer_worker, daemon=True).start()
                self.listen_loop(source)
        except Exception as err:
            self.on_assistant(f"Мікрофон зупинено: {err}")

    def on_speech_start(self):
        """Обробляє початок мовлення користувача."""
        self.debug("почув мову")

    def listen_loop(self, source):
        """Збирає фрази з мікрофона та передає їх на розпізнавання."""
        while True:
            try:
                if not self.mic_on:
                    source.stream.read(source.CHUNK)
                    continue
                audio, started = listener.listen_phrase(
                    self.recognizer, source,
                    on_speech_start=self.on_speech_start,
                    assistant_speaking=voice_engine.is_playing,
                    phrase_time_limit=PHRASE_LIMIT,
                    stop_flag=lambda: not self.mic_on,
                )
                if audio is not None:
                    self.audio_q.put((audio, started))
            except Exception as err:
                self.on_assistant(f"Помилка: {err}")
                time.sleep(1)

    def recognizer_worker(self):
        while True:
            audio, started = self.audio_q.get()
            try:
                self.handle_audio(audio, started)
            except self.sr.UnknownValueError:
                continue
            except Exception as err:
                self.on_assistant(f"Помилка: {err}")
                time.sleep(0.5)

    def debug(self, text: str):
        if DEBUG_MIC:
            print(f"[mic] {text}", flush=True)

    def is_echo(self, text: str) -> bool:
        """Мікрофон почув голос самого асистента з динаміків, а не користувача."""
        spoken = voice_engine.recent_spoken()
        words = [w for w in words_of(text) if len(w) > 1]
        if not spoken or len(words) < 2:
            return False
        pool = {w for item in spoken for w in words_of(item)}
        hits = sum(1 for w in words if w in pool or any(similarity(w, p) >= 0.85 for p in pool))
        return hits / len(words) >= ECHO_RATIO

    def display_text(self, text: str, english: list) -> str:
        """Додає англійську назву, розпізнану для повідомлення користувача."""
        commands = getattr(self.cmd, "default_commands", None)
        if not commands or not english:
            return text
        try:
            from core.files.file_command import parse_file_command
            own = parse_file_command([text], commands["open"], [])
            if not own or own["names"]:
                return text
            full = parse_file_command([text], commands["open"], list(english))
            if not full or not full["names"]:
                return text
            name = full["names"][0]
            ext = full["exts"].get(name)
            return f"{text} {name}" + (f".{ext}" if ext else "")
        except Exception:
            return text

    def handle_audio(self, audio, started: float):
        if not self.mic_on:
            return
        barge = voice_engine.was_speaking_at(started)

        if not self.busy and started < self.listen_from:
            return

        english = []
        en_thread = threading.Thread(
            target=lambda: english.extend(voice_input.recognize_english(self.recognizer, audio)), daemon=True)
        en_thread.start()
        variants = []
        for variant in voice_input.recognize_variants(self.recognizer, audio):
            variant = postprocess(variant)
            if variant and variant not in variants:
                variants.append(variant)
        en_thread.join(8)
        if not variants:
            self.debug("не розпізнано")
            return
        text = variants[0]
        self.debug(f"розпізнано: {text!r} (перебиття={barge}, зайнятий={self.busy}, чекає відповіді={self.awaiting})")

        if self.is_echo(text):
            self.debug("відкинуто: це луна голосу асистента")
            return

        if is_stop_phrase(text):
            if self.busy or voice_engine.is_speaking():
                self.on_user(text)
                self.stop()
            return

        if barge:
            if voice_engine.question_at(started):
                if BARGE_IN and voice_engine.is_speaking():
                    voice_engine.interrupt()
            else:
                self.debug("відкинуто: асистент говорить, а це не відповідь на питання й не ключове слово")
                return

        if not barge and ((self.busy and not self.awaiting) or started < self.listen_from):
            self.debug("відкинуто: команда виконується і відповіді не чекає")
            return

        self.last_text = text
        self.on_user(self.display_text(text, english))
        self.inbox.put(Item(started, variants, "voice", barge, tuple(english)))
