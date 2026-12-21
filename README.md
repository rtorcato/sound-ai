<!-- brand-kit:banner:start -->
<picture>
  <source media="(max-width: 640px) and (prefers-color-scheme: light)" srcset="./brand/banner-mobile-light.png">
  <source media="(max-width: 640px)" srcset="./brand/banner-mobile.png">
  <source media="(prefers-color-scheme: light)" srcset="./brand/banner-light.png">
  <img src="./brand/banner.png" alt="Voices, transcripts and clean audio, produced by your agent." width="1600">
</picture>
<!-- brand-kit:banner:end -->

# sound-ai

Voices, transcripts and clean audio, produced by your agent. Agent skills for audio work, built for Claude and meant to work with any agent that reads `SKILL.md` skills.

**Docs: https://docs.torcato.dev/sound-ai/**

> **Planned.** No skill has shipped yet. Everything below describes planned behaviour from the [scope spike](https://github.com/rtorcato/sound-ai/issues/6), and nothing has been run or benchmarked. Each row flips to *shipped* when its code lands.

Sibling repos: [design-ai](https://github.com/rtorcato/design-ai), [video-ai](https://github.com/rtorcato/video-ai) and [print3d-ai](https://github.com/rtorcato/print3d-ai).

## Skills

| Skill | What it does | Default engine | Stage |
|---|---|---|---|
| [`transcribe`](https://docs.torcato.dev/sound-ai/docs/skills/transcribe) | Audio or video to text, SRT, VTT and segment-timed JSON | whisper.cpp (Mac), faster-whisper (CPU) | v1 |
| [`voice`](https://docs.torcato.dev/sound-ai/docs/skills/voice) | Text or a script file to speech | Kokoro-82M, macOS `say`, Piper (subprocess) | v1 |
| [`audio-cleanup`](https://docs.torcato.dev/sound-ai/docs/skills/audio-cleanup) | Denoise, loudness, trim silence, convert, measure | ffmpeg, RNNoise | v1 |
| [`ui-sounds`](https://docs.torcato.dev/sound-ai/docs/skills/ui-sounds) | Interface sounds built from tones, no model | procedural | v1 (preview page planned) |

Music, sound effects and stem separation are later. Most good weights for them are non-commercial or revenue-capped.

## Install

Needs [ffmpeg](https://ffmpeg.org/) and Python 3.10 or newer (the Python that ships with macOS is 3.9 and is too old).

As a Claude Code plugin:

```sh
/plugin marketplace add rtorcato/sound-ai
/plugin install sound-ai@sound-ai
```

With the skills CLI, for Claude and other agents that read `SKILL.md`:

```sh
npx skills add https://github.com/rtorcato/sound-ai
```

Add `--skill <name>` to install one skill, for example `--skill audio-cleanup`. Model downloads happen on first use.

From npm, to pin a version or vendor the skills into a project:

```sh
npm install --save-dev @rtorcato/sound-ai
```

The skills land in `node_modules/@rtorcato/sound-ai/skills/`, one folder per skill with its `SKILL.md` and `scripts/`.

## Optional: the `sound-ai` command

One command that lists and runs every script, and checks your machine before a job. It only forwards to the scripts in `skills/`, with their own arguments. The skills never need it: every `SKILL.md` works from a copied folder with no CLI installed.

```sh
uv tool install git+https://github.com/rtorcato/sound-ai   # or: pipx install git+https://github.com/rtorcato/sound-ai
sound-ai --help        # every subcommand, grouped by skill
sound-ai doctor        # Python, ffmpeg, the whisper engine, the voice engines; prints a fix for each missing one
sound-ai transcribe interview.m4a
sound-ai clean loudness take.wav --out take-loud.wav
sound-ai voice --text "Hello there." --out hello.wav
sound-ai ui-sounds generate --out sounds/
```

`doctor` exits 1 when something required is missing (Python 3.10+, ffmpeg, the whisper engine `transcribe` uses by default on your machine). Optional engines (Kokoro, macOS `say`, piper, Parakeet) show as "not set up" and don't fail it.

The command runs the scripts with its own Python, so a Python-package engine must be installed into it: for example `uv tool install --with faster-whisper git+https://github.com/rtorcato/sound-ai`. Kokoro can live in another environment; point `SOUND_AI_PYTHON` at it. From a checkout, `uv tool install .` does the same.

## Guides

- [Clean up a podcast episode](https://docs.torcato.dev/sound-ai/docs/guides/podcast-episode)
- [Voice notes to Markdown](https://docs.torcato.dev/sound-ai/docs/guides/voice-notes)
- [Narrate a video-ai video](https://docs.torcato.dev/sound-ai/docs/guides/narrate-video)

## Principles

- **Local first.** Defaults are local models with permissive licences. A hosted engine runs only when you name it.
- **Private by default.** Transcripts of private recordings stay on your machine.
- **Synthetic voices are labelled.** Voice cloning needs the speaker's consent, and never of a public figure.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The docs site lives in `apps/docs` (Docusaurus): `pnpm --filter @rtorcato/sound-ai-docs start`.

## Licence

[MIT](LICENSE)
