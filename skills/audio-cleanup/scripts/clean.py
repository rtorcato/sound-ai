#!/usr/bin/env python3
"""audio-cleanup: measure, loudness, denoise, trim, fade, convert. Python 3.10+ and ffmpeg, stdlib only.

The input file is never overwritten. Every subcommand writes to --out.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit(f"{Path(__file__).name}: needs Python 3.10 or newer, found {sys.version_info.major}.{sys.version_info.minor}. Install a newer python3 (for example with brew install python) and run it again.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Vendored from py-common v0.2.0 (see scripts/check_vendored.py and the CI "test" job). Do not edit it.
from _vendor.py_common.dirs import cache_dir  # noqa: E402

PRESETS = {"web": -14.0, "podcast": -16.0}
TRUE_PEAK = -1.0
LRA = 11.0
# Pinned to a commit and checked against a hard-coded hash. Licence: the repository README
# (same commit) says the model files are not creative work and not subject to copyright.
RNNOISE_COMMIT = "3eee541a283fd3b8f81b85b1748e3b9ccbefa04d"
RNNOISE_URL = (
    f"https://raw.githubusercontent.com/GregorR/rnnoise-models/{RNNOISE_COMMIT}/"
    "beguiling-drafter-2018-08-30/bd.rnnn"
)
RNNOISE_SHA256 = "ae3f7411e1e6a884f839a4a145c394408398f09854dbc1216ee02faafc98a17b"
DOWNLOAD_TIMEOUT_S = 30


class CleanError(Exception):
    pass


def need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise CleanError(f"{tool} not found on PATH")
    return path


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise CleanError(f"{cmd[0]} failed: {proc.stderr.strip().splitlines()[-1] if proc.stderr.strip() else proc.returncode}")
    return proc


def safe(path: str) -> str:
    """Stop ffmpeg/ffprobe reading a path that starts with '-' as an option."""
    return f"./{path}" if path.startswith("-") else path


def check_paths(src: str, out: str) -> None:
    if not Path(src).is_file():
        raise CleanError(f"input not found: {src}")
    if Path(src).resolve() == Path(out).resolve():
        raise CleanError("--out must differ from the input; originals are never overwritten")


def ffmpeg(src: str, out: str, af: str | None = None, extra: list[str] | None = None) -> None:
    check_paths(src, out)
    cmd = [need("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error", "-i", safe(src)]
    if af:
        cmd += ["-af", af]
    cmd += extra or []
    cmd.append(safe(out))
    run(cmd)


def probe(src: str) -> dict:
    out = run(
        [need("ffprobe"), "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=sample_rate,channels:format=duration",
         "-of", "json", safe(src)]
    ).stdout
    data = json.loads(out)
    stream = data["streams"][0]
    return {
        "duration_s": round(float(data["format"]["duration"]), 3),
        "sample_rate": int(stream["sample_rate"]),
        "channels": int(stream["channels"]),
    }


def loudnorm_stats(src: str, i: float, tp: float, lra: float) -> dict:
    proc = run(
        [need("ffmpeg"), "-hide_banner", "-nostats", "-i", safe(src), "-af",
         f"loudnorm=I={i}:TP={tp}:LRA={lra}:print_format=json", "-f", "null", "-"]
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, re.S)
    if not m:
        raise CleanError("could not read loudnorm statistics")
    return json.loads(m.group(0))


def measure(src: str) -> dict:
    if not Path(src).is_file():
        raise CleanError(f"input not found: {src}")
    s = loudnorm_stats(src, -16.0, TRUE_PEAK, LRA)
    info = probe(src)
    return {
        "integrated_lufs": float(s["input_i"]),
        "true_peak_dbtp": float(s["input_tp"]),
        "lra": float(s["input_lra"]),
        **info,
    }


def target_from(args: argparse.Namespace) -> float:
    return args.target if args.target is not None else PRESETS[args.preset]


def loudness(src: str, out: str, target: float, tp: float = TRUE_PEAK, lra: float = LRA) -> dict:
    check_paths(src, out)
    s = loudnorm_stats(src, target, tp, lra)
    af = (
        f"loudnorm=I={target}:TP={tp}:LRA={lra}"
        f":measured_I={s['input_i']}:measured_TP={s['input_tp']}"
        f":measured_LRA={s['input_lra']}:measured_thresh={s['input_thresh']}"
        f":offset={s['target_offset']}:linear=true"
    )
    ffmpeg(src, out, af)
    return {"target_lufs": target, "before": float(s["input_i"]), "after": measure(out)["integrated_lufs"]}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_rnnoise(cache: Path, url: str = RNNOISE_URL, expected: str = RNNOISE_SHA256) -> None:
    """Download to a temp file, verify the hash, then atomically move into place."""
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_name(cache.name + f".{os.getpid()}.tmp")
    try:
        print(f"fetching RNNoise model to {cache}", file=sys.stderr)
        with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_S) as resp, open(tmp, "wb") as f:
            shutil.copyfileobj(resp, f)
        if sha256(tmp) != expected:
            raise CleanError("RNNoise model download failed its SHA-256 check; not using it")
        os.replace(tmp, cache)
    except OSError as e:  # URLError and timeouts are OSError subclasses
        raise CleanError(f"RNNoise model download failed: {e}") from e
    finally:
        tmp.unlink(missing_ok=True)


def rnnoise_model(path: str | None) -> str:
    if path:
        if not Path(path).is_file():
            raise CleanError(f"model not found: {path}")
        return path
    cache = cache_dir("sound-ai") / "bd.rnnn"
    if cache.is_file() and sha256(cache) != RNNOISE_SHA256:
        cache.unlink()  # corrupt or truncated earlier download
    if not cache.is_file():
        fetch_rnnoise(cache)
    return str(cache)


def denoise(src: str, out: str, model: str | None, mix: float) -> None:
    m = rnnoise_model(model).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    ffmpeg(src, out, f"arnndn=m='{m}':mix={mix}")


def trim(src: str, out: str, threshold_db: float, min_silence: float, keep: float) -> None:
    """Remove silence at the start, the end and in the middle (gaps over min_silence), keeping `keep` s."""
    af = (
        f"silenceremove=start_periods=1:start_threshold={threshold_db}dB:start_silence={keep},"
        f"areverse,silenceremove=start_periods=1:start_threshold={threshold_db}dB:start_silence={keep},areverse"
    )
    if min_silence > 0:
        af += (
            f",silenceremove=stop_periods=-1:stop_threshold={threshold_db}dB"
            f":stop_duration={min_silence}:stop_silence={keep}"
        )
    ffmpeg(src, out, af)


def fade(src: str, out: str, fade_in: float, fade_out: float) -> None:
    dur = probe(src)["duration_s"]
    parts = []
    if fade_in > 0:
        parts.append(f"afade=t=in:st=0:d={fade_in}")
    if fade_out > 0:
        parts.append(f"afade=t=out:st={max(dur - fade_out, 0):.3f}:d={fade_out}")
    if not parts:
        raise CleanError("give --in and/or --out-seconds")
    ffmpeg(src, out, ",".join(parts))


def convert(src: str, out: str, rate: int | None, channels: int | None) -> None:
    extra = []
    if rate:
        extra += ["-ar", str(rate)]
    if channels:
        extra += ["-ac", str(channels)]
    ffmpeg(src, out, None, extra)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("measure", help="integrated LUFS, true peak, LRA, duration, sample rate")
    s.add_argument("input")

    s = sub.add_parser("loudness", help="two-pass EBU R128 loudnorm (linear)")
    s.add_argument("input")
    s.add_argument("--out", required=True)
    s.add_argument("--preset", choices=sorted(PRESETS), default="podcast")
    s.add_argument("--target", type=float, help="integrated LUFS; overrides --preset")

    s = sub.add_parser("denoise", help="RNNoise via ffmpeg arnndn")
    s.add_argument("input")
    s.add_argument("--out", required=True)
    s.add_argument("--model", help="path to an .rnnn model; default is fetched once to the cache")
    s.add_argument("--mix", type=float, default=1.0, help="0..1 wet amount (default 1)")

    s = sub.add_parser("trim", help="trim silence")
    s.add_argument("input")
    s.add_argument("--out", required=True)
    s.add_argument("--threshold-db", type=float, default=-50.0)
    s.add_argument("--min-silence", type=float, default=0.0, help="also cut inner gaps longer than this (s); 0 = ends only")
    s.add_argument("--keep", type=float, default=0.2, help="silence to leave (s)")

    s = sub.add_parser("fade", help="fade in and/or out")
    s.add_argument("input")
    s.add_argument("--out", required=True)
    s.add_argument("--in", dest="fade_in", type=float, default=0.0)
    s.add_argument("--out-seconds", dest="fade_out", type=float, default=0.0)

    s = sub.add_parser("convert", help="resample / change channels / change format (by extension)")
    s.add_argument("input")
    s.add_argument("--out", required=True)
    s.add_argument("--rate", type=int)
    s.add_argument("--channels", type=int)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "measure":
            print(json.dumps(measure(args.input), indent=2))
        elif args.cmd == "loudness":
            print(json.dumps(loudness(args.input, args.out, target_from(args)), indent=2))
        elif args.cmd == "denoise":
            denoise(args.input, args.out, args.model, args.mix)
        elif args.cmd == "trim":
            trim(args.input, args.out, args.threshold_db, args.min_silence, args.keep)
        elif args.cmd == "fade":
            fade(args.input, args.out, args.fade_in, args.fade_out)
        elif args.cmd == "convert":
            convert(args.input, args.out, args.rate, args.channels)
    except CleanError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
