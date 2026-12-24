# sound-ai

Agent skills for audio and sound work: cleanup, transcription, voice, UI sounds. Sibling of [video-ai](https://github.com/rtorcato/video-ai) and [design-ai](https://github.com/rtorcato/design-ai).

## Where things live

- `skills/<name>/SKILL.md` plus `scripts/`: one folder per skill, kept flat (no category subfolders) so `npx skills add` finds every skill
- `tests/`: pytest suites and `tests/fixtures/` (tiny audio generated with ffmpeg: sine, noise)
- `apps/docs`: the Docusaurus docs site
- `scripts/check-skills.mjs`: enforces the rules below (`pnpm check:skills`)
- `scripts/check_vendored.py`: copied from py-common tag `v0.2.0`; CI runs it on each skill's `scripts/_vendor/py_common/`: `htmljson.py` in `voice` and `ui-sounds`, `dirs.py` (`cache_dir`) in `voice`, `audio-cleanup` and `transcribe`. Every vendored file comes from the one tag. To upgrade, copy the files from the new tag, change the pin in `ci.yml`, and keep the copies identical

## Rules

- Never commit model weights (`*.onnx`, `*.gguf`, `*.safetensors`, `*.bin`, `*.pt`), generated audio, keys or tokens. The one exception is the review-page demo under `apps/docs/static/demo/` (generated ui-sounds tones, approved in rtorcato/sound-ai#31)
- Local first. A hosted engine runs only when the user names it, with keys from the env or Keychain
- Every default model must have permissive weights. Non-commercial or revenue-capped models are opt-in only, and the reply names the licence
- Voice cloning only with the speaker's consent, never of a public figure, and the reply says the voice is synthetic
- Transcripts of private recordings stay local
- Each `SKILL.md` is under 500 lines, and skills sit flat under `skills/`
- CI never downloads models. Model paths are smoke-tested by hand on the M4, with the run recorded in the PR
- Branch from `main`, one issue per branch and PR. Squash merges only; the PR title is the commit subject
