"""audio-cleanup, transcribe and voice take their cache folder from the vendored py-common `cache_dir`.

An empty or relative XDG_CACHE_HOME means "use ~/.cache" (the XDG spec), so the cache never lands in
whatever folder a script was run from. With it unset or absolute, the paths are the ones the scripts
always used, so nothing already downloaded is fetched again.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

SKILLS = Path(__file__).parent.parent / "skills"


def load(name, skill, script):
    spec = importlib.util.spec_from_file_location(name, SKILLS / skill / "scripts" / script)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("USERPROFILE", str(h))
    monkeypatch.delenv("PIPER_VOICES", raising=False)
    monkeypatch.chdir(tmp_path)
    return h


def paths(monkeypatch, tmp_path):
    """The cache-derived paths of the three scripts, for the current environment."""
    clean = load("sa_clean", "audio-cleanup", "clean.py")
    tr = load("sa_transcribe", "transcribe", "transcribe.py")
    voice = load("sa_voice", "voice", "voice.py")
    seen = {}

    def fake_fetch(cache):
        seen["rnnoise"] = cache
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(b"model")

    monkeypatch.setattr(clean, "fetch_rnnoise", fake_fetch)
    clean.rnnoise_model(None)
    return {
        "rnnoise": seen["rnnoise"],
        "whisper": tr.default_whisper_cpp_model(),
        "kokoro": voice.onnx_files()[0].parent,
        "piper": voice.piper_dir(),
    }


def expected(base):
    return {
        "rnnoise": base / "sound-ai" / "bd.rnnn",
        "whisper": base / "sound-ai" / "models" / "ggml-large-v3-turbo.bin",
        "kokoro": base / "sound-ai" / "models" / "kokoro",
        "piper": base / "sound-ai" / "piper",
    }


@pytest.mark.parametrize("value", ["", "cache", "./cache", "../cache"])
def test_empty_or_relative_xdg_cache_home_uses_home_cache(value, home, tmp_path, monkeypatch):
    # The relative folder must stay empty: the cache never lands in the working directory.
    (tmp_path / "cache").mkdir(exist_ok=True)
    monkeypatch.setenv("XDG_CACHE_HOME", value)
    assert paths(monkeypatch, tmp_path) == expected(home / ".cache")
    assert not list((tmp_path / "cache").iterdir())


def test_unset_xdg_cache_home_uses_home_cache(home, tmp_path, monkeypatch):
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    assert paths(monkeypatch, tmp_path) == expected(home / ".cache")


def test_absolute_xdg_cache_home_is_unchanged(home, tmp_path, monkeypatch):
    base = tmp_path / "xdg"
    monkeypatch.setenv("XDG_CACHE_HOME", str(base))
    assert paths(monkeypatch, tmp_path) == expected(base)


def test_piper_voices_still_wins(home, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("PIPER_VOICES", str(tmp_path / "voices"))
    assert paths(monkeypatch, tmp_path)["piper"] == tmp_path / "voices"
