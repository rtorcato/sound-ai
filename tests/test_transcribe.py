import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "skills" / "transcribe" / "scripts" / "transcribe.py"
spec = importlib.util.spec_from_file_location("transcribe", SCRIPT)
tr = importlib.util.module_from_spec(spec)
sys.modules["transcribe"] = tr
spec.loader.exec_module(tr)

SEGS = [
    {"start": 0, "end": 2500, "text": " Hello there."},
    {"start": 2500, "end": 3_723_004, "text": " Second   line\nwraps."},
]


@pytest.fixture
def stub_engine(monkeypatch):
    monkeypatch.setitem(tr.ENGINES, "whisper-cpp", lambda wav, model, language, work: list(SEGS))


def test_stamp():
    assert tr.stamp(3_723_004, ",") == "01:02:03,004"
    assert tr.stamp(0, ".") == "00:00:00.000"


def test_srt():
    out = tr.write_srt(SEGS)
    assert out.startswith("1\n00:00:00,000 --> 00:00:02,500\nHello there.\n")
    assert "2\n00:00:02,500 --> 01:02:03,004\nSecond line wraps.\n" in out


def test_vtt():
    out = tr.write_vtt(SEGS)
    assert out.startswith("WEBVTT\n\n00:00:00.000 --> 00:00:02.500\n")


def test_txt_and_md():
    assert tr.write_txt(SEGS) == "Hello there.\nSecond line wraps.\n"
    md = tr.write_md(SEGS, "talk", "2026-12-03", 3725.0, None)
    assert md.startswith("# talk\n\n- Date: 2026-12-03\n- Duration: 1:02:05\n\nHello there. Second line wraps.")


def test_json_matches_whisper_cpp_shape():
    data = json.loads(tr.write_json(SEGS, "m.bin", "en"))
    first = data["transcription"][0]
    assert set(first) == {"timestamps", "offsets", "text"}
    assert first["offsets"] == {"from": 0, "to": 2500}
    assert first["timestamps"] == {"from": "00:00:00,000", "to": "00:00:02,500"}
    assert first["text"] == " Hello there."
    assert data["result"]["language"] == "en"


def test_json_read_like_video_ai():
    # video-ai retime: seg["offsets"]["from"] / 1000 and seg.get("text")
    data = json.loads(tr.write_json(SEGS, "m", None))
    spans = [(s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000) for s in data["transcription"]]
    assert spans[0] == (0.0, 2.5)


def test_transcribe_writes_all_formats(sine_wav, tmp_path, stub_engine):
    paths = tr.transcribe(str(sine_wav), str(tmp_path / "out"), "whisper-cpp", None, "en")
    assert sorted(p.suffix for p in paths) == [".json", ".md", ".srt", ".txt", ".vtt"]
    assert all(p.is_file() for p in paths)
    assert re.search(r"Duration: 0:00:01", (tmp_path / "out" / "sine.md").read_text())


def test_video_input_extracts_audio(tmp_path, stub_engine):
    video = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-shortest", str(video)],
        check=True,
    )
    paths = tr.transcribe(str(video), None, "whisper-cpp", None, None, ("txt",))
    assert paths[0].read_text() == "Hello there.\nSecond line wraps.\n"


def test_formats_subset(sine_wav, tmp_path, stub_engine):
    paths = tr.transcribe(str(sine_wav), str(tmp_path), "whisper-cpp", None, None, ("srt",))
    assert [p.name for p in paths] == ["sine.srt"]


def test_parakeet_prints_credit(sine_wav, tmp_path, monkeypatch, capsys):
    monkeypatch.setitem(tr.ENGINES, "parakeet", lambda wav, model, language, work: list(SEGS))
    paths = tr.transcribe(str(sine_wav), str(tmp_path), "parakeet", None, None, ("md",))
    assert "CC-BY-4.0" in capsys.readouterr().err
    assert "CC-BY-4.0" in paths[0].read_text()


def test_errors(tmp_path, sine_wav):
    assert tr.main([str(tmp_path / "nope.wav")]) == 1
    assert tr.main([str(sine_wav), "--formats", "pdf"]) == 1


def test_missing_model_is_a_clear_error(sine_wav, tmp_path, monkeypatch):
    monkeypatch.setitem(tr.ENGINES, "whisper-cpp", tr.engine_whisper_cpp)
    real = tr.shutil.which
    monkeypatch.setattr(tr.shutil, "which", lambda t: "/bin/true" if t == "whisper-cli" else real(t))
    with pytest.raises(tr.TranscribeError, match="model not found"):
        tr.transcribe(str(sine_wav), str(tmp_path), "whisper-cpp", str(tmp_path / "no.bin"), None)
