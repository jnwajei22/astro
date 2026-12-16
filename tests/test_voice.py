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

    def test_normalization(self):
        from astro_voice import normalize
        for raw in ('W two oh four', 'double u two zero four', 'W 204'):
            self.assertEqual(normalize(raw), 'W204')
        self.assertEqual(normalize('Mercedes C three hundred.'), 'Mercedes C300.')
        self.assertEqual(normalize('see three people'), 'see three people')

    def test_low_score(self):
        from astro_voice import Speech
        audio = Speech.__new__(Speech)
        audio.send = Mock()
        audio.send.side_effect = ['TEXT Astro', 'OK', 'SCORE 0.2 nonsense', 'OK',
                                  'SCORE 0.9 W two oh four', 'OK', 'SCORE 1 mute astro']
        provider = Mock(return_value='OK')
        events = []
        converse(audio, Session(provider), threading.Event(), events.append)
        provider.assert_called_once()
        self.assertEqual(provider.call_args.args[0][-1]['content'], 'W204')
        self.assertIn(('Heard (0.20)', 'nonsense'), events)

    def test_reset(self):
        audio = Mock()
        audio.listen.side_effect = ['Astro','bad context','start over','Hi','mute astro']
        session = Session(lambda m: 'Okay')
        converse(audio, session, threading.Event(), lambda _: None)
        self.assertEqual(session.history[0]['content'], 'Hi')

    @patch('astro_voice.ollama')
    def test_voice_provider(self, api):
        from astro_voice import voice_chat
        api.return_value = {'message': {'content': 'OK'}}
        Session(voice_chat).ask('Hello')
        self.assertEqual(api.call_args.args[1]['options']['num_predict'], 128)
