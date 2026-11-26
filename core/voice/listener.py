import collections
import math
import time

try:
    import audioop
except ImportError:
    audioop = None

START_BUFFERS = 2
START_BUFFERS_SPEAKING = 2
SPEAKING_FACTOR = 1.8
WARMUP = 0.35
ECHO_FLOOR = 1.3

noise_level = 0.0
NOISE_CAP = 1500.0

echo_level = 0.0


def rms(buf: bytes, width: int) -> float:
    if audioop is not None:
        return audioop.rms(buf, width)
    if width != 2:
        return 0.0
    import array
    samples = array.array("h")
    samples.frombytes(buf[: len(buf) // 2 * 2])
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def listen_phrase(recognizer, source, on_speech_start=None, assistant_speaking=None,
                  phrase_time_limit: float = 5, stop_flag=None):
    """Записує фразу та повертає аудіо з часом її початку."""
    import speech_recognition as sr

    chunk = source.CHUNK
    rate = source.SAMPLE_RATE
    width = source.SAMPLE_WIDTH
    per_buffer = chunk / rate
    pause_buffers = max(1, math.ceil(recognizer.pause_threshold / per_buffer))
    phrase_buffers = max(1, math.ceil(recognizer.phrase_threshold / per_buffer))
    non_speaking_buffers = max(1, math.ceil(recognizer.non_speaking_duration / per_buffer))
    pre_roll = collections.deque(maxlen=max(1, math.ceil(recognizer.non_speaking_duration / per_buffer)) + 2)

    global echo_level, noise_level
    loud = 0
    frames = []
    started_at = None
    notified = False
    speak_t0 = None

    while True:
        if stop_flag is not None and stop_flag():
            return None, None
        buf = source.stream.read(chunk)
        if not buf:
            raise EOFError("Потік мікрофона закінчився")
        speaking = bool(assistant_speaking and assistant_speaking())
        level = rms(buf, width)
        if speaking:
            if speak_t0 is None:
                speak_t0 = time.time()
            warm = time.time() - speak_t0 < WARMUP
            threshold = max(recognizer.energy_threshold * ECHO_FLOOR, echo_level * SPEAKING_FACTOR)
            need = START_BUFFERS_SPEAKING
            if warm or level <= threshold:
                echo_level = level if echo_level == 0 else 0.85 * echo_level + 0.15 * level
            if warm:
                pre_roll.append(buf)
                continue
        else:
            speak_t0 = None
            echo_level *= 0.97
            threshold = max(recognizer.energy_threshold, noise_level * 2.0)
            need = START_BUFFERS

        if level > threshold:
            loud += 1
            frames.append(buf)
            if loud == 1:
                started_at = time.time() - per_buffer
            if loud >= need:
                break
        else:
            if not speaking:
                noise_level = level if noise_level == 0 else min(NOISE_CAP, 0.95 * noise_level + 0.05 * level)
            loud = 0
            if frames:
                pre_roll.extend(frames)
                frames = []
            pre_roll.append(buf)
            started_at = None

    if on_speech_start is not None and not notified:
        notified = True
        try:
            on_speech_start()
        except Exception:
            pass

    frames = list(pre_roll) + frames

    silent = 0
    voiced = loud
    begin = time.time()
    while True:
        if phrase_time_limit and time.time() - begin > phrase_time_limit:
            break
        buf = source.stream.read(chunk)
        if not buf:
            break
        frames.append(buf)
        if rms(buf, width) > max(recognizer.energy_threshold, noise_level * 1.5):
            silent = 0
            voiced += 1
        else:
            silent += 1
            if silent >= pause_buffers:
                break

    if voiced < phrase_buffers:
        return None, None

    extra = silent - non_speaking_buffers
    if extra > 0:
        frames = frames[:len(frames) - extra] or frames
    return sr.AudioData(b"".join(frames), rate, width), started_at
