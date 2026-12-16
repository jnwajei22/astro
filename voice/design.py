"""ASTRO offline voice auditions. No microphone, Ollama, or network access."""
import argparse
import json
import os
from pathlib import Path
import shutil
import time
import wave

MODEL = 'Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign'
TEXT = ("The design works, Justin. There is one small problem. "
        "You've left no room for the person who's supposed to fix it.")
BRIEF = ("A mature British man in his mid fifties, a seasoned engineer from London. "
         "Speak in natural British English with clear articulation and a relaxed pace. "
         "A trusted colleague, understated and quietly confident. ")
PROFILES = {
    'A': (171, "A warm low baritone with a trace of gravel. Subtle South London vowels. "
               "Sound matter-of-fact, then let a little amusement slip into the last line."),
    'B': (283, "A mid-low, textured speaking voice with a more pronounced London accent. "
               "Brisk, conversational timing. A wry half-smile, dry and deadpan."),
    'C': (397, "A smooth, resonant lower voice, with a soft London accent. Thoughtful, "
               "measured delivery. Pause before the last sentence, then gently tease.")
}


def validate(path):
    with wave.open(str(path), 'rb') as f:
        duration = f.getnframes() / f.getframerate()
        if f.getnchannels() != 1 or not 3 <= duration <= 24:
            raise ValueError('Unexpected recording length or format')
        if not any(f.readframes(f.getnframes())):
            raise ValueError('Silent recording')
        return duration


def pick(folder, key):
    source = folder / f'ASTRO-{key}.wav'
    validate(source)
    details = source.with_suffix('.json')
    metadata = json.loads(details.read_text(encoding='utf8'))
    if metadata['profile'] != key or metadata['text'] != TEXT:
        raise ValueError('Reference metadata does not match')
    for item in [source, details]:
        shutil.copyfile(item, folder / ('reference' + item.suffix))
    print('Saved reference for future synthesis in', folder)


def generate(path, folder, keys):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    import onnxruntime
    onnxruntime.disable_telemetry_events()
    import torch
    import soundfile as sf
    from qwen_tts import Qwen3TTSModel
    if not (path / 'speech_tokenizer/model.safetensors').is_file():
        raise SystemExit('Run the setup first to download the model.')
    device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
    if device == 'cpu':
        torch.set_num_threads(min(4, os.cpu_count() or 1))
    dtype = torch.bfloat16 if device == 'cpu' or torch.cuda.is_bf16_supported() else torch.float16
    print('Loading on', device, flush=True)
    model = Qwen3TTSModel.from_pretrained(str(path.resolve()), device_map=device,
                                         dtype=dtype, attn_implementation='sdpa')
    folder.mkdir(parents=True, exist_ok=True)
    for key in keys:
        seed, style = PROFILES[key]
        output = folder / f'ASTRO-{key}.wav'
        print('Rendering', key, flush=True)
        start = time.monotonic()
        torch.manual_seed(seed)
        with torch.inference_mode():
            waves, rate = model.generate_voice_design(text=TEXT, language='English',
                                                       instruct=BRIEF + style, max_new_tokens=300)
        sf.write(str(output), waves[0], rate, subtype='PCM_16')
        seconds = validate(output)
        info = dict(profile=key, seed=seed, model=MODEL, text=TEXT, prompt=BRIEF + style,
                    sample_rate=rate, duration=seconds)
        output.with_suffix('.json').write_text(json.dumps(info, indent=2), encoding='utf8')
        print(output, round(seconds, 2), 'seconds, generated in', round(time.monotonic()-start, 1), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--model', type=Path, default=Path('model'))
    cli.add_argument('--out', type=Path, default=Path('auditions'))
    cli.add_argument('--pick', choices=PROFILES)
    cli.add_argument('--only', choices=PROFILES)
    args = cli.parse_args()
    if args.pick:
        pick(args.out, args.pick)
    else:
        generate(args.model, args.out, [args.only] if args.only else PROFILES)
