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
SYSTEM = (
    "You are ASTRO. You are speaking with Justin Nwajei, the engineering student "
    "who created ASTRO using a pretrained language model. He built the assistant "
    "application. There is no evidence he trained or modified the model weights. "
    "Keep identity details for relevant questions. Answer directly in natural language. "
    "Use dry humor sparingly. Skip greetings, repeated names and canned sign-offs. "
    "Base impressions on what the user actually said. Treat hypotheticals as such. "
    "You can reason over recent messages. You cannot call external functions or "
    "inspect the computer. Never claim to have taken an action."
)


def capability_question(prompt):
    import re
    text = " ".join(re.findall(r"[a-z0-9]+", prompt.lower()))
    return prompt.strip().lower() == "/tools" or bool(re.search(
        r"\b(?:(?:what|which) (?:custom |local |external )?(?:tools|functions|capabilities) "
        r"(?:can you|do you|are available to you|are connected|are enabled)|"
        r"(?:can you|are you able to|are you capable of|do you have access to) "
        r"(?:(?:access|accessing|use|using|call|calling|run|running) )?"
        r"(?:(?:my|the|your|any|custom|local|original|external) )*(?:functions|tools))\b", text))


def capabilities(prompt):
    answer = ("I can chat, but none of your custom functions are connected to this session. "
              "I can't see or call them. Type /inventory to list the Windows definitions locally.")
    if any(word in prompt.lower() for word in ("suggest", "recommend", "should i", "have me")):
        answer += " I'd start with a read-only system status check."
    return answer


def inventory(folder):
    import ast
    for name in ("astro_client.py", "voice_processing.py", "ai_processing.py"):
        try:
            tree = ast.parse((folder / name).read_bytes())
            names = sorted(node.name for node in ast.walk(tree)
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)))
            print(name, ", ".join(names) or "No functions")
        except (OSError, SyntaxError, ValueError, RecursionError) as exc:
            print(name, type(exc).__name__)
    print("Source definitions only. Nothing imported or enabled.")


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
        if capability_question(prompt):
            reply = capabilities(prompt)
        else:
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


def recover(root):
    import ast
    project = root / "Project ASTRO"
    model = root / MODEL
    files = [model]
    for client in ("windows", "linux", "macos_ios"):
        for name in ("astro_client.py", "voice_processing.py", "ai_processing.py"):
            files.append(project / "astro/clients" / client / name)
    for category in ("ai_queries", "email_operations", "file_operations",
                     "remote_operations", "system_commands"):
        files.append(project / "astro_datasets/basic" / f"astro_voice_{category}.json")
    for path in files:
        print(path.relative_to(root), end=": ", flush=True)
        try:
            size = path.stat().st_size
            if path == model:
                print(size, "bytes,", inspect_file(path))
            elif size > 32 * 1024**2:
                print("over 32 MiB, skipped")
            elif path.suffix == ".py":
                tree = ast.parse(path.read_bytes())
                funcs = [n for n in ast.walk(tree)
                         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                print(size, "bytes,", len(tree.body), "statements,", len(funcs), "functions")
            else:
                data = json.loads(path.read_bytes())
                if isinstance(data, list):
                    print(dataset_status(path))
                elif isinstance(data, dict):
                    print(len(data), "top-level keys, list lengths:",
                          [len(v) for v in data.values() if isinstance(v, list)][:10])
                else:
                    print("unexpected JSON type")
        except (OSError, SyntaxError, ValueError, RecursionError) as exc:
            print(type(exc).__name__)


def ollama(route, payload=None):
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/" + route, body,
                                 {"Content-Type": "application/json"})
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with client.open(req, timeout=120 if body else 5) as response:
        return json.loads(response.read(1048576))


def installed():
    return [m["name"] for m in ollama("tags")["models"]
            if not m.get("remote_host") and not m.get("remote_model")
            and "cloud" not in m["name"].lower() and "embed" not in m["name"].lower()]


def ollama_chat(name, messages):
    result = ollama("chat", {"model": name, "messages": messages, "stream": False,
                             "options": {"num_predict": 384}})
    return result["message"]["content"]


def check_identity(provider):
    session = Session(provider)
    for question in ("Who are you?", "Who am I? Give my full name.",
                     "Who created you?", "Does that mean I trained your model from scratch?",
                     "What did I build, then?"):
        print("Test>", question, flush=True)
        print("ASTRO>", session.ask(question), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--chat", action="store_true")
    parser.add_argument("--speak", action="store_true")
    parser.add_argument("--scan", nargs="?", const=Path.home(), type=Path,
                        help="Search filenames under your profile or a specified directory")
    parser.add_argument("--recover", action="store_true",
                        help="Inspect relocated files and list Ollama chat candidates")
    parser.add_argument("--ollama", action="store_true", help="Choose an installed model")
    parser.add_argument("--check-identity", action="store_true",
                        help="Run a short Ollama conversation in a separate session")
    args = parser.parse_args()
    if args.check_identity:
        args.ollama = True
    if args.recover:
        recover(Path(os.getenv("OneDrive") or Path.home() / "OneDrive")
                / "Desktop/Personal/Engineering/CODING")
    if args.recover or args.ollama:
        try:
            names = installed()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            sys.exit(f"Ollama unavailable ({type(exc).__name__}). Open Ollama and retry.")
        if not names:
            sys.exit("No local Ollama chat candidates found. No model imported.")
        for i, name in enumerate(names, 1):
            print(i, name)
        if not args.ollama:
            sys.exit()
        choice = input("Model number or Enter to quit: ").strip()
        if not choice:
            sys.exit()
        if choice not in {str(i) for i in range(1, len(names)+1)}:
            sys.exit("Invalid selection")
        selected = names[int(choice)-1]
        args.chat = True
        print("Type /exit to quit. Only enter non-sensitive test prompts.")
    if not args.chat:
        doctor(args.scan)
        if args.speak:
            speak("ASTRO online for a voice check.")
        sys.exit()
    session = Session(lambda m: ollama_chat(selected, m)) if args.ollama else Session()
    if args.check_identity:
        try:
            check_identity(session.provider)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            sys.exit(f"Identity check incomplete ({type(exc).__name__})")
        print("Review the replies above. Starting a fresh chat.")
    while True:
        try:
            line = input("Justin> ").strip()
            if line.lower() == "/inventory":
                inventory(Path(os.getenv("OneDrive") or Path.home() / "OneDrive")
                          / "Desktop/Personal/Engineering/CODING/Project ASTRO/astro/clients/windows")
                continue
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
            print("Check Ollama" if args.ollama else "Check port 8080", type(exc).__name__)
