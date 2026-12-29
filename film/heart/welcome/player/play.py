"""Play two local reels with the official TV program in the middle.

Run this in a folder prepared by heart.welcome.player.package.
This server reads only the named movies and player assets in that folder.
"""

import argparse
import mimetypes
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

FILES = (
    "index.html",
    "cinema.css",
    "cinema.js",
    "wall.png",
    "petal.jpg",
    "arrival.vtt",
    "return.vtt",
    "01 - Journey to the television.mp4",
    "03 - Invitation and return.mp4",
)


def interval(text, size):
    """Return a half-open byte interval for one HTTP media range."""
    if not text:
        return 0, size
    match = re.fullmatch(r"bytes=(\d{0,20})-(\d{0,20})", text.strip())
    if not match or not any(match.groups()):
        raise ValueError("Invalid range")
    a, b = match.groups()
    if not a:
        start, stop = max(0, size - int(b)), size
    else:
        start, stop = int(a), min(size, int(b) + 1) if b else size
    if start < 0 or start >= stop:
        raise ValueError("Outside media")
    return start, stop


class Viewer(BaseHTTPRequestHandler):
    """No directory index, uploads, logs or caching of private pictures."""

    def log_message(self, *_):
        pass

    def do_GET(self):
        try:
            self.reply(True)
        except (ConnectionResetError, BrokenPipeError, TimeoutError):
            pass

    def do_HEAD(self):
        self.reply(False)

    def reply(self, get):
        if self.headers.get("Host", "").lower() not in self.server.hosts:
            return self.send_error(403)
        if self.headers.get("Sec-Fetch-Site") == "cross-site" and (
            self.headers.get("Sec-Fetch-Mode") != "navigate"
        ):
            return self.send_error(403)
        page = unquote(urlsplit(self.path).path)
        name = "index.html" if page == "/" else page.removeprefix("/")
        if name not in FILES:
            return self.send_error(404)
        path = self.server.root / name
        if not path.is_file() or path.is_symlink():
            return self.send_error(404)
        with path.open("rb") as media:
            size = path.stat().st_size
            req = self.headers.get("Range")
            try:
                start, end = interval(req, size)
            except ValueError:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.send_response(206 if req else 200)
            if req:
                self.send_header("Content-Range", f"bytes {start}-{end - 1}/{size}")
            types = {".vtt": "text/vtt", ".js": "text/javascript", ".mp4": "video/mp4"}
            self.send_header("Content-Type", types.get(path.suffix) or mimetypes.guess_type(name)[0])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start))
            self.send_header("Cache-Control", "private, no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.end_headers()
            if get:
                media.seek(start)
                while start < end:
                    chunk = media.read(min(262144, end - start))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    start += len(chunk)


def app(folder, port=0):
    missing = [f for f in FILES if not (folder / f).is_file() or (folder / f).is_symlink()]
    if missing:
        raise FileNotFoundError("Keep these screening files together\n" + "\n".join(missing))
    server = ThreadingHTTPServer(("127.0.0.1", port), Viewer)
    server.root = folder
    server.hosts = {f"{host}:{server.server_port}" for host in ("127.0.0.1", "localhost")}
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--folder", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        with app(args.folder, args.port) as viewer:
            link = f"http://127.0.0.1:{viewer.server_port}/"
            print("One Petal", link, "\nPress Ctrl+C to finish.", flush=True)
            if not args.no_browser:
                webbrowser.open(link, new=2)
            viewer.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
