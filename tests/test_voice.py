import threading
import unittest
from unittest.mock import Mock, patch
from astro_voice import Session, converse, ensure_model, MODEL


class Voice(unittest.TestCase):
    def test_follow_up_and_sleep(self):
        audio = Mock()
        audio.listen.side_effect = ['', 'Hey Astro', 'My car is blue', 'What color?',
                                    'Go to sleep.', 'Astro', '', 'Astro', 'Mute microphone']
        provider = Mock(side_effect=['Got it', 'Blue'])
        converse(audio, Session(provider), threading.Event(), lambda _: None)
        self.assertEqual([c.args[0] for c in audio.say.call_args_list],
                         ['Yes?', 'Got it', 'Blue', 'Yes?', 'Yes?'])
        self.assertEqual(provider.call_args.args[0][1]['content'], 'My car is blue')
        self.assertEqual([c.args[0] for c in audio.listen.call_args_list],
                         ['wake','wake','listen','listen','listen','wake','listen','wake','listen'])

    def test_mute_during_generation(self):
        stop = threading.Event()
        audio = Mock()
        audio.listen.side_effect = ['Astro', 'Hello']
        converse(audio, Session(lambda _: stop.set() or 'late answer'), stop, lambda _: None)
        audio.say.assert_called_once_with('Yes?')

    def test_retry(self):
        audio = Mock()
        audio.listen.side_effect = ['Astro', 'hello', 'hello', 'mute astro']
        session = Session(Mock(side_effect=[OSError(), 'Hello']))
        converse(audio, session, threading.Event(), lambda _: None)
        audio.say.assert_called_with('Hello')
        self.assertEqual(len(session.history), 2)

    @patch('astro_voice.ollama')
    def test_model(self, server):
        server.return_value = {'models':[{'name':MODEL}]}
        ensure_model(threading.Event())
        server.return_value = {'models':[]}
        with self.assertRaises(RuntimeError):
            ensure_model(threading.Event())
