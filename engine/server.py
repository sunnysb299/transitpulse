"""Tiny HTTPS-ready API so the glasses (an AIUI agent) never hold the Claude key.

POST /analyze?mode=board&dest=Trenton&time=Fri%206:31%20PM
  Authorization: Bearer <TP_TEAM_TOKEN>
  Content-Type: image/jpeg
  body: the photo bytes
-> {"status": "answer", "lines": ["Trenton - Trk 9", "6:42 PM - On time"], "spoken": "...", ...}

Run locally:  TP_TEAM_TOKEN=change-me python server.py      (port 8080)
The glasses need a public https:// URL, so deploy behind a host that gives TLS
(for example a tunnel or a container service). Stdlib only, no web framework.
"""
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from transitpulse import Engine, Request
from transitpulse.engine import EngineError

MAX_BYTES = 12 * 1024 * 1024
TOKEN = os.environ.get("TP_TEAM_TOKEN", "")
ENGINE = None


def engine() -> Engine:
    global ENGINE
    if ENGINE is None:
        ENGINE = Engine()
    return ENGINE


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        # The AIUI Studio simulator runs in a browser, so it needs CORS. The glasses don't care.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send(self, code: int, body: dict):
        data = json.dumps(body).encode()
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlparse(self.path).path == "/health":
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/analyze":
            return self._send(404, {"error": "not found"})
        auth = self.headers.get("Authorization", "")
        if not TOKEN or not hmac.compare_digest(auth, f"Bearer {TOKEN}"):
            return self._send(401, {"error": "unauthorized"})
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= MAX_BYTES:
            return self._send(413, {"error": "photo missing or too large"})
        photo = self.rfile.read(size)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        mode = q.get("mode", "board")
        if mode not in ("board", "sign", "guide"):
            return self._send(400, {"error": "bad mode"})
        try:
            ans = engine().analyze(Request(photo, mode, q.get("dest"), q.get("line"),
                                           q.get("question"), q.get("time")))
        except EngineError as e:
            print(f"analyze failed: {e} (cause: {e.__cause__!r})", flush=True)
            # Still a displayable message for the glasses.
            return self._send(200, {"status": "error", "lines": [str(e)], "spoken": str(e)})
        except Exception as e:  # noqa: BLE001 - always answer the glasses with something displayable
            import traceback
            traceback.print_exc()
            msg = "Server setup error" if "api_key" in str(e).lower() or "auth" in str(e).lower() else "Couldn't read photo"
            return self._send(500, {"status": "error", "lines": [msg], "spoken": msg})
        self._send(200, {"status": ans.status, "lines": ans.hud_lines, "spoken": ans.spoken,
                         "confidence": ans.confidence, "latency_s": ans.latency_s,
                         "hint": ans.raw.get("hint", ""), "evidence": ans.evidence})


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Set TP_TEAM_TOKEN first.")
    import logging
    logging.basicConfig(level=logging.INFO)
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    print(f"ANTHROPIC_API_KEY set: {bool(key.strip())}, length {len(key.strip())}, "
          f"had surrounding whitespace: {key != key.strip()}", flush=True)
    port = int(os.environ.get("PORT", "8080"))
    print(f"TransitPulse API on :{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
