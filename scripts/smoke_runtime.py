"""Check installed dependencies and real FFmpeg decoding without loading a model."""

import math
import struct
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from subtitle_core import configure_ffmpeg_environment, detect_compute_backend


def check_windowed_progress(whisper):
    """Exercise installed progress writers with no console and a mocked download."""
    import hashlib
    import io
    import os
    from unittest import mock

    import app
    from tqdm import tqdm

    payload = b"fabricated checkpoint for a runtime smoke check"
    digest = hashlib.sha256(payload).hexdigest()

    class Source(io.BytesIO):
        def info(self):
            return {"Content-Length": str(len(payload))}

    def checkpoint_open(_path, mode):
        return io.BytesIO(payload if mode == "rb" else b"")

    sink = None
    try:
        with mock.patch.object(sys, "stdout", None), mock.patch.object(sys, "stderr", None):
            app.ensure_desktop_standard_streams()
            sink = sys.stderr
            with tqdm(total=1, disable=False) as progress:
                progress.update(1)
            with mock.patch.object(whisper.urllib.request, "urlopen", return_value=Source(payload)), \
                 mock.patch.object(whisper.os, "makedirs"), \
                 mock.patch.object(whisper.os.path, "exists", return_value=False), \
                 mock.patch.object(whisper.os.path, "isfile", return_value=False), \
                 mock.patch.object(whisper, "open", side_effect=checkpoint_open, create=True):
                actual = whisper._download(f"https://example.invalid/{digest}/test.pt", "mock-cache", False)
                if actual != os.path.join("mock-cache", "test.pt"):
                    raise RuntimeError("Unexpected mocked checkpoint path")
    finally:
        if sink is not None:
            sink.close()


def main():
    import tkinterdnd2
    import torch
    import whisper

    ffmpeg = configure_ffmpeg_environment()
    sample_rate = 16_000
    with tempfile.TemporaryDirectory() as temporary:
        source = Path(temporary) / "decode check.wav"
        with wave.open(str(source), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(sample_rate)
            output.writeframes(b"".join(
                struct.pack("<h", int(1000 * math.sin(2 * math.pi * 440 * index / sample_rate)))
                for index in range(sample_rate // 4)
            ))
        audio = whisper.load_audio(str(source))
        if len(audio) != sample_rate // 4 or not bool((abs(audio) > 0).any()):
            raise RuntimeError("FFmpeg did not decode the expected quarter-second signal")
    check_windowed_progress(whisper)
    print(f"Runtime imports OK: Torch {torch.__version__}; Whisper {whisper.__version__}")
    print(f"FFmpeg decode OK: {ffmpeg}")
    print("Windowed progress and mocked model download OK")
    print(f"Backend: {detect_compute_backend().label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
