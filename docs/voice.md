# ASTRO for Windows | Voice preview

Extract this branch in a separate folder. Keep awakening.py beside astro_voice.py.
The runtime reuses Session and the local Ollama adapter. It never imports the old Windows client.
Use Start ASTRO.cmd with the Windows Python launcher, Python 3.10+ including Tk,
English desktop speech recognition, a default mic and speakers, Windows PowerShell and
llama3.2:latest installed in Ollama. The runtime tries to start Ollama locally when needed.
Ollama can remain open after Quit.

Wait for Standby. Say “Hey Astro” alone and wait for “Yes?” before speaking.
Ask “Remember that the test color is copper.” Then ask “What color did I give you?”
After each reply you have roughly eight seconds to start talking. Say “Go to sleep”
to return to wake detection. Standby still uses the microphone. Mute stops the
speech process and clears the session on resume. Quit closes the client.
Minimize to keep listening. To opt into login launch after a successful test,
put a shortcut to Start ASTRO.cmd in shell:startup. Remove that shortcut to undo.

Recognition uses a local Windows grammar, then English dictation. Speech and listening
alternate. No interruption during speech, no permanent memory and no action execution.
Only recognized active requests and recent context are sent to loopback Ollama.
The client writes no recordings or transcripts. The model server has its own settings.

Test evidence: simulated voice flow, timeout, mute, failure recovery and model selection.
Windows audio, false activations, latency, launch at sign-in and real conversations are pending.

## Comparing speech and text

Heard displays the raw Windows transcript with its confidence score. Below 0.40
the request is skipped. This initial cutoff requires testing on your microphone.
Sent appears when a spoken W204 or C300 variant was normalized. If absent on
an accepted question, Heard is the input. Say "start over" to clear voice history.
The visible transcript stays on screen across mode changes until Quit.
Text stops the speech process and starts an independent conversation using
the same model settings. Voice starts another fresh session.
Use the same first question in each mode to compare recognition and model behavior.
