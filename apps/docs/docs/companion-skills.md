---
sidebar_position: 11
title: Companion skills
---

# Companion skills

Two third-party skills that pair well with sound-ai. We list them; we don't ship, vendor or install them.

:::warning Not screened by us, review before installing
These skills are written by someone else and **we have not screened them**. Read the source before you install anything. Both depend on [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) by the same author, which our security review passed with edits: install it from a pinned commit, not through `npx` or an unpinned plugin install. Review is not a sign-off on the two skills below.
:::

- **[audio-production-skill](https://github.com/kajisho5/audio-production-skill)** runs typed audio operation graphs deterministically through ffmpeg-skill.
- **[transcription-skill](https://github.com/kajisho5/transcription-skill)** transcribes speech in audio and video locally with faster-whisper into validated transcripts. It is an alternative to our own [`transcribe`](skills/transcribe.md).
