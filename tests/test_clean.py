import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "skills" / "audio-cleanup" / "scripts" / "clean.py"
spec = importlib.util.spec_from_file_location("clean", SCRIPT)
clean = importlib.util.module_from_spec(spec)
sys.modules["clean"] = clean
spec.loader.exec_module(clean)


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def test_measure(sine_wav):
    m = clean.measure(str(sine_wav))
    assert m["sample_rate"] == 16000
    assert 0.9 < m["duration_s"] < 1.1
    assert m["integrated_lufs"] < 0


def test_loudness_hits_target(noise_wav, tmp_path):
    out = tmp_path / "n.wav"
    r = clean.loudness(str(noise_wav), str(out), -16.0)
    assert abs(r["after"] - -16.0) < 1.0


def test_loudness_preset_cli(sine_wav, tmp_path):
    out = tmp_path / "s.wav"
    p = cli("loudness", sine_wav, "--out", out, "--preset", "web")
    assert p.returncode == 0, p.stderr
    assert abs(clean.measure(str(out))["integrated_lufs"] - -14.0) < 1.0


def test_refuses_to_overwrite_input(sine_wav):
    p = cli("convert", sine_wav, "--out", sine_wav, "--rate", 8000)
    assert p.returncode == 1
    assert "never overwritten" in p.stderr


def test_missing_input(tmp_path):
    p = cli("measure", tmp_path / "nope.wav")
    assert p.returncode == 1


def test_convert_resample_and_format(sine_wav, tmp_path):
    out = tmp_path / "s.flac"
    clean.convert(str(sine_wav), str(out), 8000, 1)
    assert clean.probe(str(out))["sample_rate"] == 8000


def test_trim_removes_silence(sine_wav, tmp_path):
    def gen(path, src):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-t", "1", str(path)], check=True)

    quiet = tmp_path / "quiet.wav"
    gen(quiet, "anullsrc=r=16000:cl=mono")
    src = tmp_path / "padded.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(quiet), "-i", str(sine_wav), "-i", str(quiet),
         "-filter_complex", "[0][1][2]concat=n=3:v=0:a=1", str(src)],
        check=True,
    )
    out = tmp_path / "trimmed.wav"
    clean.trim(str(src), str(out), -50.0, 0.0, 0.1)
    assert clean.probe(str(out))["duration_s"] < clean.probe(str(src))["duration_s"] - 1.0


def test_fade_requires_a_duration(sine_wav, tmp_path):
    assert cli("fade", sine_wav, "--out", tmp_path / "f.wav").returncode == 1


def test_fade_runs(sine_wav, tmp_path):
    out = tmp_path / "f.wav"
    assert cli("fade", sine_wav, "--out", out, "--in", 0.1, "--out-seconds", 0.1).returncode == 0
    assert out.is_file()


def test_denoise_needs_model_file(sine_wav, tmp_path):
    p = cli("denoise", sine_wav, "--out", tmp_path / "d.wav", "--model", tmp_path / "missing.rnnn")
    assert p.returncode == 1
    assert "model not found" in p.stderr


def test_fetch_rejects_bad_hash_and_leaves_no_file(tmp_path):
    src = tmp_path / "src.rnnn"
    src.write_bytes(b"truncated")
    cache = tmp_path / "cache" / "bd.rnnn"
    with pytest.raises(clean.CleanError, match="SHA-256"):
        clean.fetch_rnnoise(cache, src.as_uri(), clean.RNNOISE_SHA256)
    assert not cache.exists()
    assert not list(cache.parent.glob("*.tmp"))


def test_fetch_accepts_matching_hash(tmp_path):
    src = tmp_path / "src.rnnn"
    src.write_bytes(b"model")
    cache = tmp_path / "cache" / "bd.rnnn"
    clean.fetch_rnnoise(cache, src.as_uri(), clean.sha256(src))
    assert cache.read_bytes() == b"model"


def test_corrupt_cache_is_replaced(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    bad = tmp_path / "sound-ai" / "bd.rnnn"
    bad.parent.mkdir()
    bad.write_bytes(b"truncated")
    monkeypatch.setattr(clean, "fetch_rnnoise", lambda c: c.write_bytes(b"fresh"))
    assert Path(clean.rnnoise_model(None)).read_bytes() == b"fresh"


def test_dash_prefixed_paths_are_not_options(sine_wav, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = cli("convert", sine_wav, "--out=-out.wav", "--rate", 8000)
    assert p.returncode == 0, p.stderr
    assert (tmp_path / "-out.wav").is_file()
    assert clean.safe("-x.wav") == "./-x.wav"
    assert clean.safe("x.wav") == "x.wav"


def test_download_failure_is_a_clean_error(tmp_path, monkeypatch):
    def boom(url, timeout):
        assert timeout == clean.DOWNLOAD_TIMEOUT_S
        raise TimeoutError("timed out")

    monkeypatch.setattr(clean.urllib.request, "urlopen", boom)
    with pytest.raises(clean.CleanError, match="download failed"):
        clean.fetch_rnnoise(tmp_path / "bd.rnnn")
    assert not list(tmp_path.iterdir())
