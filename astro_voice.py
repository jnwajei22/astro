"""Local Windows voice loop. No client source files are executed."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
from awakening import Session, ollama, ollama_chat

MODEL = 'llama3.2:latest'
BRIDGE = Path(__file__).parent / 'clients/windows/speech.ps1'


def ensure_model(stop):
    for attempt in range(21):
        if stop.is_set():
            return
        try:
            names = [m['name'] for m in ollama('tags')['models']]
        except OSError:
            if attempt == 0:
                exe = shutil.which('ollama.exe')
                if not exe:
                    raise RuntimeError('Open Ollama, then retry.')
                env = dict(os.environ, OLLAMA_HOST='127.0.0.1:11434')
                subprocess.Popen([exe, 'serve'], env=env, creationflags=subprocess.CREATE_NO_WINDOW,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            if stop.wait(.5):
                return
        else:
            if MODEL not in names:
                raise RuntimeError('Missing local model ' + MODEL)
            return
    raise RuntimeError('Ollama did not start. Open Ollama and retry.')


class Speech:
    def __init__(self):
        self.process = subprocess.Popen(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', BRIDGE.read_text()],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding='utf-8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW)

    def close(self):
        if self.process.poll() is None:
            self.process.kill()

    def read(self):
        line = self.process.stdout.readline().rstrip('\r\n')
        if not line or line.startswith('ERROR '):
            raise RuntimeError(line or 'Windows speech stopped. Check microphone access and English speech.')
        return line

    def send(self, mode, text=''):
        self.process.stdin.write(json.dumps(dict(mode=mode, text=text)) + '\n')
        self.process.stdin.flush()
        return self.read()

    def listen(self, mode):
        result = self.send(mode)
        if not result.startswith('TEXT '):
            raise RuntimeError('Unexpected speech response')
        return result[5:].strip()

    def say(self, text):
        self.send('say', text)


def converse(speech, session, stop, status):
    active = False
    while not stop.is_set():
        status('Listening' if active else 'Standby - say Hey Astro')
        text = speech.listen('listen' if active else 'wake')
        if stop.is_set():
            break
        if not text:
            active = False
            continue
        if not active:
            active = True
            status('Awake')
            speech.say('Yes?')
            continue
        command = text.casefold().strip(' .?!,')
        if command in {'go to sleep', 'stand by', 'standby', 'stop listening'}:
            active = False
            continue
        if command in {'mute microphone', 'mute astro'}:
            return
        status('Thinking')
        try:
            reply = session.ask(text)
        except (OSError, ValueError, TypeError, KeyError, IndexError):
            reply = 'I could not reach the local model. Please try again.'
        if stop.is_set():
            break
        status('Speaking')
        speech.say(reply)


class Worker:
    def __init__(self, status):
        self.stop = threading.Event()
        self.status = status
        self.speech = None

    def cancel(self):
        self.stop.set()
        if self.speech:
            self.speech.close()

    def run(self):
        try:
            self.status('Connecting to Ollama')
            ensure_model(self.stop)
            if self.stop.is_set():
                return
            self.status('Starting Windows speech')
            self.speech = Speech()
            if self.stop.is_set():
                return
            if self.speech.read() != 'READY':
                raise RuntimeError('Windows speech failed to initialize.')
            session = Session(lambda messages: ollama_chat(MODEL, messages))
            converse(self.speech, session, self.stop, self.status)
            self.status('Muted')
        except Exception as exc:
            if not self.stop.is_set():
                self.status('Stopped - ' + str(exc))
        finally:
            self.cancel()
