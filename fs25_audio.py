"""Convert the Bandeirante FS25 engine audio for local use and synthesize a horn."""

import math
import struct
import subprocess
import wave
from array import array
from pathlib import Path
from zipfile import ZipFile


SAMPLE_RATE = 44100
ENGINE_LOOPS = (
    ("engine_idle.wav", 800),
    ("engine_low.wav", 1500),
    ("engine_mid.wav", 2000),
    ("engine_high.wav", 3000),
)


def ogg_streams(container):
    """Yield complete, contiguous Vorbis streams from the GLS sound bank."""
    position = 0
    while (start := container.find(b"OggS\0\2", position)) != -1:
        cursor = start
        serial = struct.unpack_from("<I", container, start + 14)[0]
        while cursor + 27 <= len(container):
            if container[cursor:cursor + 5] != b"OggS\0":
                raise ValueError("Página Ogg inválida no GLS.")
            flags = container[cursor + 5]
            if struct.unpack_from("<I", container, cursor + 14)[0] != serial:
                raise ValueError("Fluxos Ogg intercalados no GLS.")
            count = container[cursor + 26]
            lengths = container[cursor + 27:cursor + 27 + count]
            cursor += 27 + count + sum(lengths)
            if cursor > len(container):
                raise ValueError("Página Ogg truncada no GLS.")
            if flags & 4:
                yield container[start:cursor]
                position = cursor
                break
        else:
            raise ValueError("Fluxo Ogg sem página final no GLS.")


def write_wav(path, samples):
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def decode_ogg(ffmpeg, data):
    decoded = subprocess.run(
        [str(ffmpeg), "-hide_banner", "-v", "error", "-f", "ogg", "-i", "pipe:0",
         "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "pipe:1"],
        input=data, capture_output=True, check=False,
    )
    if decoded.returncode:
        raise RuntimeError(decoded.stderr.decode(errors="replace"))
    if len(decoded.stdout) < SAMPLE_RATE or len(decoded.stdout) % 2:
        raise ValueError("O FFmpeg retornou áudio incompleto.")
    samples = array("h")
    samples.frombytes(decoded.stdout)
    return samples


def crossfade_loop(samples):
    overlap = SAMPLE_RATE // 40
    mixed = array("h", (
        round(samples[-overlap + i] * (1 - i / overlap) + samples[i] * i / overlap)
        for i in range(overlap)
    ))
    return samples[overlap:-overlap] + mixed


def synthesize_horn():
    duration = 0.58
    for i in range(int(duration * SAMPLE_RATE)):
        t = i / SAMPLE_RATE
        envelope = min(t / 0.015, 1.0, (duration - t) / 0.085)
        value = 0.0
        for hz, strength in ((370, 1.0), (445, 0.84)):
            phase = math.tau * hz * t
            value += strength * (math.sin(phase) + 0.37 * math.sin(2 * phase) + 0.17 * math.sin(3 * phase))
        yield round(9700 * envelope * value)


def build_audio(fs25_zip: Path, ffmpeg: Path, folder: Path):
    with ZipFile(fs25_zip) as zip_file:
        streams = ogg_streams(zip_file.read("sounds/Toyota_14B2.gls"))
        for filename, _ in ENGINE_LOOPS:
            clip = decode_ogg(ffmpeg, next(streams))
            write_wav(folder / filename, crossfade_loop(clip))
        write_wav(folder / "engine_start.wav", decode_ogg(ffmpeg, next(streams)))
    write_wav(folder / "horn.wav", list(synthesize_horn()))
