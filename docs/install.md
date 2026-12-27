# Install Alice

Alice is a small local program: HTML faces, a Python bridge, and Ollama
running the model on your own graphics card — AMD or NVIDIA. Nothing
leaves your machine after install.

1. Clone this repo and open the `workbench` folder.
2. Windows: double-click `install-alice.bat`. Linux: `./install-alice.sh`.
   Add `--check` first to see what it found — your card, its VRAM, and
   the starter model sized to it — without changing anything.
3. The installer copies Alice to `~/alice-workbench` and fetches what is
   missing, checksum-verified: Ollama (portable build, if absent), a
   starter model sized to your card, the sd.cpp Vulkan image engine, and
   a starter image model. `--no-fetch` copies only.
4. Start with `launch-alice.bat` / `./launch-alice.sh`, then open
   http://127.0.0.1:8081.

Your saves and password file are never overwritten by an install.
Choices the installer made live in `alice-config.json` in the install
folder; edit that file to change model, memory window, or image paths.
Environment variables (`ALICE_MODEL`, `ALICE_NUM_CTX`, `ALICE_NUM_GPU`,
`ALICE_SD_CLI`, `ALICE_SD_MODEL`) override the config file.
