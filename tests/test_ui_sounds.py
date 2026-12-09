import hashlib
import importlib.util
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "skills" / "ui-sounds" / "scripts" / "ui_sounds.py"
spec = importlib.util.spec_from_file_location("ui_sounds", SCRIPT)
ui = importlib.util.module_from_spec(spec)
sys.modules["ui_sounds"] = ui
spec.loader.exec_module(ui)

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


@pytest.fixture(scope="module")
def wav_set(tmp_path_factory):
    out = tmp_path_factory.mktemp("ui")
    ui.generate(out, list(ui.SOUNDS), ["wav"], "soft", ui.DEFAULT_PEAK_DB)
    return out


@pytest.mark.parametrize("name", ui.SOUNDS)
def test_duration_within_limit(wav_set, name):
    rate, s = ui.read_wav(wav_set / f"{name}.wav")
    assert rate == ui.RATE
    assert 0.04 < len(s) / rate <= ui.MAX_DURATION_S[name]


@pytest.mark.parametrize("name", ui.SOUNDS)
def test_peak_level(wav_set, name):
    _, s = ui.read_wav(wav_set / f"{name}.wav")
    peak = 20 * math.log10(max(abs(v) for v in s))
    assert peak == pytest.approx(ui.DEFAULT_PEAK_DB, abs=0.1)


@pytest.mark.parametrize("name", ui.SOUNDS)
def test_no_click_at_edges(wav_set, name):
    _, s = ui.read_wav(wav_set / f"{name}.wav")
    assert abs(s[0]) < 0.01 and abs(s[-1]) < 0.01


@pytest.mark.parametrize("name", ui.SOUNDS)
def test_wav_size(wav_set, name):
    assert (wav_set / f"{name}.wav").stat().st_size <= ui.MAX_BYTES["wav"]


def test_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        ui.generate(d, ["tap"], ["wav"], "crisp", -6.0)
    assert hashlib.sha256((a / "tap.wav").read_bytes()).digest() == hashlib.sha256((b / "tap.wav").read_bytes()).digest()


def test_styles_differ(tmp_path):
    ui.generate(tmp_path, ["success"], ["wav"], "soft", -3.0)
    soft = (tmp_path / "success.wav").read_bytes()
    ui.generate(tmp_path, ["success"], ["wav"], "crisp", -3.0)
    assert soft != (tmp_path / "success.wav").read_bytes()


def test_peak_db_option(tmp_path):
    ui.generate(tmp_path, ["notify"], ["wav"], "soft", -12.0)
    _, s = ui.read_wav(tmp_path / "notify.wav")
    assert 20 * math.log10(max(abs(v) for v in s)) == pytest.approx(-12.0, abs=0.1)


@needs_ffmpeg
def test_all_formats_small(tmp_path):
    res = ui.generate(tmp_path, list(ui.SOUNDS), list(ui.FORMATS), "soft", -3.0)
    assert len(res) == len(ui.SOUNDS) * len(ui.FORMATS)
    for r in res:
        assert 0 < r["bytes"] <= ui.MAX_BYTES[r["format"]], r


def test_wav_only_leaves_no_other_files(tmp_path):
    ui.generate(tmp_path, ["tap", "error"], ["wav"], "soft", -3.0)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["error.wav", "tap.wav"]


@needs_ffmpeg
def test_ogg_only_removes_scratch_wav(tmp_path):
    ui.generate(tmp_path, ["tap"], ["ogg"], "soft", -3.0)
    assert [p.name for p in tmp_path.iterdir()] == ["tap.ogg"]


def test_cli_generate_and_check(tmp_path):
    p = cli("generate", "--out", tmp_path, "--formats", "wav")
    assert p.returncode == 0, p.stderr
    assert len(json.loads(p.stdout)) == 5
    c = cli("check", tmp_path)
    assert c.returncode == 0, c.stderr
    assert json.loads(c.stdout)["ok"] is True


def test_check_flags_too_long(tmp_path):
    ui.write_wav(tmp_path / "tap.wav", [0.5 * math.sin(i / 20) for i in range(ui.RATE)])  # 1 s tap
    rep = ui.check(tmp_path)
    assert not rep["ok"]
    assert any("tap" in p and "limit" in p for p in rep["problems"])
    assert cli("check", tmp_path).returncode == 1


def test_check_flags_hot_peak(tmp_path):
    ui.write_wav(tmp_path / "tap.wav", [0.99 * math.sin(i / 5) for i in range(2000)])
    assert any("peak" in p for p in ui.check(tmp_path)["problems"])


def test_unknown_sound_and_format(tmp_path):
    assert cli("generate", "--out", tmp_path, "--sounds", "boom", "--formats", "wav").returncode == 2
    assert cli("generate", "--out", tmp_path, "--formats", "flac").returncode == 2


def test_peak_db_must_leave_headroom(tmp_path):
    assert cli("generate", "--out", tmp_path, "--formats", "wav", "--peak-db", "0").returncode == 2


def test_check_empty_dir(tmp_path):
    assert cli("check", tmp_path).returncode == 2


# ---- review (offline review.html) -------------------------------------------------------------

def page_data(html_path):
    import re
    m = re.search(r"^const D = (.*);$", html_path.read_text(encoding="utf-8"), re.M)
    return json.loads(m.group(1))


def test_review_builds_a_sound_by_style_grid(tmp_path):
    for st in ("soft", "crisp"):
        ui.generate(tmp_path / st, list(ui.SOUNDS), ["wav"], st, ui.DEFAULT_PEAK_DB)
    p = cli("review", tmp_path)
    assert p.returncode == 0, p.stderr
    data = page_data(tmp_path / "review.html")
    assert data["kind"] == "ui-sounds"
    assert data["styles"] == ["soft", "crisp"] and data["sounds"] == list(ui.SOUNDS)
    assert data["formats"] == ["wav"]
    assert len(data["v"]) == 10
    tap = data["v"][0]
    assert tap["f"] == "soft/tap" and tap["fmts"]["wav"] > 0
    assert tap["peak"] == pytest.approx(ui.DEFAULT_PEAK_DB, abs=0.2)
    assert len(tap["wf"]) == 96 and max(tap["wf"]) == 1.0
    assert "__DATA__" not in (tmp_path / "review.html").read_text(encoding="utf-8")


@needs_ffmpeg
def test_review_measures_ogg_when_there_is_no_wav(tmp_path):
    ui.generate(tmp_path / "soft", ["tap"], ["ogg"], "soft", ui.DEFAULT_PEAK_DB)
    assert cli("review", tmp_path).returncode == 0
    data = page_data(tmp_path / "review.html")
    assert data["formats"] == ["ogg"] and data["v"][0]["dur"] > 0.04


def test_review_explains_a_flat_folder(wav_set):
    p = cli("review", wav_set)
    assert p.returncode == 2 and "DIR/<style>/" in p.stderr
