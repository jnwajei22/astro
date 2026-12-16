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

    def test_scan(self):
        with tempfile.TemporaryDirectory() as root:
            p = a.Path(root) / "moved"
            p.mkdir()
            for name in ("OTHER.GGUF", "dataset_old.json", "astro_client.py", "other.txt"):
                (p / name).touch()
            self.assertEqual(a.search(root), 3)

    @patch("awakening.shutil.which", return_value=None)
    @patch("awakening.sys.platform", "win32")
    @patch("awakening.powershell", return_value="CPU: Test\r\nRAM GiB: 32\r\nGPU")
    def test_windows_lines(self, ps, which):
        import io
        with tempfile.TemporaryDirectory() as root, patch("sys.stdout", new_callable=io.StringIO) as out:
            a.doctor(a.Path(root))
            self.assertIn("CPU: Test\nRAM GiB: 32\nGPU", out.getvalue())

    @patch("awakening.ollama")
    def test_ollama(self, api):
        api.return_value = {"models": [{"name":"chat"}, {"name":"x:cloud"},
                                       {"name":"remote","remote_host":"example"}]}
        self.assertEqual(a.installed(), ["chat"])
        api.return_value = {"message":{"content":"hello"}}
        self.assertEqual(a.ollama_chat("chat", []), "hello")
        self.assertFalse(api.call_args.args[1]["stream"])

    def test_recovery(self):
        import io
        with tempfile.TemporaryDirectory() as root, patch("sys.stdout", new_callable=io.StringIO) as out:
            base = a.Path(root)
            (base / a.MODEL).write_bytes(b"GGUF")
            p = base / "Project ASTRO/astro/clients/windows"
            p.mkdir(parents=True)
            (p / "astro_client.py").write_text("raise RuntimeError()\ndef hello(): pass")
            d = base / "Project ASTRO/astro_datasets/basic"
            d.mkdir(parents=True)
            (d / "astro_voice_ai_queries.json").write_text('[{"input":"private","output":"ok"}]')
            a.recover(base)
            for item in ("GGUF signature", "1 functions", "1/1 rows", "FileNotFoundError"):
                self.assertIn(item, out.getvalue())
            self.assertNotIn("private", out.getvalue())

    @patch("awakening.ollama")
    def test_identity_on_every_turn(self, api):
        api.return_value = {"message": {"content": "Hello"}}
        for name in ("llama3.2:latest", "dolphin-llama3:latest"):
            session = a.Session(lambda messages: a.ollama_chat(name, messages))
            for question in ("Who are you?", "Who am I?"):
                session.ask(question)
                payload = api.call_args.args[1]
                self.assertEqual(payload["model"], name)
                first = payload["messages"][0]
                self.assertEqual(first["role"], "system")
                self.assertIn("Justin Nwajei", first["content"])
                self.assertIn("created ASTRO", first["content"])
                self.assertIn("pretrained language model", first["content"])

    @patch("builtins.print")
    def test_identity_probe_is_isolated(self, output):
        requests = []
        def provider(messages):
            requests.append(messages)
            return "test reply"
        live = a.Session(provider)
        a.check_identity(live.provider)
        self.assertEqual([len(m) for m in requests], [2, 4, 6, 8, 10])
        self.assertTrue(all("created ASTRO" in m[0]["content"] for m in requests))
        self.assertEqual(live.history, [])

    def test_capabilities(self):
        s = a.Session(lambda m: self.fail("Unexpected inference"))
        for q in ("/tools", "What functions can you call?",
                  "are you capable of accessing the functions i created that are at your disposal?"):
            self.assertIn("none of your custom functions", s.ask(q))
        self.assertFalse(a.capability_question("How do Python functions work?"))
        self.assertNotIn("You did, Justin", a.SYSTEM)

    def test_static_inventory(self):
        import io
        with tempfile.TemporaryDirectory() as folder, patch("sys.stdout", new_callable=io.StringIO) as out:
            p = a.Path(folder)
            (p / "astro_client.py").write_text("raise RuntimeError()\nasync def test_fn(): pass")
            a.inventory(p)
            self.assertIn("test_fn", out.getvalue())
            self.assertIn("FileNotFoundError", out.getvalue())
