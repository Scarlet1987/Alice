# Troubleshooting Alice

- **Replies are very slow.** Open http://127.0.0.1:8081/api/health and
  read `model_where`. If it says the model is running on CPU, check the
  GPU backend: AMD uses Vulkan (the launcher sets `OLLAMA_VULKAN=1` when
  install detected AMD), NVIDIA uses its CUDA driver — update the driver
  and relaunch.
- **Card not recognized.** Run `python hardware_id.py` in the workbench
  folder and paste its one line of JSON into an issue. That line is the
  whole report needed.
- **Out of memory / model will not load.** Your card size picks the
  starter model and memory window at install (see `alice-config.json`).
  A smaller model or shorter `num_ctx` in that file fits smaller cards.
- **Pictures unavailable.** The installer fetches the sd.cpp Vulkan
  engine and a starter image model into `image/` in the install folder.
  Rerun the installer to retry a failed download, or point
  `ALICE_SD_CLI` / `ALICE_SD_MODEL` at your own engine and model.
- **Ollama missing.** Rerun the installer; it fetches the portable
  Ollama build when no system Ollama is found. Or install Ollama from
  ollama.com and rerun.
