import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
import awakening as a


class Checks(unittest.TestCase):
    def test_files(self):
        with tempfile.TemporaryDirectory() as root:
            p = a.Path(root) / "dataset.json"
            self.assertEqual(a.inspect_file(p), "missing")
            p.write_text('[{"input":"hello","output":"hi"},{}]')
            self.assertTrue(a.inspect_file(p).startswith("1/2"))
            p.write_text("{")
            self.assertEqual(a.inspect_file(p), "JSONDecodeError")
            p = p.with_suffix(".gguf")
            p.write_bytes(b"GGUF")
            self.assertEqual(a.inspect_file(p), "GGUF signature")

    def test_history(self):
        s = a.Session(lambda messages: "reply")
        for i in range(10):
            s.ask(str(i))
        self.assertEqual(len(s.history), 12)
        self.assertEqual(s.history[0]["content"], "4")
        s.provider = lambda messages: None
        with self.assertRaises(ValueError):
            s.ask("bad")
        self.assertEqual(s.history[-1]["content"], "reply")

    def test_http(self):
        received = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                received.append((self.path, a.json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"choices":[{"message":{"content":"hi"}}]}')

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                s = a.Session(lambda m: a.local_chat(m, server.server_port))
                self.assertEqual(s.ask("first"), "hi")
                s.ask("second")
                self.assertEqual(received[-1][0], "/v1/chat/completions")
                self.assertEqual(received[-1][1]["messages"][1]["content"], "first")
            finally:
                server.shutdown()
                thread.join()

    @patch("awakening.powershell")
    def test_voice_input(self, ps):
        a.speak("$(example)")
        script, data = ps.call_args.args
        self.assertNotIn("$(example)", script)
        self.assertEqual(data, b"$(example)")
