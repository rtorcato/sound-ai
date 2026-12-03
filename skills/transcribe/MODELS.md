# Models

The script never downloads a whisper.cpp model for you. Fetch one by hand into `~/.cache/sound-ai/models/` and check the hash for anything you keep.

| Engine | Model | Licence | Notes |
|---|---|---|---|
| whisper.cpp | `ggml-large-v3-turbo.bin` (about 1.6 GB) | MIT (OpenAI Whisper weights) | Default on Apple silicon |
| whisper.cpp | `ggml-base.en.bin` (about 150 MB) | MIT | Small and fast, English only |
| faster-whisper | `small` (int8) | MIT | Default on CPU, downloaded on first use by the library |
| faster-whisper | `distil-large-v3.5` | MIT | More accurate, slower |
| parakeet-mlx | Parakeet TDT | CC-BY-4.0 | Opt-in; credit required |

whisper.cpp models, from the project's Hugging Face repo:

```sh
mkdir -p ~/.cache/sound-ai/models
curl -L -o ~/.cache/sound-ai/models/ggml-large-v3-turbo.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo.bin
```

Model files are never committed (`*.bin` is git-ignored and `check-skills` rejects them).
