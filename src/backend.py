"""Local HTTP back end for the credential demo. Standard library only. Chain state lives in this process."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from .chain import setup, transact
from .credentials import new_credential, commitment

DOCUMENT = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'
SYNTHETIC_PREFIX = b'SYNTHETIC credential:'
W3, ADMIN, ISSUER, ATTACKER, SINGLE, BATCH = setup()


def issue() -> dict:
    package = new_credential(DOCUMENT)
    cid, salt, digest = [bytes.fromhex(package[k]) for k in ("id", "salt", "commitment")]
    receipt = transact(W3, SINGLE.functions.issue(cid, digest), ISSUER)
    return {"id": package["id"], "salt": package["salt"], "issue_gas": receipt.gasUsed}


def verify(body: dict) -> dict:
    document = body["document"].encode()
    if not document.startswith(SYNTHETIC_PREFIX):
        raise ValueError("only synthetic documents are accepted")
    cid = bytes.fromhex(body["id"])
    digest = commitment(document, bytes.fromhex(body["salt"]))
    return {"valid": SINGLE.functions.verify(cid, digest).call()}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            if self.path == "/issue":
                reply = issue()
            elif self.path == "/verify":
                reply = verify(body)
            else:
                return self._send(404, {"error": "not found"})
        except (KeyError, ValueError) as error:
            return self._send(400, {"error": str(error)})
        self._send(200, reply)

    def _send(self, status, reply):
        payload = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def make_server(host: str = "127.0.0.1", port: int = 8000) -> HTTPServer:
    return HTTPServer((host, port), Handler)


if __name__ == "__main__":
    make_server().serve_forever()
