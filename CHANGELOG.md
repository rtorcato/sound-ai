# @rtorcato/sound-ai

## 0.1.0

### Minor Changes

- f99b960: First npm release: the `transcribe`, `voice`, `audio-cleanup` and `ui-sounds` skills, published as `@rtorcato/sound-ai`.

### Patch Changes

- 465d6da: The review page for `voice` and `ui-sounds` now escapes its embedded data with `script_json`, vendored from py-common v0.1.0 (each skill keeps its own copy), so `>` and `&` are escaped as well as `<`.
