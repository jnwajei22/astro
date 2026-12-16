import ctypes
import queue
import threading
import tkinter as tk
from tkinter import ttk
from astro_voice import Worker

mutex = ctypes.windll.kernel32.CreateMutexW(None, False, 'Local\\ASTROVoice01')
if ctypes.windll.kernel32.GetLastError() == 183:
    ctypes.windll.user32.MessageBoxW(None, 'ASTRO is already running.', 'ASTRO', 0)
    raise SystemExit

root = tk.Tk()
root.title('ASTRO  |  Local voice')
panel = ttk.Frame(root, padding=18)
panel.pack(fill='both', expand=True)
state = tk.StringVar()
ttk.Label(panel, textvariable=state, wraplength=350, width=46).pack(pady=8)
events = queue.Queue()
worker = None


def toggle():
    global worker
    if worker and not worker.stop.is_set():
        worker.cancel()
        worker = None
        state.set('Muted')
        button.config(text='Resume')
    else:
        current = Worker(lambda message: events.put((current, message)))
        worker = current
        button.config(text='Mute')
        threading.Thread(target=current.run, daemon=True).start()


def refresh():
    while not events.empty():
        source, message = events.get()
        if source is worker:
            state.set(message)
            if message == 'Muted' or message.startswith('Stopped'):
                button.config(text='Resume')
    root.after(100, refresh)


def quit_voice():
    if worker:
        worker.cancel()
    root.destroy()


button = ttk.Button(panel, command=toggle)
button.pack(side='left')
ttk.Button(panel, text='Quit', command=quit_voice).pack(side='right')
root.protocol('WM_DELETE_WINDOW', quit_voice)
toggle()
refresh()
root.mainloop()
