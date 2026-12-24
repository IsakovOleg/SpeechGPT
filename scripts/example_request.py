"""Write a one-second silent PCM request for curl."""
import base64
import json
from pathlib import Path

Path("request.json").write_text(
    json.dumps({"pcm_base64": base64.b64encode(bytes(32000)).decode()}), encoding="utf-8"
)
