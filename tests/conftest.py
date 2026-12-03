"""Shared fixtures: tiny audio generated with ffmpeg (sine, noise). Nothing is committed."""

import shutil
import subprocess

import pytest

FFMPEG = shutil.which("ffmpeg")


def _gen(path, source):
    subprocess.run(
        [FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", source, "-t", "1", str(path)],
        check=True,
    )
    return path


@pytest.fixture(scope="session")
def sine_wav(tmp_path_factory):
    if not FFMPEG:
        pytest.skip("ffmpeg not installed")
    return _gen(tmp_path_factory.mktemp("audio") / "sine.wav", "sine=frequency=440:sample_rate=16000")


@pytest.fixture(scope="session")
def noise_wav(tmp_path_factory):
    if not FFMPEG:
        pytest.skip("ffmpeg not installed")
    return _gen(tmp_path_factory.mktemp("audio") / "noise.wav", "anoisesrc=d=1:sample_rate=16000")
