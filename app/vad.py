import base64
import binascii
from pathlib import Path

import numpy as np
import onnxruntime as ort
from fastapi import HTTPException
from numpy.typing import NDArray

from app.schemas import Segment

MODEL_NAME = "silero-vad-5.1.2"
SAMPLE_RATE = 16000
WINDOW = 512


def decode_pcm(encoded: str) -> NDArray[np.float32]:
    try:
        raw = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise HTTPException(400, "Invalid base64") from exc
    if not raw or len(raw) % 2 or len(raw) > SAMPLE_RATE * 2 * 10:
        raise HTTPException(400, "Expected 1–320000 bytes of 16-bit PCM, up to 10 seconds")
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


class SileroVad:
    def __init__(self, path: Path):
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(path), sess_options=options, providers=["CPUExecutionProvider"]
        )

    def probabilities(self, audio: NDArray[np.float32]) -> list[float]:
        # Recurrent state belongs to this request, so concurrent calls do not share it.
        state = np.zeros((2, 1, 128), dtype=np.float32)
        context = np.zeros((1, 64), dtype=np.float32)
        result: list[float] = []
        for offset in range(0, len(audio), WINDOW):
            chunk = audio[offset : offset + WINDOW]
            if len(chunk) < WINDOW:
                chunk = np.pad(chunk, (0, WINDOW - len(chunk)))
            inputs = np.concatenate((context, chunk.reshape(1, -1)), axis=1)
            output, state = self.session.run(
                None, {"input": inputs, "state": state, "sr": np.array(SAMPLE_RATE, dtype=np.int64)}
            )
            context = inputs[:, -64:]
            result.append(float(output.item()))
        return result

    def predict(self, audio: NDArray[np.float32], threshold: float) -> list[Segment]:
        probabilities = self.probabilities(audio)
        return speech_segments(probabilities, len(audio), threshold)


def speech_segments(probabilities: list[float], samples: int, threshold: float) -> list[Segment]:
    """Join speech windows using hysteresis, 160 ms silence and 100 ms minimum speech."""
    segments: list[Segment] = []
    start: int | None = None
    silence: int | None = None
    low = max(0.01, threshold - 0.15)

    def append_segment(end: int) -> None:
        if start is not None and end - start >= 1600:
            segments.append(Segment(start_ms=round(start / 16), end_ms=round(end / 16)))

    for index, probability in enumerate(probabilities):
        position = index * WINDOW
        if probability >= threshold:
            if start is None:
                start = position
            silence = None
        elif start is not None and probability < low:
            if silence is None:
                silence = position
            if position + WINDOW - silence >= 2560:
                append_segment(silence)
                start = None
                silence = None
    if start is not None:
        append_segment(min(silence if silence is not None else samples, samples))
    return segments
