#!/usr/bin/env python3
"""voice: text or a script file to speech. Python 3.10+ and ffmpeg, stdlib only.

Engines:
  kokoro  Kokoro-82M (Apache-2.0). mlx-audio on Apple silicon, kokoro-onnx on CPU. The default.
  say     macOS `say`. Zero install, the fallback.
  piper   Piper, run as a separate process only (GPL-3.0; never vendored or linked).
  cmd     A user template with {text_file} and {out}.

Contract (video-ai `video-voice --engine-cmd`):
  voice.py --text-file F --out PATH   writes wav, aiff or mp3 (by extension), exits non-zero on failure.

Every voice is synthetic. The JSON summary on stdout says so, with the voice's licence.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit(f"{Path(__file__).name}: needs Python 3.10 or newer, found {sys.version_info.major}.{sys.version_info.minor}. Install a newer python3 (for example with brew install python) and run it again.")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_page  # noqa: E402  (sits next to this script)
# Vendored from py-common v0.2.0 (see scripts/check_vendored.py and the CI "test" job). Do not edit it.
from _vendor.py_common.dirs import cache_dir  # noqa: E402

FORMATS = {".wav", ".aiff", ".aif", ".mp3"}
ENGINES = ("auto", "kokoro", "say", "piper", "cmd")
SAY_WPM = 175  # macOS default speaking rate, scaled by --speed

KOKORO_LICENCE = "Apache-2.0 (Kokoro-82M weights)"
KOKORO_MLX_MODEL = "mlx-community/Kokoro-82M-bf16"
KOKORO_DEFAULT_VOICE = "af_heart"
# Kokoro v1.0 voices: first letter is the language, second the gender.
KOKORO_VOICES = {
    "a": ("American English", ["af_heart", "af_alloy", "af_aoede", "af_bella", "af_jessica", "af_kore",
                               "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky", "am_adam",
                               "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx",
                               "am_puck", "am_santa"]),
    "b": ("British English", ["bf_alice", "bf_emma", "bf_isabella", "bf_lily", "bm_daniel", "bm_fable",
                              "bm_george", "bm_lewis"]),
    "e": ("Spanish", ["ef_dora", "em_alex", "em_santa"]),
    "f": ("French", ["ff_siwis"]),
    "h": ("Hindi", ["hf_alpha", "hf_beta", "hm_omega", "hm_psi"]),
    "i": ("Italian", ["if_sara", "im_nicola"]),
    "j": ("Japanese", ["jf_alpha", "jf_gongitsune", "jf_nezumi", "jf_tebukuro", "jm_kumo"]),
    "p": ("Brazilian Portuguese", ["pf_dora", "pm_alex", "pm_santa"]),
    "z": ("Mandarin Chinese", ["zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi", "zm_yunjian",
                               "zm_yunxi", "zm_yunxia", "zm_yunyang"]),
}
# kokoro-onnx takes an espeak language code instead of mlx-audio's one-letter code.
ONNX_LANG = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "h": "hi", "i": "it", "j": "ja",
             "p": "pt-br", "z": "cmn"}

# Runs inside the Python that has the Kokoro backend installed (SOUND_AI_PYTHON), not this one,
# so voice.py itself stays stdlib only. argv: backend text_file out_wav voice speed lang
KOKORO_RUNNER = r"""
import sys, wave
backend, text_file, out, voice, speed, lang = sys.argv[1:7]
text = open(text_file, encoding="utf-8").read()
import numpy as np
if backend == "mlx":
    from mlx_audio.tts.utils import load_model
    model = load_model(sys.argv[7])
    chunks, sr = [], 24000
    for r in model.generate(text=text, voice=voice, speed=float(speed), lang_code=lang):
        chunks.append(np.asarray(r.audio, dtype=np.float32).reshape(-1))
        sr = getattr(r, "sample_rate", sr)
    audio = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
else:
    from kokoro_onnx import Kokoro
    k = Kokoro(sys.argv[7], sys.argv[8])
    audio, sr = k.create(text, voice=voice, speed=float(speed), lang=lang)
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
if audio.size == 0:
    sys.exit("kokoro produced no audio")
pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes()
with wave.open(out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(sr)); w.writeframes(pcm)
"""


class VoiceError(Exception):
    pass


def need(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise VoiceError(f"{tool} not found on PATH")
    return path


def run(cmd: list[str], stdin: str | None = None) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    except FileNotFoundError:
        raise VoiceError(f"{cmd[0]} not found") from None
    if proc.returncode != 0:
        err = proc.stderr.strip().splitlines()
        raise VoiceError(f"{Path(cmd[0]).name} failed: {err[-1] if err else f'exit {proc.returncode}'}")
    return proc


# ---- kokoro ------------------------------------------------------------------------------------

def kokoro_python() -> str:
    return os.environ.get("SOUND_AI_PYTHON") or sys.executable


def has_module(python: str, module: str) -> bool:
    try:
        return subprocess.run([python, "-c", f"import {module}"], capture_output=True).returncode == 0
    except OSError:
        return False


def onnx_files() -> tuple[Path, Path]:
    d = cache_dir("sound-ai") / "models" / "kokoro"
    model = Path(os.environ.get("KOKORO_ONNX_MODEL", d / "kokoro-v1.0.onnx"))
    voices = Path(os.environ.get("KOKORO_ONNX_VOICES", d / "voices-v1.0.bin"))
    return model, voices


def kokoro_backend(choice: str) -> str | None:
    """Return 'mlx' or 'onnx' if usable, else None. 'auto' prefers mlx on Apple silicon."""
    py = kokoro_python()
    apple = sys.platform == "darwin" and platform.machine() == "arm64"
    order = {"auto": (["mlx"] if apple else []) + ["onnx"], "mlx": ["mlx"], "onnx": ["onnx"]}[choice]
    for b in order:
        if b == "mlx" and has_module(py, "mlx_audio"):
            return "mlx"
        if b == "onnx" and has_module(py, "kokoro_onnx") and all(p.is_file() for p in onnx_files()):
            return "onnx"
    return None


KOKORO_HINT = (
    "Kokoro is not installed. On Apple silicon: `pip install mlx-audio 'misaki[en]'` plus spaCy's en_core_web_sm "
    "(the model downloads on first use). "
    "On CPU: `pip install kokoro-onnx` and put kokoro-v1.0.onnx and voices-v1.0.bin from "
    "https://github.com/thewh1teagle/kokoro-onnx/releases in ~/.cache/sound-ai/models/kokoro/ "
    "(or set KOKORO_ONNX_MODEL and KOKORO_ONNX_VOICES). Set SOUND_AI_PYTHON if it lives in another venv"
)


def kokoro(text_file: Path, raw: Path, voice: str | None, speed: float, backend: str) -> dict:
    b = kokoro_backend(backend)
    if not b:
        raise VoiceError(KOKORO_HINT)
    voice = voice or KOKORO_DEFAULT_VOICE
    lang = voice[0]
    if lang not in KOKORO_VOICES:
        raise VoiceError(f"unknown Kokoro voice {voice!r}; see --list-voices")
    if b == "mlx":
        extra = [KOKORO_MLX_MODEL]
        lang_arg = lang
    else:
        extra = [str(p) for p in onnx_files()]
        lang_arg = ONNX_LANG[lang]
    run([kokoro_python(), "-c", KOKORO_RUNNER, b, str(text_file), str(raw), voice, str(speed), lang_arg, *extra])
    return {"voice": voice, "backend": b, "licence": KOKORO_LICENCE}


def kokoro_voices() -> list[dict]:
    return [{"voice": v, "language": name, "licence": KOKORO_LICENCE}
            for name, vs in KOKORO_VOICES.values() for v in vs]


# ---- say ---------------------------------------------------------------------------------------

SAY_LICENCE = "Apple system voice (macOS licence)"


def say(text_file: Path, raw: Path, voice: str | None, speed: float) -> dict:
    cmd = [need("say"), "-o", str(raw), "-f", str(text_file), "-r", str(round(SAY_WPM * speed))]
    if voice:
        cmd += ["-v", voice]
    run(cmd)
    return {"voice": voice or "system default", "licence": SAY_LICENCE}


def say_voices() -> list[dict]:
    out = run([need("say"), "-v", "?"]).stdout
    voices = []
    for line in out.splitlines():
        m = re.match(r"^(.+?)\s+([a-z]{2,3}[_-][A-Za-z0-9]+)\s+#", line)
        if m:
            voices.append({"voice": m.group(1).strip(), "language": m.group(2), "licence": SAY_LICENCE})
    return voices


# ---- piper (subprocess only: GPL-3.0) ----------------------------------------------------------

def piper_dir() -> Path:
    return Path(os.environ.get("PIPER_VOICES", cache_dir("sound-ai") / "piper"))


def piper_licence(model: Path) -> str:
    """Read the licence from the voice's MODEL_CARD, then its .onnx.json; never guess."""
    card = model.parent / "MODEL_CARD"
    if card.is_file():
        for line in card.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.search(r"licen[cs]e\b\W*(.+)", line, re.I)
            if m and m.group(1).strip(" *:-"):
                return m.group(1).strip(" *:-")
    meta = Path(str(model) + ".json")
    if meta.is_file():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
        lic = data.get("license") or data.get("licence") or (data.get("dataset_info") or {}).get("license")
        if lic:
            return str(lic)
    return "unknown: check this voice's MODEL_CARD before publishing"


def piper_model(voice: str | None) -> Path:
    name = voice or os.environ.get("PIPER_MODEL")
    if not name:
        raise VoiceError("piper needs a voice: --voice NAME or a path to a .onnx voice (or set PIPER_MODEL)")
    p = Path(name)
    if p.suffix != ".onnx":
        # Same lookup as --list-voices: flat or one folder per voice.
        d = piper_dir()
        found = sorted(d.rglob(f"{name}.onnx")) if d.is_dir() else []
        p = found[0] if found else d / f"{name}.onnx"
    if not p.is_file():
        raise VoiceError(f"piper voice not found: {p}")
    return p


def piper(text: str, raw: Path, voice: str | None, speed: float) -> dict:
    model = piper_model(voice)
    exe = os.environ.get("PIPER_BIN") or need("piper")
    cmd = [exe, "--model", str(model), "--output_file", str(raw)]
    if speed != 1.0:
        cmd += ["--length_scale", f"{1 / speed:.3f}"]  # length_scale is the inverse of speed
    run(cmd, stdin=text)
    return {"voice": model.stem, "licence": piper_licence(model)}


def piper_voices() -> list[dict]:
    d = piper_dir()
    models = sorted(d.rglob("*.onnx")) if d.is_dir() else []
    return [{"voice": m.stem, "path": str(m), "licence": piper_licence(m)} for m in models]


# ---- cmd ---------------------------------------------------------------------------------------

def cmd_engine(template: str | None, text_file: Path, raw: Path) -> dict:
    if not template:
        raise VoiceError('--engine cmd needs --engine-cmd "tool {text_file} {out}"')
    if "{out}" not in template:
        raise VoiceError("--engine-cmd must contain {out}")
    run([a.format(text_file=text_file, out=raw) for a in shlex.split(template)])
    return {"voice": "user command", "licence": "set by your command; check it before publishing"}


# ---- main --------------------------------------------------------------------------------------

def pick_engine(name: str, backend: str) -> str:
    if name != "auto":
        return name
    if kokoro_backend(backend):
        return "kokoro"
    if shutil.which("say"):
        return "say"
    raise VoiceError(f"no voice engine available. {KOKORO_HINT}")


def read_text(args: argparse.Namespace) -> str:
    if args.text is not None:
        text = args.text
    elif args.text_file == "-":
        text = sys.stdin.read()
    else:
        p = Path(args.text_file)
        if not p.is_file():
            raise VoiceError(f"text file not found: {p}")
        text = p.read_text(encoding="utf-8")
    if not text.strip():
        raise VoiceError("nothing to say: the text is empty")
    return text


def synthesize(args: argparse.Namespace) -> dict:
    out = Path(args.out)
    if out.suffix.lower() not in FORMATS:
        raise VoiceError(f"--out must end in one of {', '.join(sorted(FORMATS))}")
    if args.speed <= 0:
        raise VoiceError("--speed must be above 0")
    text = read_text(args)
    engine = pick_engine(args.engine, args.backend)
    ffmpeg = need("ffmpeg")
    with tempfile.TemporaryDirectory(prefix="sound-ai-voice-") as td:
        txt = Path(td, "text.txt")
        txt.write_text(text, encoding="utf-8")
        raw = Path(td, "raw.aiff" if engine == "say" else "raw.wav")
        if engine == "kokoro":
            info = kokoro(txt, raw, args.voice, args.speed, args.backend)
        elif engine == "say":
            info = say(txt, raw, args.voice, args.speed)
        elif engine == "piper":
            info = piper(text, raw, args.voice, args.speed)
        else:
            info = cmd_engine(args.engine_cmd, txt, raw)
        if not raw.is_file() or raw.stat().st_size == 0:
            raise VoiceError(f"{engine} wrote no audio")
        out.parent.mkdir(parents=True, exist_ok=True)
        # Write next to the target, then rename, so a failure never leaves a half-written --out.
        tmp_out = out.with_name(f".{out.stem}.{os.getpid()}.tmp{out.suffix}")
        try:
            run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw), str(tmp_out)])
            os.replace(tmp_out, out)
        finally:
            tmp_out.unlink(missing_ok=True)
    return {"out": str(out), "engine": engine, **info, "synthetic": True}


def list_voices(engine: str, backend: str) -> list[dict]:
    if engine == "auto":
        engine = pick_engine(engine, backend)
    if engine == "kokoro":
        return kokoro_voices()
    if engine == "say":
        return say_voices()
    if engine == "piper":
        return piper_voices()
    raise VoiceError("the cmd engine has no voice list; your command picks the voice")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--text", help="text to speak")
    src.add_argument("--text-file", help="UTF-8 text file to speak; - reads stdin")
    p.add_argument("--out", help="output .wav, .aiff or .mp3")
    p.add_argument("--engine", choices=ENGINES, default="auto",
                   help="auto (default) uses Kokoro if installed, else macOS say")
    p.add_argument("--voice", help="engine voice name (see --list-voices); piper also takes a .onnx path")
    p.add_argument("--speed", type=float, default=1.0, help="1.0 is normal")
    p.add_argument("--backend", choices=("auto", "mlx", "onnx"), default="auto", help="Kokoro backend")
    p.add_argument("--engine-cmd", help='for --engine cmd: a template with {text_file} and {out}')
    p.add_argument("--list-voices", action="store_true", help="list the engine's voices with licences (JSON)")
    return p


# ---- compare and review: one line in several voices, judged by ear in review.html ---------------

MANIFEST = "voices.json"
AUDIO_EXT = (".wav", ".aiff", ".aif", ".mp3")


def file_stem(engine: str, voice: str) -> str:
    return f"{engine}-{re.sub(r'[^A-Za-z0-9_.-]+', '_', Path(voice).stem if voice.endswith('.onnx') else voice)}"


def voice_lang(engine: str, voice: str) -> str:
    if engine == "kokoro" and voice[:1] in KOKORO_VOICES:
        return KOKORO_VOICES[voice[0]][0]
    if engine == "say":
        try:
            for v in say_voices():
                if v["voice"] == voice or v["voice"].split(" (")[0] == voice:
                    return v["language"].replace("_", "-")
        except VoiceError:
            pass
    return ""


def compare(args: argparse.Namespace) -> dict:
    """Speak the same text with each ENGINE:VOICE into DIR, record them in DIR/voices.json."""
    out_dir = Path(args.out_dir)
    picks = []
    for item in (x.strip() for x in args.voices.split(",")):
        if not item:
            continue
        engine, _, voice = item.partition(":")
        if voice.startswith("-"):
            raise VoiceError(f"--voices: a voice name cannot start with '-', got {item!r}")
        if engine not in ("kokoro", "say", "piper") or not voice:
            raise VoiceError(f"--voices takes ENGINE:VOICE pairs with engine kokoro, say or piper, got {item!r}")
        picks.append((engine, voice))
    if not picks:
        raise VoiceError("--voices is empty")
    text = read_text(args)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for engine, voice in picks:
        f = f"{file_stem(engine, voice)}.wav"
        if any(r["f"] == f for r in rows):
            continue
        one = argparse.Namespace(text=text, text_file=None, out=str(out_dir / f), engine=engine, voice=voice,
                                 speed=args.speed, backend=args.backend, engine_cmd=None)
        res = synthesize(one)
        rows.append({"f": f, "engine": engine, "voice": res["voice"], "licence": res["licence"],
                     "lang": voice_lang(engine, voice), "synthetic": True})
    manifest = {"line": text.strip(), "speed": args.speed, "voices": rows}
    (out_dir / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def review(directory: Path) -> dict:
    """Page data for review.html: the voices in voices.json, then any other audio in DIR."""
    if not directory.is_dir():
        raise VoiceError(f"not a folder: {directory}")
    manifest = {}
    mp = directory / MANIFEST
    if mp.is_file():
        try:
            manifest = json.loads(mp.read_text(encoding="utf-8"))
        except ValueError as e:
            raise VoiceError(f"{mp}: not valid JSON ({e})") from None
    known = {r["f"]: r for r in manifest.get("voices", []) if isinstance(r, dict) and isinstance(r.get("f"), str)}
    files = sorted(p.name for p in directory.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXT
                   and not p.name.startswith("."))
    order = [f for f in known if f in files] + [f for f in files if f not in known]
    entries = []
    for f in order:
        r = known.get(f)
        if r is None:  # not from `compare`: guess ENGINE-VOICE from the name, and say the licence is unknown
            engine, _, voice = Path(f).stem.partition("-")
            if engine not in ("kokoro", "say", "piper") or not voice:
                engine, voice = "unknown", Path(f).stem
            r = {"engine": engine, "voice": voice, "lang": "",
                 "licence": "unknown: check it before publishing"}
        try:
            m = review_page.measure(directory / f)
        except review_page.ReviewError as e:
            raise VoiceError(str(e)) from None
        entries.append({"f": f, "engine": str(r.get("engine", "")), "voice": str(r.get("voice", "")),
                        "licence": str(r.get("licence", "")), "lang": str(r.get("lang", "")),
                        "synthetic": True, "bytes": (directory / f).stat().st_size, **m})
    if not entries:
        raise VoiceError(f"no .wav, .aiff or .mp3 files in {directory}")
    return review_page.page_data("voice", directory, entries, line=str(manifest.get("line", "")),
                                 speed=manifest.get("speed", 1.0))


def run_review_cmd(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="voice.py", description="Compare voices by ear in an offline review.html.")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare", help="speak one line in several voices into DIR, then write DIR/review.html")
    src = c.add_mutually_exclusive_group(required=True)
    src.add_argument("--text", help="text to speak")
    src.add_argument("--text-file", help="UTF-8 text file to speak; - reads stdin")
    c.add_argument("--voices", required=True, help="comma list of ENGINE:VOICE, e.g. say:Daniel,kokoro:af_heart")
    c.add_argument("--out-dir", required=True, help="folder for the takes, voices.json and review.html")
    c.add_argument("--speed", type=float, default=1.0)
    c.add_argument("--backend", choices=("auto", "mlx", "onnx"), default="auto", help="Kokoro backend")
    c.add_argument("--open", action="store_true", help="open the page in the default browser")
    r = sub.add_parser("review", help="rebuild DIR/review.html from the audio in DIR")
    r.add_argument("dir")
    r.add_argument("--open", action="store_true", help="open the page in the default browser")
    args = p.parse_args(argv)
    try:
        if args.cmd == "compare":
            compare(args)
            d = Path(args.out_dir)
        else:
            d = Path(args.dir)
        data = review(d)
        out = review_page.write(d, data, args.open)
        print(json.dumps({"review": str(out), "voices": [{k: v[k] for k in ("f", "engine", "voice", "licence")}
                                                         for v in data["v"]], "synthetic": True}, indent=2))
        print(f"synthetic voices: {len(data['v'])} takes; review page {out}", file=sys.stderr)
    except VoiceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("compare", "review"):
        return run_review_cmd(argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.list_voices:
            print(json.dumps(list_voices(args.engine, args.backend), indent=2))
            return 0
        if not args.out or (args.text is None and args.text_file is None):
            parser.error("give --text or --text-file, and --out")
        result = synthesize(args)
        print(json.dumps(result, indent=2))
        print(f"synthetic voice: {result['engine']} / {result['voice']} ({result['licence']})", file=sys.stderr)
    except VoiceError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
