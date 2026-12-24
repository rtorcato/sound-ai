"""review_page: build the offline review.html for a run folder. Python 3 standard library only.

Shared by the ui-sounds and voice skills. Each skill installs on its own, so each keeps a copy of
this file and of `assets/review.html`; tests/test_review_page.py checks the copies are identical.

The page is one static file: no server, no network. Audio is linked by relative path, never
embedded. Picks and notes live in the browser's localStorage.
"""

from __future__ import annotations

import math
import os
import shutil
import struct
import subprocess
import time
import wave
import webbrowser
from pathlib import Path

# Vendored from py-common v0.2.0 (see scripts/check_vendored.py and the CI "test" job). Do not edit it.
from _vendor.py_common.htmljson import script_json

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "review.html"
PLACEHOLDER = "/*__DATA__*/null"
BARS = 96  # waveform columns drawn per file
DECODE_RATE = 22050  # rate used when ffmpeg decodes a non-WAV file for measuring


class ReviewError(Exception):
    pass


def _wav_samples(path: Path) -> tuple[int, list[float]] | None:
    """Mono samples from a 16-bit PCM WAV, or None if the file is some other kind."""
    try:
        with wave.open(str(path), "rb") as w:
            if w.getsampwidth() != 2:
                return None
            ch, rate = w.getnchannels(), w.getframerate()
            raw = w.readframes(w.getnframes())
    except (wave.Error, EOFError):
        return None
    vals = struct.unpack(f"<{len(raw) // 2}h", raw)
    return rate, [v / 32768 for v in vals[::ch]]


def _ffmpeg_samples(path: Path) -> tuple[int, list[float]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ReviewError(f"ffmpeg not found on PATH (needed to measure {path.name})")
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file", "-i", f"file:{path}", "-ac", "1", "-ar", str(DECODE_RATE),
           "-f", "s16le", "-"]
    proc = subprocess.run(cmd, capture_output=True)
    if proc.returncode != 0:
        err = proc.stderr.decode(errors="replace").strip().splitlines()
        raise ReviewError(f"ffmpeg could not read {path.name}: {err[-1] if err else proc.returncode}")
    raw = proc.stdout[: len(proc.stdout) // 2 * 2]
    return DECODE_RATE, [v / 32768 for v in struct.unpack(f"<{len(raw) // 2}h", raw)]


def measure(path: Path) -> dict:
    """Length, peak and RMS (dBFS), and a BARS-column waveform scaled so the loudest bar is 1."""
    got = _wav_samples(path) if path.suffix.lower() == ".wav" else None
    rate, s = got if got else _ffmpeg_samples(path)
    if not s:
        raise ReviewError(f"{path.name} has no audio")
    top = max(abs(v) for v in s)
    rms = math.sqrt(sum(v * v for v in s) / len(s))
    step = len(s) / BARS
    cols = [max((abs(v) for v in s[int(i * step): max(int((i + 1) * step), int(i * step) + 1)]), default=0.0)
            for i in range(BARS)]
    hi = max(cols) or 1.0
    return {
        "dur": round(len(s) / rate, 3),
        "peak": round(20 * math.log10(top or 1e-9), 1),
        "rms": round(20 * math.log10(rms or 1e-9), 1),
        "wf": [round(c / hi, 3) for c in cols],
        "rate": rate,
    }


def shown_dir(directory: Path) -> str:
    """The run folder as the copied instruction names it: relative to here when it can be, with a trailing /."""
    d = directory.resolve()
    try:
        rel = os.path.relpath(d)
    except ValueError:  # another drive on Windows
        rel = str(d)
    p = str(d) if rel.startswith("..") else rel
    return p.replace(os.sep, "/").rstrip("/") + "/"


def page_data(kind: str, directory: Path, entries: list[dict], **extra) -> dict:
    return {
        "kind": kind,
        "dir": shown_dir(directory),
        # One localStorage slot per run folder, so rebuilding the page keeps picks and notes.
        "key": f"sound-ai-review:{kind}:{directory.resolve()}",
        **extra,
        "v": entries,
        "made": time.strftime("%Y-%m-%d %H:%M"),
    }


def render(data: dict) -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in html:
        raise ReviewError(f"{TEMPLATE} has no data placeholder")
    # The data sits inside <script>: script_json escapes "<", ">", "&" and the JS line separators,
    # so text such as a voice line can't close the tag or open a comment.
    blob = script_json(data)
    return html.replace(PLACEHOLDER, blob, 1).replace("__KIND__", data["kind"], 1)


def write(directory: Path, data: dict, open_it: bool = False) -> Path:
    out = directory / "review.html"
    tmp = directory / f".review.{os.getpid()}.tmp.html"
    try:
        tmp.write_text(render(data), encoding="utf-8")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    if open_it:
        webbrowser.open(out.resolve().as_uri())
    return out
