"""ASTRO recovery and opt-in local conversation. Python 3.10+."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

MODEL = "llama-pro-8b.Q4_K_M.gguf"
PROJECT = Path("Personal/Pet Projects/Coding/Project ASTRO/astro")
SYSTEM = "You are ASTRO, Justin's personal assistant. Be concise and conversational. You have no tools. Never claim you performed actions."


def dataset_status(path):
    if path.stat().st_size > 32 * 1024**2:
        return "found, exceeds 32 MiB inspection limit"
    with path.open(encoding="utf-8-sig") as f:
        rows = ([json.loads(s) for s in f if s.strip()]
                if path.suffix.lower() == ".jsonl" else json.load(f))
    if not isinstance(rows, list):
        return "expected a JSON array"
    valid = sum(isinstance(r, dict) and isinstance(r.get("input"), str)
                and bool(r["input"].strip()) and "output" in r and r["output"] is not None
                for r in rows)
    return f"{valid}/{len(rows)} rows match input/output structure"


def inspect_file(path):
    try:
        if path.suffix.lower() == ".gguf":
            with path.open("rb") as f:
                return "GGUF signature" if f.read(4) == b"GGUF" else "invalid signature"
        if path.suffix.lower() == ".py":
            return f"{path.stat().st_size} bytes"
        return dataset_status(path)
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError, RecursionError) as exc:
        return type(exc).__name__


def powershell(script, data=None):
    return subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                           "-Command", script], input=data, capture_output=True,
                          check=True, timeout=90).stdout.decode(errors="replace").strip()


def search(root):
    skipped = 0
    found = 0

    def error(_):
        nonlocal skipped
        skipped += 1

    print("Searching by filename only...", flush=True)
    for folder, dirs, names in os.walk(root, onerror=error):
        dirs[:] = [d for d in dirs if d.lower() not in
                   {".git", "node_modules", "venv", ".venv", "__pycache__"}
                   and not getattr(os.path, "isjunction", lambda p: False)(Path(folder) / d)]
        for name in names:
            key = name.lower()
            if (key.endswith(".gguf") or key in {"astro_client.py", "voice_processing.py",
                    "ai_processing.py", "training_template.csv"} or
                    (key.endswith((".json", ".jsonl", ".csv")) and
                     any(term in key for term in ("dataset", "astro", "training_data")))):
                found += 1
                print(Path(folder, name).relative_to(root))
    print(f"{found} candidates, {skipped} traversal errors")
    return found


def doctor(scan=None):
    print(platform.system(), platform.machine(), "Python", platform.python_version())
    if sys.platform == "win32":
        try:
            info = powershell("'CPU: ' + (Get-CimInstance Win32_Processor).Name; "
                              "'RAM GiB: ' + [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB); "
                              "(Get-CimInstance Win32_VideoController).Name")
            print(*info.splitlines(), sep="\n")
            if shutil.which("nvidia-smi"):
                print(subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total",
                                               "--format=csv"], timeout=10, text=True))
        except (OSError, subprocess.SubprocessError):
            print("Hardware probe incomplete")
    if scan is not None:
        for program in ("llama-server", "ollama"):
            print(program, "on PATH" if shutil.which(program) else "not on PATH")
        search(scan)
        return
    home = Path.home()
    roots = [home / "OneDrive", home]
    if os.getenv("OneDrive"):
        roots.insert(0, Path(os.environ["OneDrive"]))
    for root in dict.fromkeys(roots):
        desktop = root / "Desktop"
        repo = desktop / PROJECT
        for p in [desktop / "dataset.json", desktop / "dataset.jsonl",
                  repo / "shared/models/ai" / MODEL,
                  *(repo / "clients/windows" / name for name in
                    ("astro_client.py", "voice_processing.py", "ai_processing.py"))]:
            print(str(p).replace(str(home), "~"), inspect_file(p))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def local_chat(messages, port=8080):
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    body = json.dumps(dict(model="local", messages=messages, max_tokens=256)).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json"})
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with client.open(request, timeout=90) as response:
        return json.loads(response.read(1048576))["choices"][0]["message"]["content"]


class Session:
    def __init__(self, provider=local_chat):
        self.provider = provider
        self.history = []

    def ask(self, prompt):
        user = dict(role="user", content=prompt)
        reply = self.provider([dict(role="system", content=SYSTEM), *self.history, user])
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("empty reply")
        self.history = (self.history + [user, dict(role="assistant", content=reply)])[-12:]
        return reply


def speak(text):
    powershell("$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; "
               "$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
               "[Console]::InputEncoding=[Text.Encoding]::UTF8; "
               "$voice.Speak([Console]::In.ReadToEnd())", text.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chat", action="store_true")
    parser.add_argument("--speak", action="store_true")
    parser.add_argument("--scan", nargs="?", const=Path.home(), type=Path,
                        help="Search filenames under your profile or a specified directory")
    args = parser.parse_args()
    if not args.chat:
        doctor(args.scan)
        if args.speak:
            speak("ASTRO online for a voice check.")
        sys.exit()
    session = Session()
    while True:
        try:
            line = input("Justin> ").strip()
            if line == "/exit":
                break
            if not line:
                continue
            answer = session.ask(line)
            print("ASTRO>", answer)
            if args.speak:
                try:
                    speak(answer)
                except (OSError, subprocess.SubprocessError):
                    print("Windows speech unavailable. Continuing in text mode.")
                    args.speak = False
        except (KeyboardInterrupt, EOFError):
            break
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            print("Check local chat server on port 8080:", type(exc).__name__)
