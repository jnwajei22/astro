# ASTRO voice auditions

The Windows preview continues to use its existing voice. This separate tool auditions original synthetic voices. It never opens the microphone or calls the chat model.

From the extracted branch, double-click voice/Audition.cmd. Requires the Windows Python launcher, a working Python installation and internet on first setup. Setup uses an isolated Python 3.12 environment, CUDA 12.8 PyTorch and Qwen3-TTS VoiceDesign. Close GPU-heavy programs before rendering. The model files alone use roughly 4.52 GB. Leave extra space for dependencies and caches. If setup fails, keep the error text. Windows CUDA performance is unverified.

A, B and C use one sentence sequence and different voice directions. The WAVs and JSON records are in %LOCALAPPDATA%\\ASTRO\\VoiceDesign\\auditions. Play each WAV before choosing a letter. X skips selection. Rendering again replaces the three candidates, and selecting again replaces the reference pair. Back up favorites first. Seeds alone cannot guarantee identical audio across machines.

If you already have the audition WAV and JSON files, unzip them together. From this folder run py -3 design.py --out "path-to-extracted-files" --pick B with your preferred letter. This needs no model or installation. It creates reference.wav and reference.json.

VoiceDesign invents a voice. Consistent playback of new replies needs a reference-conditioned synthesizer and a latency test. The selected sample is the input to that future stage. It does not change live speech yet.

Upstream model and code
- https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign
- https://github.com/QwenLM/Qwen3-TTS
