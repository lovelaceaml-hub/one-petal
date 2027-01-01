"""Check the local screening server, captions and fixed file allowlist."""

import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from .package import captions, stamp
from .play import FILES, app, interval


class TestScreening(unittest.TestCase):
    def test_byte_ranges(self):
        cases = {
            "bytes=0-0": (0, 1),
            "bytes=42-": (42, 81),
            "bytes=-5": (76, 81),
            "bytes=5-870": (5, 81),
            "bytes=-101": (0, 81),
            None: (0, 81),
        }
        for span, result in cases.items():
            self.assertEqual(interval(span, 81), result)
        for span in ("bytes=81-", "bytes=-0", "bytes=-", "bytes=7-4", "bytes=7-,8-", "not a range"):
            with self.assertRaises(ValueError):
                interval(span, 81)

    def test_timing(self):
        def make(tenth=96544):
            starts = [1 + i * 9000 for i in range(9)] + [tenth + i * 10000 for i in range(7)]
            return "\n\n".join(
                f"{j}\n{stamp(t)} --> {stamp(t+750)}\nCue {j}".replace(".", ",")
                for j, t in enumerate(starts, 1)
            )

        left, right = captions(make())
        self.assertEqual(9, left.count("-->"))
        self.assertEqual(7, right.count("-->"))
        self.assertIn("00:00:01.544 --> 00:00:02.294\nCue 10", right)
        self.assertIn("00:01:01.544", right)
        with self.assertRaises(ValueError):
            captions(make(95800))

    def test_local_only(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            for name in FILES:
                (folder / name).write_bytes(b"12345678")
            (folder / "other.txt").write_bytes(b"other")
            with app(folder) as httpd:
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    self.assertEqual(httpd.server_address[0], "127.0.0.1")
                    client = HTTPConnection("127.0.0.1", httpd.server_port, timeout=5)

                    def get(path, status, **headers):
                        client.request("GET", path, headers=headers)
                        response = client.getresponse()
                        self.assertEqual(response.status, status)
                        return response.read()

                    self.assertEqual(get("/", 200), b"12345678")
                    self.assertEqual(get("/arrival.vtt", 206, Range="bytes=3-5"), b"456")
                    get("/return.vtt", 416, Range="bytes=99-")
                    get("/", 403, Host="invalid")
                    get("/other.txt", 404)
                    get("/%2e%2e/other.txt", 404)
                    client.close()
                finally:
                    httpd.shutdown()
                    thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
