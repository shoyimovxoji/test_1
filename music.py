"""Музыка меню: эпичный луп, который генерируется кодом (только stdlib)."""
import math
import random
import wave
from array import array
from pathlib import Path

import pygame

FOLDER = Path(__file__).parent
GENERATED = FOLDER / "menu_music.wav"
RATE = 22050
BEAT = 0.5
CHORDS = [  # Dm, Bb, Gm, A: бас и три голоса
    (73.42, 293.66, 349.23, 440.00),
    (58.27, 293.66, 349.23, 466.16),
    (49.00, 293.66, 392.00, 466.16),
    (55.00, 277.18, 329.63, 440.00),
]


def add(buf, start, sound):
    """Подмешивает звук; хвост переносится в начало, чтобы луп был без шва."""
    pos = int(start * RATE)
    for i, value in enumerate(sound):
        buf[(pos + i) % len(buf)] += value


def pad(freq, length, volume, attack):
    """Протяжный голос: хор и струнные."""
    total = int(length * RATE)
    out = []
    for i in range(total):
        t = i / RATE
        env = min(1.0, t / attack, (length - t) / attack)
        phase = math.tau * freq * t + 0.8 * math.sin(math.tau * 4.5 * t)
        tone = (math.sin(phase) + 0.45 * math.sin(phase * 2.003)
                + 0.2 * math.sin(phase * 3.0))
        out.append(tone * env * volume)
    return out


def drum(volume, rng):
    """Боевой барабан."""
    out = []
    for i in range(int(0.6 * RATE)):
        t = i / RATE
        body = math.sin(math.tau * (55 * t + 2.5 * (1 - math.exp(-t * 20))))
        hit = rng.uniform(-1, 1) * math.exp(-t * 60)
        out.append((body * math.exp(-t * 7) + 0.4 * hit) * volume)
    return out


def generate():
    rng = random.Random(3)
    bar = BEAT * 8
    buf = [0.0] * int(bar * len(CHORDS) * RATE)
    big, small = drum(0.55, rng), drum(0.25, rng)
    for n, (bass, *voices) in enumerate(CHORDS):
        start = n * bar
        add(buf, start, pad(bass, bar + 0.6, 0.2, 0.6))
        for freq in voices:
            add(buf, start, pad(freq, bar + 0.8, 0.07, 1.2))
        for i in range(16):  # остинато струнных
            add(buf, start + i * BEAT / 2, pad(voices[i % 3] / 2, 0.22, 0.09, 0.03))
        for beat in (0, 3, 4):
            add(buf, start + beat * BEAT, big)
        for beat in (2, 6, 6.5, 7, 7.5):
            add(buf, start + beat * BEAT, small)
    peak = max(map(abs, buf))
    samples = array("h", (int(v / peak * 28000) for v in buf))
    with wave.open(str(GENERATED), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())


def start(volume):
    """Свой music.ogg / music.mp3 в папке игры имеет приоритет."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        own = [FOLDER / name for name in ("music.ogg", "music.mp3")]
        track = next((path for path in own if path.exists()), GENERATED)
        if track == GENERATED and not GENERATED.exists():
            generate()
        pygame.mixer.music.load(str(track))
        set_volume(volume)
        pygame.mixer.music.play(-1, fade_ms=2000)
    except (pygame.error, OSError) as error:
        print(f"Музыка недоступна: {error}")


def set_volume(volume):
    if pygame.mixer.get_init():
        pygame.mixer.music.set_volume(volume)


def stop():
    if pygame.mixer.get_init():
        pygame.mixer.music.fadeout(800)
