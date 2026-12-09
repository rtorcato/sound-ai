"""The review page ships twice, once per skill, so each skill installs on its own. Keep the copies equal."""

from pathlib import Path

SKILLS = Path(__file__).parent.parent / "skills"
COPIES = ("assets/review.html", "scripts/review_page.py")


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
