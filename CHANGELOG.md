# @rtorcato/sound-ai

## 0.1.0

### Minor Changes

- f99b960: First npm release: the `transcribe`, `voice`, `audio-cleanup` and `ui-sounds` skills, published as `@rtorcato/sound-ai`.

### Patch Changes

- a99d662: `audio-cleanup`, `transcribe` and `voice` now take their cache folder from py-common's `cache_dir`, vendored from v0.2.0. An empty or relative `XDG_CACHE_HOME` now falls back to `~/.cache` instead of putting the cache in the folder the script was run from. With it unset or absolute, the paths are the same as before, so models already downloaded are not fetched again.
- 2d0c5ad: Include `skills/*/assets/**` in the published files so the `review.html` page templates ship in the npm package.
- acfaf0c: The scripts now exit with a clear "needs Python 3.10 or newer" message on older Python (the stock macOS `python3` is 3.9) instead of a traceback, and the README, docs and every `SKILL.md` state the 3.10+ requirement.
- 465d6da: The review page for `voice` and `ui-sounds` now escapes its embedded data with `script_json`, vendored from py-common v0.1.0 (each skill keeps its own copy), so `>` and `&` are escaped as well as `<`.
