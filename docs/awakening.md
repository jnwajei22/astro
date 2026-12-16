# Operation Awakening | December 16–29, 2026

## First run

Save awakening.py into Downloads separately from any old checkout. Use Python 3.10+.
From Downloads run `py -3 awakening.py`. This reads hardware and known paths locally.
OneDrive may hydrate online-only files. The dataset check prints counts only.
Share the report after checking paths. Preserve nonempty scripts before any checkout.
A GGUF signature alone cannot verify model identity, completeness or prompt format.
Try `py -3 awakening.py --speak` for a Windows speech check.
No packages, keys, model or admin access needed for diagnostics.

For development run `python -m unittest discover -s tests -v` from the branch root.
For optional chat use a trusted local llama.cpp server with a verified chat model
and template, for example `llama-server -m "path/to/chat.gguf" --alias local --host 127.0.0.1 --port 8080`.
See [server manual](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
Use `py -3 awakening.py --chat --speak` on Windows or omit --speak for text.
Type /exit to quit. The last six exchanges stay in process memory and are sent
to the local server on each turn. Check the server's logging policy.
No microphone capture, shell tool, persistent chat log or autostart is enabled.

## Recovery findings

ASTRO main 7e732f3 contains scaffolding. The Windows entry point and server API main are empty.
The workflow installs absent manifests. This branch tests the standard-library bootstrap separately.
March 2025 records describe voice_processing → ai_processing → astro_client dispatch.
Check local copies for discovery, heartbeat and native actions before rebuilding.
Keep remote execution disabled until authorization and argument validation are tested.
The PRD places small models on clients and larger workloads on the server. Keep that boundary
behind Session's provider callable. The Pi NAS is an optional storage project.

AI Trainer 0b21849 moved Python under legacy-python alongside a React/Tauri UI with mock data.
Reuse the loader's input/output convention for evaluation. The trainer computes a character
checksum from generated text without a differentiable path to the model. GPU rental cannot fix it.
Benchmark held-out commands first. Only consider adapters after measuring mistakes and VRAM.
Historical model and dataset paths are in the probe. Neither artifact was verified locally.

## Acceptance ledger

Each row has a one-hour owner budget. Keep optional work behind the voice gates.

| Dec | Check | State |
|---|---|---|
|16|Run recovery, identify hardware and files, pass four bootstrap tests|Linux tests passed, PC pending|
|17|Two real model turns recall a supplied project name and recover from server outage|HTTP fixture only|
|18|Change formality and brevity, restart and verify both|Open|
|19|Hear three distinct replies and swap speech backends without changing Session|Windows adapter unverified|
|20|Transcribe at least 8 of 10 desk requests correctly and hear replies|Open|
|21|Wake on 9 of 10 attempts, no false wake in 30 quiet minutes, no capture while muted|Open|
|22|Complete three follow-ups on one wake, interrupt once and return to standby|Open|
|23|Retain approved preference after restart, forget on request, reject unapproved change|Open|
|24|Open one allowlisted app, reject unknown action and invalid arguments|Open|
|25|Find one known Gmail thread and draft locally without sending|Optional|
|26|Read one calendar event and restore a task after restart|Optional|
|27|Cite two retrieved sources and ignore embedded commands|Optional|
|28|Pass two login restarts and recover from audio disconnect without duplicate listeners|Open|
|29|Repeat wake → follow-up → speech → approved action three times, verify mute and restart, tag only after primary gates pass|Open|
