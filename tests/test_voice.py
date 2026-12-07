"""voice: tests use stub engines (a fake `say`, `piper` and a `cmd` script). No model download."""

import json
import os
import shlex
import stat
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "skills" / "voice" / "scripts" / "voice.py"

# Writes a 0.3 s tone to the path after -o / --output_file / as the last arg, like a real engine.
STUB = """#!{py}
import subprocess, sys
args = sys.argv[1:]
log = {log!r}
if log:
    open(log, "a").write(" ".join(args) + "\\n")
if args[:2] == ["-v", "?"]:
    print("Albert              en_US    # Hello! My name is Albert.")
    print("Amélie              fr_CA    # Bonjour! Je m'appelle Amélie.")
    sys.exit(0)
if "--fail" in args:
    sys.exit("stub failed on purpose")
for flag in ("-o", "--output_file"):
    if flag in args:
        out = args[args.index(flag) + 1]
        break
else:
    out = args[-1]
if "--output_file" in args:
    sys.stdin.read()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                "-i", "sine=frequency=330:sample_rate=22050", "-t", "0.3", out], check=True)
"""


def make_stub(path: Path, log: Path | None = None) -> Path:
    path.write_text(STUB.format(py=sys.executable, log=str(log) if log else ""))
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


@pytest.fixture
def stubs(tmp_path, monkeypatch):
    if not subprocess.run(["which", "ffmpeg"], capture_output=True).returncode == 0:
        pytest.skip("ffmpeg not installed")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls.log"
    make_stub(bin_dir / "say", log)
    make_stub(bin_dir / "piper", log)
    tool = make_stub(tmp_path / "tts-tool", log)
    ffmpeg_dir = Path(subprocess.run(["which", "ffmpeg"], capture_output=True, text=True).stdout.strip()).parent
    env = {
        "PATH": f"{bin_dir}{os.pathsep}{ffmpeg_dir}{os.pathsep}/usr/bin{os.pathsep}/bin",
        "XDG_CACHE_HOME": str(tmp_path / "cache"),
        # A Python with no Kokoro backend, so `auto` falls back to say.
        "SOUND_AI_PYTHON": sys.executable,
        "HOME": str(tmp_path),
    }
    return {"env": env, "tool": tool, "log": log, "tmp": tmp_path}


def cli(stubs, *args, stdin=None):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True,
                          env=stubs["env"], input=stdin)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def text_file(stubs, text="Hello there."):
    p = stubs["tmp"] / "line.txt"
    p.write_text(text, encoding="utf-8")
    return p


@pytest.mark.parametrize("ext", ["wav", "aiff", "mp3"])
def test_say_writes_each_format(stubs, ext):
    out = stubs["tmp"] / f"o.{ext}"
    p = cli(stubs, "--engine", "say", "--text-file", text_file(stubs), "--out", out)
    assert p.returncode == 0, p.stderr
    assert duration(out) > 0.2
    summary = json.loads(p.stdout)
    assert summary["engine"] == "say" and summary["synthetic"] is True
    assert "synthetic voice" in p.stderr


def test_auto_falls_back_to_say_without_kokoro(stubs):
    out = stubs["tmp"] / "o.wav"
    p = cli(stubs, "--text", "Hi", "--out", out)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout)["engine"] == "say"


def test_say_voice_and_speed_are_passed(stubs):
    cli(stubs, "--engine", "say", "--text", "Hi", "--out", stubs["tmp"] / "o.wav", "--voice", "Albert", "--speed", 2)
    call = stubs["log"].read_text()
    assert "-v Albert" in call and "-r 350" in call


def test_kokoro_missing_is_a_clear_error(stubs):
    p = cli(stubs, "--engine", "kokoro", "--text", "Hi", "--out", stubs["tmp"] / "o.wav")
    assert p.returncode == 1
    assert "Kokoro is not installed" in p.stderr
    assert not (stubs["tmp"] / "o.wav").exists()


def test_cmd_engine_video_ai_template(stubs):
    out = stubs["tmp"] / "o.mp3"
    tmpl = f"{stubs['tool']} {{text_file}} {{out}}"
    p = cli(stubs, "--engine", "cmd", "--engine-cmd", tmpl, "--text-file", text_file(stubs), "--out", out)
    assert p.returncode == 0, p.stderr
    assert duration(out) > 0.2


def test_cmd_needs_out_placeholder(stubs):
    p = cli(stubs, "--engine", "cmd", "--engine-cmd", f"{stubs['tool']} {{text_file}}", "--text", "Hi",
            "--out", stubs["tmp"] / "o.wav")
    assert p.returncode == 1 and "{out}" in p.stderr


def test_engine_failure_exits_nonzero_and_leaves_no_output(stubs):
    out = stubs["tmp"] / "o.wav"
    p = cli(stubs, "--engine", "cmd", "--engine-cmd", f"{stubs['tool']} --fail {{out}}", "--text", "Hi", "--out", out)
    assert p.returncode == 1
    assert "failed" in p.stderr
    assert not out.exists()
    assert not list(stubs["tmp"].glob(".o.*"))


def test_video_ai_calls_us_through_engine_cmd(stubs):
    """Mirror video-voice's synth(): shlex.split the template, format each arg, expect {out} written."""
    out = stubs["tmp"] / "raw.wav"
    tmpl = f"{sys.executable} {SCRIPT} --engine say --text-file {{text_file}} --out {{out}}"
    argv = [a.format(text_file=text_file(stubs), out=out) for a in shlex.split(tmpl)]
    p = subprocess.run(argv, capture_output=True, text=True, env=stubs["env"])
    assert p.returncode == 0, p.stderr
    assert out.is_file() and duration(out) > 0.2


def test_stdin_text(stubs):
    out = stubs["tmp"] / "o.wav"
    p = cli(stubs, "--engine", "say", "--text-file", "-", "--out", out, stdin="From stdin.")
    assert p.returncode == 0, p.stderr


@pytest.mark.parametrize("args,msg", [
    (["--text", "   ", "--out", "o.wav"], "empty"),
    (["--text", "Hi", "--out", "o.ogg"], "--out must end"),
    (["--text-file", "missing.txt", "--out", "o.wav"], "not found"),
    (["--text", "Hi", "--out", "o.wav", "--speed", "0"], "--speed"),
])
def test_bad_input(stubs, args, msg):
    p = cli(stubs, "--engine", "say", *args)
    assert p.returncode == 1
    assert msg in p.stderr


def test_missing_args_is_usage_error(stubs):
    assert cli(stubs, "--text", "Hi").returncode == 2


def test_list_voices_say(stubs):
    p = cli(stubs, "--engine", "say", "--list-voices")
    assert p.returncode == 0, p.stderr
    voices = json.loads(p.stdout)
    assert [v["voice"] for v in voices] == ["Albert", "Amélie"]
    assert voices[1]["language"] == "fr_CA"


def test_list_voices_kokoro_has_licence(stubs):
    voices = json.loads(cli(stubs, "--engine", "kokoro", "--list-voices").stdout)
    assert any(v["voice"] == "af_heart" for v in voices)
    assert all(v["licence"].startswith("Apache-2.0") for v in voices)


def test_list_voices_cmd_is_an_error(stubs):
    assert cli(stubs, "--engine", "cmd", "--list-voices").returncode == 1


def piper_voice(stubs, card="License: CC BY 4.0\n"):
    d = stubs["tmp"] / "cache" / "sound-ai" / "piper" / "en_US-test-medium"
    d.mkdir(parents=True)
    (d / "en_US-test-medium.onnx").write_bytes(b"stub")
    if card:
        (d / "MODEL_CARD").write_text(card)
    return d


def test_piper_runs_as_subprocess_with_voice_licence(stubs):
    piper_voice(stubs)
    out = stubs["tmp"] / "p.wav"
    p = cli(stubs, "--engine", "piper", "--voice", "en_US-test-medium", "--text", "Hi", "--out", out)
    assert p.returncode == 0, p.stderr
    summary = json.loads(p.stdout)
    assert summary["licence"] == "CC BY 4.0"
    assert "--model" in stubs["log"].read_text()
    assert "--length_scale" not in stubs["log"].read_text()


def test_piper_lists_voices_and_flags_unknown_licence(stubs):
    piper_voice(stubs, card=None)
    voices = json.loads(cli(stubs, "--engine", "piper", "--list-voices").stdout)
    assert voices[0]["voice"] == "en_US-test-medium"
    assert voices[0]["licence"].startswith("unknown")


def test_piper_needs_a_voice(stubs):
    p = cli(stubs, "--engine", "piper", "--text", "Hi", "--out", stubs["tmp"] / "p.wav")
    assert p.returncode == 1 and "piper needs a voice" in p.stderr


# ---- compare and review (offline review.html) -------------------------------------------------

def page_data(html_path):
    import re
    m = re.search(r"^const D = (.*);$", html_path.read_text(encoding="utf-8"), re.M)
    return json.loads(m.group(1))


def test_compare_writes_takes_manifest_and_page(stubs):
    d = stubs["tmp"] / "run"
    p = cli(stubs, "compare", "--text", "Your export is ready.", "--voices", "say:Albert,say:Amélie,say:Albert",
            "--out-dir", d)
    assert p.returncode == 0, p.stderr
    res = json.loads(p.stdout)
    assert res["synthetic"] is True
    assert [v["f"] for v in res["voices"]] == ["say-Albert.wav", "say-Am_lie.wav"]  # the repeat is dropped
    man = json.loads((d / "voices.json").read_text(encoding="utf-8"))
    assert man["line"] == "Your export is ready."
    assert man["voices"][0]["lang"] == "en-US"
    data = page_data(d / "review.html")
    assert data["kind"] == "voice" and data["line"] == "Your export is ready."
    assert all(v["synthetic"] and v["licence"] for v in data["v"])
    assert 0.2 < data["v"][0]["dur"] < 0.4 and len(data["v"][0]["wf"]) == 96


def test_review_labels_unknown_files_and_escapes_the_line(stubs):
    d = stubs["tmp"] / "run"
    assert cli(stubs, "compare", "--text", "Hi.", "--voices", "say:Albert", "--out-dir", d).returncode == 0
    man = json.loads((d / "voices.json").read_text(encoding="utf-8"))
    man["line"] = "</script><script>alert(1)</script>"
    (d / "voices.json").write_text(json.dumps(man), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220", "-t", "0.5",
                    str(d / "take.mp3")], check=True)
    p = cli(stubs, "review", d)
    assert p.returncode == 0, p.stderr
    html = (d / "review.html").read_text(encoding="utf-8")
    assert html.count("</script>") == 1
    data = page_data(d / "review.html")
    assert data["line"] == man["line"]
    extra = data["v"][1]
    assert extra["f"] == "take.mp3" and extra["engine"] == "unknown" and extra["synthetic"] is True
    assert extra["licence"].startswith("unknown")


def test_review_errors_on_an_empty_folder(stubs):
    (stubs["tmp"] / "empty").mkdir()
    p = cli(stubs, "review", stubs["tmp"] / "empty")
    assert p.returncode == 1 and "no .wav" in p.stderr


def test_compare_rejects_bad_voice_pairs(stubs):
    p = cli(stubs, "compare", "--text", "Hi.", "--voices", "cmd:x", "--out-dir", stubs["tmp"] / "r")
    assert p.returncode == 1 and "ENGINE:VOICE" in p.stderr


def test_compare_rejects_a_voice_that_looks_like_a_flag(stubs):
    p = cli(stubs, "compare", "--text", "Hi.", "--voices", "say:-o", "--out-dir", stubs["tmp"] / "r")
    assert p.returncode == 1 and "cannot start with" in p.stderr
