"""Send a mono 16 kHz PCM16 WAV to the running service."""

import argparse
import base64
import json
import urllib.request
import wave
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000/forward")
    args = parser.parse_args()
    with wave.open(str(args.wav), "rb") as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getcomptype()) != (
            1,
            2,
            16000,
            "NONE",
        ):
            parser.error("Expected uncompressed 16 kHz mono PCM16 WAV")
        if wav.getnframes() > 160000:
            parser.error("Maximum length is 10 seconds")
        pcm = wav.readframes(wav.getnframes())
    body = json.dumps({"pcm_base64": base64.b64encode(pcm).decode()}).encode()
    request = urllib.request.Request(
        args.url, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        print(response.read().decode())


if __name__ == "__main__":
    main()
