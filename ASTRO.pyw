import ctypes
import queue
import threading
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from astro_voice import Worker, Session, voice_chat, ensure_model

mutex = ctypes.windll.kernel32.CreateMutexW(None, False, 'Local\\ASTROVoice01')
if ctypes.windll.kernel32.GetLastError() == 183:
    ctypes.windll.user32.MessageBoxW(None, 'ASTRO is already running.', 'ASTRO', 0)
    raise SystemExit

root = tk.Tk()
root.title('ASTRO  |  Local conversation')
panel = ttk.Frame(root, padding=16)
panel.pack(fill='both', expand=True)
state = tk.StringVar()
ttk.Label(panel, textvariable=state, wraplength=480).pack(anchor='w', pady=6)
log = ScrolledText(panel, width=62, height=14, wrap='word', font=('Segoe UI', 11),
                   state='disabled', padx=10, pady=8)
log.pack(fill='both', expand=True)
ttk.Label(panel, text='Text mode mutes the mic. Switching modes starts a fresh conversation.').pack(pady=6)
entry = ttk.Entry(panel)
entry.pack(fill='x', pady=6)
events = queue.Queue()
worker = None
mode = None


def record(label, text):
    log.config(state='normal')
    log.insert('end', f'{label}   {text}\n\n')
    if int(log.index('end').split('.')[0]) > 200:
        log.delete('1.0', '30.0')
    log.see('end')
    log.config(state='disabled')


def switch(target):
    global worker, mode
    if worker:
        worker.cancel()
    mode = target
    current = Worker(lambda message: events.put((current, message)))
    worker = current
    entry.config(state='normal' if mode == 'Text' else 'disabled')
    send.config(state='normal' if mode == 'Text' else 'disabled')
    if mode == 'Voice':
        state.set('Starting voice')
        threading.Thread(target=current.run, daemon=True).start()
    elif mode == 'Text':
        current.session = Session(voice_chat)
        state.set('Text only - microphone off')
        entry.focus_set()
    else:
        state.set('Muted')
    record('Mode', target)


def submit(event=None):
    prompt = entry.get().strip()
    if mode != 'Text' or not prompt or str(entry['state']) == 'disabled':
        return
    entry.delete(0, 'end')
    entry.config(state='disabled')
    send.config(state='disabled')
    record('Typed', prompt)
    state.set('Thinking')
    def ask(current):
        try:
            ensure_model(current.stop)
            if not current.stop.is_set():
                current.status(('ASTRO', current.session.ask(prompt)))
        except Exception as exc:
            current.status(('Error', str(exc)))
        finally:
            current.status('Text only - microphone off')
    threading.Thread(target=ask, args=(worker,), daemon=True).start()


def refresh():
    while not events.empty():
        source, message = events.get()
        if source is worker:
            if isinstance(message, tuple):
                record(*message)
            else:
                state.set(message)
                if mode == 'Text':
                    entry.config(state='normal')
                    send.config(state='normal')
                    entry.focus_set()
    root.after(100, refresh)


def quit_voice():
    if worker:
        worker.cancel()
    root.destroy()


entry.bind('<Return>', submit)
for label in ('Voice', 'Text', 'Mute'):
    ttk.Button(panel, text=label, command=lambda name=label: switch(name)).pack(side='left')
send = ttk.Button(panel, text='Send', command=submit)
send.pack(side='right')
ttk.Button(panel, text='Quit', command=quit_voice).pack(side='right')
root.protocol('WM_DELETE_WINDOW', quit_voice)
switch('Voice')
refresh()
root.mainloop()
