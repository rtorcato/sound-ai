#!/usr/bin/env python3
"""ui-sounds: procedural interface sounds (tap, toggle, success, error, notify).

Python 3.10+ standard library only. ffmpeg is used to encode OGG and MP3. No model, no samples:
every sound is built from sine tones and a short noise burst under an envelope.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit(f"{Path(__file__).name}: needs Python 3.10 or newer, found {sys.version_info.major}.{sys.version_info.minor}. Install a newer python3 (for example with brew install python) and run it again.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_page  # noqa: E402  (sits next to this script)

RATE = 44100
ATTACK_S = 0.003  # linear ramp in, so no sound starts with a click
RELEASE_S = 0.008  # linear ramp out, so no sound ends with a click
DEFAULT_PEAK_DB = -3.0
SOUNDS = ("tap", "toggle", "success", "error", "notify")
FORMATS = ("wav", "ogg", "mp3")

# Limits `check` enforces. Neither Apple HIG nor Material gives numbers for UI sound length or
# level (see SKILL.md), so these are this skill's defaults, kept short and under full scale.
MAX_DURATION_S = {"tap": 0.15, "toggle": 0.25, "success": 0.6, "error": 0.6, "notify": 1.0}
MAX_PEAK_DB = -1.0
MAX_BYTES = {"wav": 100_000, "ogg": 20_000, "mp3": 20_000}

# Two voicings. `soft` rounds the top end off; `crisp` is brighter and a little shorter.
STYLES = {
    "soft": {"pitch": 1.0, "decay": 1.0, "noise": 0.0},
    "crisp": {"pitch": 1.25, "decay": 0.8, "noise": 0.12},
}


class SoundError(Exception):
    pass


def tone(freq: float, dur: float, decay_s: float, harmonics: tuple[tuple[float, float], ...] = ((1.0, 1.0),)) -> list[float]:
    """A decaying sine tone. `harmonics` is (frequency ratio, amplitude) pairs."""
    n = int(dur * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        s = sum(a * math.sin(2 * math.pi * freq * r * t) for r, a in harmonics)
        out.append(s * math.exp(-t / decay_s))
    return out


def burst(dur: float, decay_s: float, seed: int) -> list[float]:
    """A short noise burst, seeded so every run writes identical samples."""
    rng = random.Random(seed)
    n = int(dur * RATE)
    return [rng.uniform(-1, 1) * math.exp(-(i / RATE) / decay_s) for i in range(n)]


def mix(*parts: tuple[float, list[float]]) -> list[float]:
    """Sum (start_seconds, samples) parts into one buffer."""
    end = max(int(start * RATE) + len(s) for start, s in parts)
    buf = [0.0] * end
    for start, s in parts:
        off = int(start * RATE)
        for i, v in enumerate(s):
            buf[off + i] += v
    return buf


def finish(buf: list[float], peak_db: float) -> list[float]:
    """Add the attack and release ramps, then scale so the peak sits at `peak_db` dBFS."""
    n = len(buf)
    a, r = int(ATTACK_S * RATE), int(RELEASE_S * RATE)
    for i in range(min(a, n)):
        buf[i] *= i / a
    for i in range(min(r, n)):
        buf[n - 1 - i] *= i / r
    top = max(abs(v) for v in buf) or 1.0
    gain = (10 ** (peak_db / 20)) / top
    return [v * gain for v in buf]


def build(name: str, style: str = "soft", peak_db: float = DEFAULT_PEAK_DB) -> list[float]:
    if name not in SOUNDS:
        raise SoundError(f"unknown sound: {name} (choose from {', '.join(SOUNDS)})")
    if style not in STYLES:
        raise SoundError(f"unknown style: {style} (choose from {', '.join(STYLES)})")
    if not -24.0 <= peak_db <= MAX_PEAK_DB:
        raise SoundError(f"--peak-db must be between -24 and {MAX_PEAK_DB}")
    st = STYLES[style]
    p, d, nz = st["pitch"], st["decay"], st["noise"]
    if name == "tap":
        parts = [(0.0, tone(900 * p, 0.08, 0.018 * d))]
        if nz:
            parts.append((0.0, [v * nz for v in burst(0.01, 0.003, 1)]))
    elif name == "toggle":  # a quick rising pair: on
        parts = [(0.0, tone(660 * p, 0.09, 0.025 * d)), (0.07, tone(990 * p, 0.12, 0.035 * d))]
    elif name == "success":  # rising major arpeggio (C6, E6, G6)
        parts = [
            (0.0, tone(1046.5 * p, 0.2, 0.06 * d)),
            (0.09, tone(1318.5 * p, 0.2, 0.06 * d)),
            (0.18, tone(1568.0 * p, 0.3, 0.09 * d)),
        ]
    elif name == "error":  # two falling low tones with odd harmonics for a duller edge
        h = ((1.0, 1.0), (3.0, 0.25))
        parts = [(0.0, tone(330 * p, 0.2, 0.07 * d, h)), (0.13, tone(247 * p, 0.3, 0.1 * d, h))]
    else:  # notify: a bell, with an inharmonic partial
        h = ((1.0, 1.0), (2.76, 0.35), (5.4, 0.12))
        parts = [(0.0, tone(1046.5 * p, 0.7, 0.16 * d, h))]
    return finish(mix(*parts), peak_db)


def write_wav(path: Path, samples: list[float]) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", max(-32768, min(32767, round(v * 32767)))) for v in samples))


def ffmpeg_encoders() -> str:
    if not shutil.which("ffmpeg"):
        raise SoundError("ffmpeg not found on PATH (needed for ogg and mp3; use --formats wav to skip it)")
    return subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout


def encode(src: Path, dst: Path, fmt: str, encoders: str) -> None:
    if fmt == "mp3":
        if "libmp3lame" not in encoders:
            raise SoundError("this ffmpeg has no libmp3lame encoder")
        codec = ["-c:a", "libmp3lame", "-q:a", "4"]
    elif "libvorbis" in encoders:
        codec = ["-c:a", "libvorbis", "-q:a", "4"]
    elif "libopus" in encoders:  # Opus in an Ogg container, when ffmpeg lacks libvorbis
        codec = ["-c:a", "libopus", "-b:a", "48k"]
    else:
        raise SoundError("this ffmpeg has neither libvorbis nor libopus, so it cannot write ogg")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-map_metadata", "-1", *codec, str(dst)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SoundError(f"ffmpeg failed: {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else proc.returncode}")


def generate(out: Path, names: list[str], formats: list[str], style: str, peak_db: float) -> list[dict]:
    for f in formats:
        if f not in FORMATS:
            raise SoundError(f"unknown format: {f} (choose from {', '.join(FORMATS)})")
    encoders = ffmpeg_encoders() if any(f != "wav" for f in formats) else ""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name in names:
        samples = build(name, style, peak_db)
        wav = out / f"{name}.wav"
        write_wav(wav, samples)
        for fmt in formats:
            dst = out / f"{name}.{fmt}"
            if fmt != "wav":
                encode(wav, dst, fmt, encoders)
            written.append({"file": str(dst), "sound": name, "format": fmt, "bytes": dst.stat().st_size})
        if "wav" not in formats:
            wav.unlink()
    return written


def read_wav(path: Path) -> tuple[int, list[float]]:
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2:
            raise SoundError(f"{path}: only 16-bit WAV is supported")
        ch = w.getnchannels()
        raw = w.readframes(w.getnframes())
        vals = struct.unpack(f"<{len(raw) // 2}h", raw)
        return w.getframerate(), [v / 32768 for v in vals[::ch]]


def check(directory: Path) -> dict:
    """Measure every known sound in `directory` against the limits. Returns a report with `ok`."""
    rows, problems = [], []
    for name in SOUNDS:
        wav = directory / f"{name}.wav"
        if not wav.is_file():
            continue
        rate, s = read_wav(wav)
        dur = len(s) / rate
        peak = 20 * math.log10(max(abs(v) for v in s) or 1e-9)
        sizes = {f: (directory / f"{name}.{f}").stat().st_size for f in FORMATS if (directory / f"{name}.{f}").is_file()}
        rows.append({"sound": name, "duration_s": round(dur, 3), "peak_dbfs": round(peak, 2), "bytes": sizes})
        if dur > MAX_DURATION_S[name]:
            problems.append(f"{name}: {dur:.3f}s is over the {MAX_DURATION_S[name]}s limit")
        if peak > MAX_PEAK_DB:
            problems.append(f"{name}: peak {peak:.2f} dBFS is over {MAX_PEAK_DB} dBFS")
        for f, b in sizes.items():
            if b > MAX_BYTES[f]:
                problems.append(f"{name}.{f}: {b} bytes is over the {MAX_BYTES[f]} byte limit")
    if not rows:
        raise SoundError(f"no sounds found in {directory}")
    return {"ok": not problems, "sounds": rows, "problems": problems}


def review(directory: Path) -> dict:
    """Page data for review.html: every sound in each DIR/<style>/ folder, measured."""
    if not directory.is_dir():
        raise SoundError(f"not a folder: {directory}")
    styles = [st for st in STYLES if (directory / st).is_dir()]
    styles += sorted(p.name for p in directory.iterdir() if p.is_dir() and p.name not in STYLES
                     and any((p / f"{n}.{f}").is_file() for n in SOUNDS for f in FORMATS))
    entries = []
    for st in styles:
        for name in SOUNDS:
            fmts = {f: (directory / st / f"{name}.{f}").stat().st_size for f in FORMATS
                    if (directory / st / f"{name}.{f}").is_file()}
            if not fmts:
                continue
            src = directory / st / f"{name}.{'wav' if 'wav' in fmts else next(iter(fmts))}"
            try:
                m = review_page.measure(src)
            except review_page.ReviewError as e:
                raise SoundError(str(e)) from None
            entries.append({"f": f"{st}/{name}", "sound": name, "style": st, "fmts": fmts, **m})
    if not entries:
        flat = any((directory / f"{n}.{f}").is_file() for n in SOUNDS for f in FORMATS)
        hint = " (the sounds sit directly in it; generate each style into DIR/<style>/ instead)" if flat else ""
        raise SoundError(f"no DIR/<style>/<sound> files in {directory}{hint}")
    return review_page.page_data(
        "ui-sounds", directory, entries,
        styles=[st for st in styles if any(e["style"] == st for e in entries)],
        sounds=[n for n in SOUNDS if any(e["sound"] == n for e in entries)],
        formats=[f for f in FORMATS if any(f in e["fmts"] for e in entries)],
        limits={"dur": MAX_DURATION_S, "peak": MAX_PEAK_DB, "bytes": MAX_BYTES},
        peakDb=max(e["peak"] for e in entries),
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Procedural UI sounds: tap, toggle, success, error, notify.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="write the sound set to a folder")
    g.add_argument("--out", required=True, help="output folder (created if missing)")
    g.add_argument("--sounds", default=",".join(SOUNDS), help="comma list, default all five")
    g.add_argument("--formats", default=",".join(FORMATS), help="comma list of wav,ogg,mp3 (default all)")
    g.add_argument("--style", default="soft", choices=sorted(STYLES))
    g.add_argument("--peak-db", type=float, default=DEFAULT_PEAK_DB, help=f"peak level in dBFS, default {DEFAULT_PEAK_DB}")
    c = sub.add_parser("check", help="measure a generated folder against the duration, peak and size limits")
    c.add_argument("dir")
    r = sub.add_parser("review", help="write DIR/review.html to compare the DIR/<style>/ sets by ear")
    r.add_argument("dir")
    r.add_argument("--open", action="store_true", help="open the page in the default browser")
    sub.add_parser("list", help="list the sounds and their duration limits")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "list":
            print(json.dumps({n: {"max_duration_s": MAX_DURATION_S[n]} for n in SOUNDS}, indent=2))
            return 0
        if args.cmd == "generate":
            names = [n for n in args.sounds.split(",") if n]
            res = generate(Path(args.out), names, [f for f in args.formats.split(",") if f], args.style, args.peak_db)
            print(json.dumps(res, indent=2))
            return 0
        if args.cmd == "review":
            d = Path(args.dir)
            data = review(d)
            out = review_page.write(d, data, args.open)
            print(json.dumps({"review": str(out), "sounds": len(data["v"]), "styles": data["styles"]}, indent=2))
            return 0
        rep = check(Path(args.dir))
        print(json.dumps(rep, indent=2))
        return 0 if rep["ok"] else 1
    except SoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
