"""Tiny web service with a CPU-bound endpoint.

GET /work  -> does a fixed amount of hashing (CPU work), returns which instance answered
GET /health -> quick health check
"""
import hashlib, os, socket
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROUNDS = int(os.environ.get("WORK_ROUNDS", "20000"))
HOST = socket.gethostname()

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def do_GET(self):
        if self.path.startswith("/work"):
            h = b"cloud"
            for _ in range(ROUNDS):
                h = hashlib.sha256(h).digest()
            body = f"{HOST} {h.hex()[:8]}\n".encode()
        else:
            body = f"ok {HOST}\n".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
