---
"@rtorcato/sound-ai": patch
---

`audio-cleanup`, `transcribe` and `voice` now take their cache folder from py-common's `cache_dir`, vendored from v0.2.0. An empty or relative `XDG_CACHE_HOME` now falls back to `~/.cache` instead of putting the cache in the folder the script was run from. With it unset or absolute, the paths are the same as before, so models already downloaded are not fetched again.
