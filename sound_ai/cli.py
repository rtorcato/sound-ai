"""`sound-ai`: one place to see and run the skill scripts.

Every subcommand forwards its arguments, untouched, to a script under skills/<skill>/scripts/.
Nothing here replaces a script, and no SKILL.md depends on this file.
"""
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple


class Command(NamedTuple):
    name: tuple  # words typed after `sound-ai`
    skill: str
    script: str  # file name under skills/<skill>/scripts/
    summary: str


COMMANDS = [
    Command(("voice",), "voice", "voice.py", "text to speech (--text/--text-file --out), or: compare | review"),
    Command(("transcribe",), "transcribe", "transcribe.py", "speech to text: .txt, .md, .srt, .vtt and .json"),
    Command(("clean",), "audio-cleanup", "clean.py", "measure | loudness | denoise | trim | fade | convert"),
    Command(("ui-sounds",), "ui-sounds", "ui_sounds.py", "procedural interface sounds: generate | check | review | list"),
]

# Scripts that are imported by the ones above, never run on their own. The completeness test
# requires every other script under skills/*/scripts/ to be reachable through COMMANDS.
# review_page.py backs `voice review` and `ui-sounds review`.
LIBRARY_SCRIPTS = {"review_page.py"}

SKILL_ORDER = ["voice", "transcribe", "audio-cleanup", "ui-sounds"]


def skills_dir() -> Path:
    """The bundled copy inside an installed wheel, else the repo's skills/ folder."""
    here = Path(__file__).resolve().parent
    for c in (here / "skills", here.parent / "skills"):
        if c.is_dir():
            return c
    raise SystemExit("sound-ai: cannot find the skills folder")


def script_path(cmd: Command) -> Path:
    return skills_dir() / cmd.skill / "scripts" / cmd.script


def help_text() -> str:
    lines = ["usage: sound-ai <command> [args...]", "",
             "Forwards to the skill scripts with their own arguments; run a command with --help for its usage.", ""]
    for skill in SKILL_ORDER:
        lines.append(f"{skill}:")
        for c in (c for c in COMMANDS if c.skill == skill):
            lines.append(f"  {' '.join(c.name):<14} {c.summary}")
        lines.append("")
    lines += ["setup:", f"  {'doctor':<14} check Python, ffmpeg, the whisper engine and the voice engines", ""]
    return "\n".join(lines)


def find(argv):
    for c in sorted(COMMANDS, key=lambda c: -len(c.name)):
        if tuple(argv[:len(c.name)]) == c.name:
            return c, argv[len(c.name):]
    return None, argv


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(help_text())
        return 0
    if argv[0] == "doctor":
        from .doctor import run
        return run()
    cmd, rest = find(argv)
    if cmd is None:
        print(f"sound-ai: unknown command {' '.join(argv[:2])!r}\n", file=sys.stderr)
        print(help_text(), file=sys.stderr)
        return 2
    try:
        return subprocess.call([sys.executable, str(script_path(cmd)), *rest])
    except KeyboardInterrupt:
        return 130
