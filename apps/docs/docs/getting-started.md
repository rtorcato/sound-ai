---
sidebar_position: 2
title: Install
---

# Install

:::caution Planned
No sound-ai skill has shipped yet. This page describes the planned behaviour, taken from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6). Nothing here has been run or benchmarked.
:::

## What you need

- [ffmpeg](https://ffmpeg.org/) on your `PATH`
- Python 3.10 or newer (the Python that ships with macOS is 3.9, too old)
- An agent that reads `SKILL.md` skills, such as Claude Code

Model downloads happen on first use, never in CI.

## Install the skills

Once skills ship, install them straight from GitHub:

```sh
npx skills add rtorcato/sound-ai
```

or one at a time:

```sh
npx skills add rtorcato/sound-ai --skill audio-cleanup
```

Each skill is a folder you can also copy on its own into your agent's skills directory.

## Or use the command line

The `sound-ai` command is optional. It lists and runs the skill scripts, and checks your setup before a job. Install it with [uv](https://docs.astral.sh/uv/) (or pipx; see the [CLI page](./cli.md)):

```sh
uv tool install git+https://github.com/rtorcato/sound-ai
```

Then run the setup check, which prints a `fix:` line under anything missing:

```sh
sound-ai doctor
```

Commands map one to one onto skills: `sound-ai voice`, `sound-ai transcribe`, `sound-ai clean` (audio-cleanup) and `sound-ai ui-sounds`. Run `sound-ai --help` to list them. The full reference is [The `sound-ai` command](./cli.md).

The skills never need the command. Each runs from a copied folder without it.

## Check your setup

```sh
ffmpeg -version
python3 --version
```

## Next

Pick a [guide](./guides/podcast-episode.md) or read a skill page, starting with [`audio-cleanup`](./skills/audio-cleanup.md).
