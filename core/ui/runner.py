import queue
import threading
import time
from collections import namedtuple

from core.voice import voice_input

Item = namedtuple("Item", "ts variants source")

ANSWER_TIMEOUT = 30       
POST_SPEECH_DELAY = 0.3   


class AssistantRunner:
    def __init__(self, cmd, on_user, on_assistant):
        self.cmd = cmd
        self.on_user = on_user            
        self.on_assistant = on_assistant  

        self.inbox = queue.Queue()
        self.busy = False        
        self.awaiting = False    
        self.listen_from = 0.0   

        self.recognizer = None
        self.mic = None
        self.mic_source = None

    def submit_text(self, text: str):
        text = text.strip()
        if text:
            self.inbox.put(Item(time.time(), [text.lower()], "text"))

    def start(self):
        voice_input.set_answer_provider(self)
        threading.Thread(target=self.processor, daemon=True).start()
        threading.Thread(target=self.listener, daemon=True).start()

    def get_variants(self) -> list:
        begin = time.time()
        voice_from = begin + POST_SPEECH_DELAY
        self.listen_from = voice_from
        self.awaiting = True
        try:
            deadline = begin + ANSWER_TIMEOUT
            while True:
                remaining = deadline - time.time()
                if remaining <= 0:
                    return []
                try:
                    item = self.inbox.get(timeout=remaining)
                except queue.Empty:
                    return []
                limit = voice_from if item.source == "voice" else begin
                if item.ts >= limit:   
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
            self.busy = True
            try:
                cmd.text_variants = [{"transcript": text} for text in item.variants]
                cmd.process_command(item.variants[0], self.mic_source, self.recognizer)
            except Exception as err:
                self.on_assistant(f"Помилка: {err}")
            finally:
                self.busy = False
                self.listen_from = time.time() + POST_SPEECH_DELAY

    def listener(self):
        try:
            import speech_recognition as sr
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
                self.listen_loop(sr, source)
        except Exception as err:
            self.on_assistant(f"Мікрофон зупинено: {err}")

    def listen_loop(self, sr, source):
        while True:
            try:
                audio = self.recognizer.listen(source, timeout=None, phrase_time_limit=5)
                duration = len(audio.frame_data) / (audio.sample_rate * audio.sample_width)
                started = time.time() - duration

                if (self.busy and not self.awaiting) or started < self.listen_from:
                    continue

                variants = voice_input.recognize_variants(self.recognizer, audio)
                if not variants:
                    continue

                self.on_user(variants[0])
                self.inbox.put(Item(started, variants, "voice"))

            except sr.UnknownValueError:
                continue
            except Exception as err:
                self.on_assistant(f"Помилка: {err}")
                time.sleep(1)
