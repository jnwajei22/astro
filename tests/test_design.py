import json
import tempfile
from pathlib import Path
import unittest
import wave
from voice.design import TEXT, pick, validate


class DesignTest(unittest.TestCase):
    def test_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            wav = base / 'ASTRO-B.wav'
            with wave.open(str(wav), 'wb') as f:
                f.setparams((1, 2, 8000, 0, 'NONE', ''))
                f.writeframes(bytes([0, 1, 0, 255]) * 16000)
            wav.with_suffix('.json').write_text(json.dumps(dict(text=TEXT, profile='B')))
            pick(base, 'B')
            self.assertEqual((base/'reference.wav').read_bytes(), wav.read_bytes())
            self.assertEqual(validate(wav), 4)
            wav.with_suffix('.json').write_text(json.dumps(dict(text='wrong', profile='B')))
            with self.assertRaises(ValueError):
                pick(base, 'B')

    def test_silence(self):
        with tempfile.TemporaryDirectory() as directory:
            wav = Path(directory) / 'silent.wav'
            with wave.open(str(wav), 'wb') as f:
                f.setparams((1, 2, 8000, 0, 'NONE', ''))
                f.writeframes(bytes(64000))
            with self.assertRaises(ValueError):
                validate(wav)
