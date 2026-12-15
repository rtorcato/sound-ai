---
"@rtorcato/sound-ai": patch
---

The review page for `voice` and `ui-sounds` now escapes its embedded data with `script_json`, vendored from py-common v0.1.0 (each skill keeps its own copy), so `>` and `&` are escaped as well as `<`.
