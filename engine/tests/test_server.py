"""Server tests with the engine replaced by a stub (no network)."""
import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import server  # noqa: E402
from transitpulse.engine import Answer  # noqa: E402


class StubEngine:
    def __init__(self):
        self.last = None

    def analyze(self, req):
        self.last = req
        return Answer("answer", ["Trenton - Trk 9", "6:42 PM - On time"], "s", "high", "e", 1.2, "m")


def start():
    server.TOKEN = "t0k"
    server.ENGINE = StubEngine()
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def post(url, body=b"jpegbytes", token="t0k"):
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "image/jpeg"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_analyze_returns_lines_and_passes_params():
    httpd, base = start()
    code, body = post(f"{base}/analyze?mode=board&dest=Trenton&time=Fri%206:31%20PM")
    assert code == 200 and body["lines"][0] == "Trenton - Trk 9"
    assert server.ENGINE.last.destination == "Trenton" and server.ENGINE.last.local_time == "Fri 6:31 PM"
    httpd.shutdown()


def test_rejects_bad_token_and_bad_mode():
    httpd, base = start()
    assert post(f"{base}/analyze?mode=board&dest=X", token="nope")[0] == 401
    assert post(f"{base}/analyze?mode=dance")[0] == 400
    httpd.shutdown()


def test_cors_preflight_and_headers():
    httpd, base = start()
    req = urllib.request.Request(f"{base}/analyze", method="OPTIONS")
    with urllib.request.urlopen(req) as r:
        assert r.status == 204
        assert r.headers["Access-Control-Allow-Origin"] == "*"
        assert "Authorization" in r.headers["Access-Control-Allow-Headers"]
    with urllib.request.urlopen(f"{base}/health") as r:
        assert r.headers["Access-Control-Allow-Origin"] == "*"
    httpd.shutdown()
