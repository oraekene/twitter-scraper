"""One-shot receiver: POST body is written to a file, then the server exits.

Used so a page in the user's logged-in browser can hand the harvest straight to
disk without copying it through a tool result. Handles the CORS preflight that
Chrome's Private Network Access requires before an https page may call localhost.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

OUT = Path(__file__).parent / "out" / "conversation-loggedin.json"
HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Private-Network": "*",
}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body=b""):
        self.send_response(code)
        for k, v in HEADERS.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        OUT.write_bytes(body)
        self._send(200, b"ok")
        print("wrote", OUT, len(body), "bytes", flush=True)

    def log_message(self, *a):
        pass


HTTPServer(("127.0.0.1", 8799), H).handle_request()
print("done", flush=True)