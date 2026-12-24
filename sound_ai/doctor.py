"""`sound-ai doctor`: what the scripts need, checked up front instead of halfway through a job.

Engine detection is read from the scripts themselves (imported, never run), so the doctor and the
scripts agree on paths, env vars and defaults. Required checks fail the run; optional ones only
report "not set up".
"""
import importlib.util
import os
import shutil
import sys
from pathlib import Path

from .cli import skills_dir

MIN_PY = (3, 10)


def load(skill: str, script: str):
    """Import a skill script as a module, without running its main()."""
    path = skills_dir() / skill / "scripts" / script
    spec = importlib.util.spec_from_file_location(f"sound_ai_{skill.replace('-', '_')}_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check_python():
    ok = sys.version_info >= MIN_PY
    return ok, f"Python {sys.version.split()[0]}", f"install Python {MIN_PY[0]}.{MIN_PY[1]} or newer"


def check_ffmpeg():
    missing = [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
    if missing:
        return False, f"{', '.join(missing)} not on PATH", "brew install ffmpeg (macOS) or apt-get install ffmpeg (Debian/Ubuntu)"
    return True, shutil.which("ffmpeg"), ""


def whisper_cpp_status(t):
    exe = shutil.which("whisper-cli") or shutil.which("whisper-cpp")
    if not exe:
        return False, "whisper.cpp not on PATH", "brew install whisper-cpp"
    model = Path(os.environ.get("WHISPER_MODEL") or t.default_whisper_cpp_model())
    if not model.is_file():
        return False, f"whisper.cpp at {exe}, but no model at {model}", "fetch a model: see skills/transcribe/MODELS.md"
    return True, f"whisper.cpp at {exe}, model {model}", ""


def faster_whisper_status(_t):
    if importlib.util.find_spec("faster_whisper") is None:
        return (False, f"faster-whisper is not importable by {sys.executable}",
                "uv tool install --with faster-whisper <sound-ai source> (or pip install faster-whisper)")
    return True, "faster-whisper importable", ""


def check_whisper():
    """The engine `transcribe` uses by default on this machine."""
    t = load("transcribe", "transcribe.py")
    engine = t.auto_engine()
    ok, detail, fix = (whisper_cpp_status if engine == "whisper-cpp" else faster_whisper_status)(t)
    return ok, f"default engine {engine}: {detail}", fix


def check_parakeet():
    exe = shutil.which("parakeet-mlx")
    return (bool(exe), f"parakeet-mlx at {exe}" if exe else "parakeet-mlx not on PATH",
            "opt-in engine: pip install parakeet-mlx")


def check_kokoro():
    v = load("voice", "voice.py")
    b = v.kokoro_backend("auto")
    return (bool(b), f"Kokoro via {b} ({v.kokoro_python()})" if b else "Kokoro not installed", v.KOKORO_HINT)


def check_say():
    exe = shutil.which("say")
    return bool(exe), f"macOS say at {exe}" if exe else "say not on PATH (macOS only)", "macOS only; use Kokoro or piper elsewhere"


def check_piper():
    v = load("voice", "voice.py")
    exe = os.environ.get("PIPER_BIN") or shutil.which("piper")
    if not exe:
        return False, "piper not on PATH", "install piper and put voices in ~/.cache/sound-ai/piper (or set PIPER_BIN, PIPER_VOICES)"
    n = len(v.piper_voices())
    if not n:
        return False, f"piper at {exe}, but no voices in {v.piper_dir()}", "download a .onnx voice into that folder (or set PIPER_VOICES)"
    return True, f"piper at {exe}, {n} voice(s)", ""


# (name, check, required)
CHECKS = [
    ("python", check_python, True),
    ("ffmpeg", check_ffmpeg, True),
    ("whisper", check_whisper, True),
    ("parakeet", check_parakeet, False),
    ("kokoro", check_kokoro, False),
    ("say", check_say, False),
    ("piper", check_piper, False),
]


def run() -> int:
    bad = 0
    for name, fn, required in CHECKS:
        try:
            ok, detail, fix = fn()
        except Exception as e:  # a broken check must not hide the others
            ok, detail, fix = False, f"check failed: {e}", "report this as a sound-ai bug"
        if ok:
            status = "ok         "
        elif required:
            status = "MISSING    "
            bad += 1
        else:
            status = "not set up "
        print(f"{status}{name}: {detail}")
        if not ok:
            print(f"           fix: {fix}")
    print("all good" if not bad else f"{bad} required piece(s) missing")
    return 1 if bad else 0
