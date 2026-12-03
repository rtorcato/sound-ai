# Models

The script never downloads a whisper.cpp model for you. Fetch one by hand into `~/.cache/sound-ai/models/` and check the hash for anything you keep.

| Engine | Model | Licence | Notes |
|---|---|---|---|
| whisper.cpp | `ggml-large-v3-turbo.bin` (about 1.6 GB) | MIT (OpenAI Whisper weights) | Default on Apple silicon |
| whisper.cpp | `ggml-base.en.bin` (about 150 MB) | MIT | Small and fast, English only |
| faster-whisper | `small` (int8) | MIT | Default on CPU, downloaded on first use by the library |
| faster-whisper | `distil-large-v3.5` | MIT | More accurate, slower |
| parakeet-mlx | Parakeet TDT | CC-BY-4.0 | Opt-in; credit required |

whisper.cpp models, from the project's Hugging Face repo, pinned to a commit. Check the hash after the download:

```sh
mkdir -p ~/.cache/sound-ai/models && cd ~/.cache/sound-ai/models
curl -L -o ggml-large-v3-turbo.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-large-v3-turbo.bin
echo "1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69  ggml-large-v3-turbo.bin" | shasum -a 256 -c
```

That hash was checked on 2026-12-03 against both the downloaded file and the repo's published hash at that commit. Get hashes for other models from the same commit before using them.

**Not pinned:** `faster-whisper` and `parakeet-mlx` fetch their weights from Hugging Face themselves, by model name and at the latest revision. This skill does not pin or verify those downloads. Prefer whisper.cpp where that matters, or download a model yourself and pass its path with `--model`.

Model files are never committed (`*.bin` is git-ignored and `check-skills` rejects them).
