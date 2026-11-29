"""Refresh the standalone capture download from the readable hosting.html source."""
import base64
from pathlib import Path
import re
import zlib

root = Path(__file__).resolve().parents[1]
template = (root / "hosting.html").read_text(encoding="utf-8")
source = root / "parachute-capture.py"
encoded = base64.b64encode(zlib.compress(template.encode("utf-8"), level=9)).decode("ascii")
helper, replacements = re.subn(r'^TEMPLATE = b"[A-Za-z0-9+/=]*"$', f'TEMPLATE = b"{encoded}"', source.read_text(encoding="utf-8"), flags=re.MULTILINE)
if replacements != 1:
    raise RuntimeError("Missing unique template marker")
source.write_text(helper, encoding="utf-8")
