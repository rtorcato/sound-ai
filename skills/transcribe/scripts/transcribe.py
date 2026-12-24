#!/usr/bin/env python3
"""transcribe: speech to text with whisper.cpp, faster-whisper or (opt-in) Parakeet.

Writes .txt, .md, .srt, .vtt and a whisper.cpp `-oj`-compatible .json next to the input
(or in --out-dir). Video input has its audio extracted with ffmpeg first. Nothing is uploaded.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit(f"{Path(__file__).name}: needs Python 3.10 or newer, found {sys.version_info.major}.{sys.version_info.minor}. Install a newer python3 (for example with brew install python) and run it again.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Vendored from py-common v0.2.0 (see scripts/check_vendored.py and the CI "test" job). Do not edit it.
from _vendor.py_common.dirs import cache_dir  # noqa: E402

DEFAULT_FASTER_WHISPER_MODEL = "small"
PARAKEET_CREDIT = "Transcribed with NVIDIA Parakeet (CC-BY-4.0), via parakeet-mlx."
FORMATS = ("txt", "md", "srt", "vtt", "json")


def default_whisper_cpp_model() -> Path:
    return cache_dir("sound-ai") / "models" / "ggml-large-v3-turbo.bin"


class TranscribeError(Exception):
    pass


# A segment is {"start": ms, "end": ms, "text": str}.


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else proc.returncode
        raise TranscribeError(f"{Path(cmd[0]).name} failed: {tail}")
    return proc


def which(tool: str, hint: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise TranscribeError(f"{tool} not found. {hint}")
    return path


def duration_s(path: str) -> float:
    out = run([which("ffprobe", "Install ffmpeg."), "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", path]).stdout
    return float(out.strip())


def to_wav16k(src: str, workdir: Path) -> Path:
    """Extract/convert any audio or video input to 16 kHz mono PCM wav."""
    wav = workdir / "input16k.wav"
    run([which("ffmpeg", "Install ffmpeg."), "-y", "-v", "error", "-i", src, "-vn", "-ar", "16000",
         "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
    return wav


# ---------- engines ----------


def engine_whisper_cpp(wav: Path, model: str | None, language: str | None, workdir: Path) -> list[dict]:
    exe = shutil.which("whisper-cli") or shutil.which("whisper-cpp")
    if not exe:
        raise TranscribeError("whisper.cpp not found. Install it: brew install whisper-cpp")
    m = model or os.environ.get("WHISPER_MODEL") or str(default_whisper_cpp_model())
    if not Path(m).is_file():
        raise TranscribeError(f"model not found: {m}. See skills/transcribe/MODELS.md to fetch one")
    cmd = [exe, "-m", m, "-f", str(wav), "-oj", "-of", str(workdir / "wcpp")]
    if language:
        cmd += ["-l", language]
    run(cmd)
    data = json.loads((workdir / "wcpp.json").read_text(encoding="utf-8"))
    return [
        {"start": s["offsets"]["from"], "end": s["offsets"]["to"], "text": s["text"]}
        for s in data.get("transcription", [])
    ]


def engine_faster_whisper(wav: Path, model: str | None, language: str | None, workdir: Path) -> list[dict]:
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        raise TranscribeError("faster-whisper not installed. Install it: pip install faster-whisper") from None
    wm = WhisperModel(model or os.environ.get("WHISPER_MODEL") or DEFAULT_FASTER_WHISPER_MODEL,
                      compute_type="int8")
    segs, _info = wm.transcribe(str(wav), language=language)
    return [{"start": round(s.start * 1000), "end": round(s.end * 1000), "text": s.text if s.text.startswith(" ") else " " + s.text}
            for s in segs]


def engine_parakeet(wav: Path, model: str | None, language: str | None, workdir: Path) -> list[dict]:
    exe = which("parakeet-mlx", "Opt-in engine. Install it: pip install parakeet-mlx")
    cmd = [exe, str(wav), "--output-format", "json", "--output-dir", str(workdir)]
    if model:
        cmd += ["--model", model]
    run(cmd)
    out = workdir / (wav.stem + ".json")
    data = json.loads(out.read_text(encoding="utf-8"))
    return [{"start": round(s["start"] * 1000), "end": round(s["end"] * 1000), "text": " " + s["text"].strip()}
            for s in data.get("sentences", [])]


ENGINES = {"whisper-cpp": engine_whisper_cpp, "faster-whisper": engine_faster_whisper, "parakeet": engine_parakeet}


def auto_engine() -> str:
    return "whisper-cpp" if platform.system() == "Darwin" and platform.machine() == "arm64" else "faster-whisper"


# ---------- writers ----------


def stamp(ms: int, sep: str) -> str:
    h, rem = divmod(int(ms), 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, milli = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{milli:03d}"


def clean(text: str) -> str:
    return " ".join(text.split())


def write_txt(segs: list[dict]) -> str:
    return "\n".join(clean(s["text"]) for s in segs if clean(s["text"])) + "\n"


def write_srt(segs: list[dict]) -> str:
    blocks = []
    for i, s in enumerate((s for s in segs if clean(s["text"])), 1):
        blocks.append(f"{i}\n{stamp(s['start'], ',')} --> {stamp(s['end'], ',')}\n{clean(s['text'])}\n")
    return "\n".join(blocks)


def write_vtt(segs: list[dict]) -> str:
    cues = [f"{stamp(s['start'], '.')} --> {stamp(s['end'], '.')}\n{clean(s['text'])}\n"
            for s in segs if clean(s["text"])]
    return "WEBVTT\n\n" + "\n".join(cues)


def write_md(segs: list[dict], title: str, date: str, duration: float, credit: str | None) -> str:
    m, s = divmod(round(duration), 60)
    h, m = divmod(m, 60)
    body = " ".join(clean(x["text"]) for x in segs if clean(x["text"]))
    out = f"# {title}\n\n- Date: {date}\n- Duration: {h:d}:{m:02d}:{s:02d}\n\n{body}\n"
    if credit:
        out += f"\n---\n{credit}\n"
    return out


def write_json(segs: list[dict], model: str, language: str | None) -> str:
    """whisper.cpp `-oj` shape. video-ai's `retime --transcript` reads `transcription[].offsets` and `.text`."""
    return json.dumps(
        {
            "params": {"model": model, "language": language or "auto", "translate": False},
            "result": {"language": language or "auto"},
            "transcription": [
                {
                    "timestamps": {"from": stamp(s["start"], ","), "to": stamp(s["end"], ",")},
                    "offsets": {"from": int(s["start"]), "to": int(s["end"])},
                    "text": s["text"] if s["text"].startswith(" ") else " " + s["text"],
                }
                for s in segs
            ],
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"


# ---------- main ----------


def transcribe(src: str, out_dir: str | None, engine: str, model: str | None, language: str | None,
               formats: tuple[str, ...] = FORMATS) -> list[Path]:
    srcp = Path(src)
    if not srcp.is_file():
        raise TranscribeError(f"input not found: {src}")
    if engine not in ENGINES:
        raise TranscribeError(f"unknown engine {engine}; choose from {', '.join(ENGINES)}")
    dest = Path(out_dir) if out_dir else srcp.parent
    dest.mkdir(parents=True, exist_ok=True)
    stem = srcp.stem
    with tempfile.TemporaryDirectory(prefix="sound-ai-transcribe-") as td:
        work = Path(td)
        wav = to_wav16k(src, work)
        dur = duration_s(str(wav))
        segs = ENGINES[engine](wav, model, language, work)
    credit = PARAKEET_CREDIT if engine == "parakeet" else None
    if credit:
        print(credit, file=sys.stderr)
    date = dt.date.today().isoformat()
    renderers = {
        "txt": lambda: write_txt(segs),
        "md": lambda: write_md(segs, stem, date, dur, credit),
        "srt": lambda: write_srt(segs),
        "vtt": lambda: write_vtt(segs),
        "json": lambda: write_json(segs, model or engine, language),
    }
    written = []
    for fmt in formats:
        path = dest / f"{stem}.{fmt}"
        if path.resolve() == srcp.resolve():
            raise TranscribeError(f"{path} is the input file; choose another --out-dir")
        path.write_text(renderers[fmt](), encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", help="audio or video file")
    p.add_argument("--out-dir", help="default: next to the input")
    p.add_argument("--engine", choices=sorted(ENGINES), help="default: whisper-cpp on Apple silicon, else faster-whisper")
    p.add_argument("--model", help="whisper.cpp .bin path, faster-whisper model name, or parakeet model id")
    p.add_argument("--language", help="e.g. en; default: auto-detect")
    p.add_argument("--formats", default=",".join(FORMATS), help="comma list of txt,md,srt,vtt,json")
    a = p.parse_args(argv)
    formats = tuple(f.strip() for f in a.formats.split(",") if f.strip())
    try:
        bad = [f for f in formats if f not in FORMATS]
        if bad:
            raise TranscribeError(f"unknown format(s): {', '.join(bad)}")
        for path in transcribe(a.input, a.out_dir, a.engine or auto_engine(), a.model, a.language, formats):
            print(path)
    except TranscribeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
