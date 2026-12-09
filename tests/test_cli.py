"""The CLI only forwards; these keep the mapping complete and the forwarding honest."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sound_ai import cli, doctor  # noqa: E402


def test_every_script_is_reachable():
    targets = {(c.skill, c.script) for c in cli.COMMANDS}
    for path in sorted((ROOT / "skills").glob("*/scripts/*.py")):
        if path.name in cli.LIBRARY_SCRIPTS:
            continue
        assert (path.parent.parent.name, path.name) in targets, f"{path} has no sound-ai subcommand"


def test_every_target_exists():
    for c in cli.COMMANDS:
        assert cli.script_path(c).is_file(), c


def test_library_scripts_are_not_entry_points():
    for c in cli.COMMANDS:
        assert c.script not in cli.LIBRARY_SCRIPTS, c


def test_every_skill_is_listed():
    skills = {p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file()}
    assert set(cli.SKILL_ORDER) == skills


def test_help_lists_every_command():
    text = cli.help_text()
    for c in cli.COMMANDS:
        assert " ".join(c.name) in text
    assert "doctor" in text


def test_find_splits_command_and_args():
    c, rest = cli.find(["voice", "review", "dir"])
    assert (c.script, rest) == ("voice.py", ["review", "dir"])
    assert cli.find(["nope"])[0] is None


def test_forwards_arguments_and_exit_code():
    direct = subprocess.run([sys.executable, str(ROOT / "skills/ui-sounds/scripts/ui_sounds.py"), "list"],
                            capture_output=True, text=True)
    out = subprocess.run([sys.executable, "-m", "sound_ai", "ui-sounds", "list"],
                         capture_output=True, text=True, cwd=ROOT)
    assert (out.returncode, out.stdout) == (direct.returncode, direct.stdout)
    assert direct.returncode == 0


def test_forwards_failure_exit_code():
    direct = subprocess.run([sys.executable, str(ROOT / "skills/audio-cleanup/scripts/clean.py"), "nope"],
                            capture_output=True, text=True)
    out = subprocess.run([sys.executable, "-m", "sound_ai", "clean", "nope"],
                         capture_output=True, text=True, cwd=ROOT)
    assert out.returncode == direct.returncode != 0


def test_unknown_command_exits_2(capsys):
    assert cli.main(["nope"]) == 2


def test_help_exits_0(capsys):
    assert cli.main(["--help"]) == 0
    assert "usage: sound-ai" in capsys.readouterr().out


@pytest.fixture
def checks(monkeypatch):
    def use(*items):
        monkeypatch.setattr(doctor, "CHECKS", list(items))
    return use


def test_doctor_all_ok(checks, capsys):
    checks(("a", lambda: (True, "x", ""), True))
    assert doctor.run() == 0


def test_doctor_required_missing_fails(checks, capsys):
    checks(("a", lambda: (False, "x", "do this"), True))
    assert doctor.run() == 1
    out = capsys.readouterr().out
    assert "MISSING" in out and "fix: do this" in out


def test_doctor_optional_missing_passes(checks, capsys):
    checks(("a", lambda: (False, "x", "do this"), False))
    assert doctor.run() == 0
    assert "not set up" in capsys.readouterr().out


def test_doctor_broken_check_counts_as_missing(checks, capsys):
    def boom():
        raise RuntimeError("bad")
    checks(("a", boom, True), ("b", lambda: (True, "x", ""), True))
    assert doctor.run() == 1
    out = capsys.readouterr().out
    assert "check failed: bad" in out and "ok         b" in out


def test_doctor_real_checks_return_triples():
    # Runs the real detection (reads the scripts, never runs a model); results vary by machine.
    for name, fn, _ in doctor.CHECKS:
        ok, detail, fix = fn()
        assert isinstance(ok, bool) and detail, name
        assert ok or fix, name
