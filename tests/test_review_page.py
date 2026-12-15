"""The review page ships twice, once per skill, so each skill installs on its own. Keep the copies equal."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS = Path(__file__).parent.parent / "skills"
# htmljson.py is vendored from a py-common tag, once per skill; CI's check_vendored.py step
# compares it with that tag's manifest. Here we only make sure the two copies agree.
VENDORED = "scripts/_vendor/py_common/htmljson.py"
COPIES = ("assets/review.html", "scripts/review_page.py", VENDORED)


def test_copies_match():
    for rel in COPIES:
        a = (SKILLS / "ui-sounds" / rel).read_bytes()
        b = (SKILLS / "voice" / rel).read_bytes()
        assert a == b, f"skills/ui-sounds/{rel} and skills/voice/{rel} differ; copy one over the other"


def test_page_is_offline():
    html = (SKILLS / "voice" / "assets" / "review.html").read_text(encoding="utf-8")
    assert "/*__DATA__*/null" in html
    for needle in ("http://", "https://", "<link", "@import", "src=\"//"):
        assert needle not in html, f"review.html must not load anything from the network ({needle})"


def test_ffmpeg_measuring_is_locked_down():
    src = (SKILLS / "voice" / "scripts" / "review_page.py").read_text(encoding="utf-8")
    assert '"-protocol_whitelist", "file"' in src  # a playlist in an untrusted folder must not open other files
    assert 'f"file:{path}"' in src  # a name starting with "-" must not be read as an option


def test_notes_collapse_newlines():
    html = (SKILLS / "voice" / "assets" / "review.html").read_text(encoding="utf-8")
    assert "store.notes[v.f].trim()" not in html  # every note goes through oneLine()


def test_vendor_dirs_hold_only_what_ci_checks():
    # check_vendored.py flags any other .py file in the directory as UNLISTED, so this list
    # must match the files each skill's CI step names.
    expected = {
        "ui-sounds": ["htmljson.py"],
        "voice": ["dirs.py", "htmljson.py"],
        "audio-cleanup": ["dirs.py"],
        "transcribe": ["dirs.py"],
    }
    for skill, names in expected.items():
        found = sorted(p.name for p in (SKILLS / skill / "scripts" / "_vendor" / "py_common").rglob("*.py"))
        assert found == names, f"{skill}: {found}"


def test_review_page_has_no_hand_written_escaping():
    src = (SKILLS / "voice" / "scripts" / "review_page.py").read_text(encoding="utf-8")
    assert "script_json(data)" in src
    assert "json.dumps" not in src
    assert '.replace("<"' not in src


# Run in a fresh interpreter with only one skill folder copied somewhere else, the way
# `npx skills add` installs it. `-I` keeps the cwd and PYTHONPATH out of sys.path.
STANDALONE = """
import sys
sys.path.insert(0, sys.argv[1])
import review_page
from pathlib import Path
hostile = "</script><!-- & \\u2028 \u2028 \u2029 \u00e9"
data = review_page.page_data("%s", Path(sys.argv[2]), [{"f": "a.wav", "note": hostile}])
print(review_page.render(data))
"""


@pytest.mark.parametrize("skill", ["ui-sounds", "voice"])
def test_skill_runs_when_only_its_own_folder_is_installed(skill, tmp_path):
    installed = tmp_path / "installed" / skill
    shutil.copytree(SKILLS / skill, installed, ignore=shutil.ignore_patterns("__pycache__"))
    run = tmp_path / "run"
    run.mkdir()
    proc = subprocess.run(
        [sys.executable, "-I", "-c", STANDALONE % skill, str(installed / "scripts"), str(run)],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert proc.returncode == 0, proc.stderr
    page = proc.stdout
    template = (installed / "assets" / "review.html").read_text(encoding="utf-8")
    assert "/*__DATA__*/null" not in page
    assert "\\u003c/script\\u003e" in page  # the hostile note arrived escaped
    # Nothing from the note may add a closing tag, a comment opener or a raw line separator.
    assert page.count("</script>") == template.count("</script>")
    assert page.count("<!--") == template.count("<!--")
    assert "\u2028" not in page and "\u2029" not in page
