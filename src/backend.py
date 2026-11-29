"""Local HTTP back end for the credential demo. Standard library only. Chain state lives in this process."""
import json
import re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from eth_tester.exceptions import TransactionFailed
from .lifecycle import Chain

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "static" / "index.html"
PDF_EXAMPLE = ROOT / "data" / "synthetic-diploma.pdf"
DOCUMENT = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'
MAX_BODY_BYTES = 64 * 1024
HEX_32 = re.compile(r"[0-9a-fA-F]{64}")
CHAIN = Chain()


def document_bytes(kind: str) -> bytes:
    if kind == "text":
        return DOCUMENT
    if kind == "pdf":
        return PDF_EXAMPLE.read_bytes()
    raise ValueError(f"unknown kind: {kind}")


def issue(body: dict) -> dict:
    package, issue_gas = CHAIN.issue(document_bytes(body.get("kind", "text")))
    return {"id": package["id"], "salt": package["salt"], "issue_gas": issue_gas}


def field(body: dict, name: str) -> str:
    value = body.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def demo_text(document: bytes) -> bool:
    if document == DOCUMENT:
        return True
    return len(document) == len(DOCUMENT) and sum(a != b for a, b in zip(document, DOCUMENT)) == 1


def checked_document(body: dict) -> bytes:
    kind = body.get("kind", "text")
    if kind == "text":
        document = field(body, "document").encode()
        if not demo_text(document):
            raise ValueError("only the demo document, or one byte changed from it, is accepted")
        return document
    return document_bytes(kind)


def verify(body: dict) -> dict:
    return {"valid": CHAIN.verify(bytes.fromhex(field(body, "id")), bytes.fromhex(field(body, "salt")),
                                  checked_document(body))}


def tamper(body: dict) -> dict:
    return {"valid": CHAIN.tamper(bytes.fromhex(field(body, "id")), bytes.fromhex(field(body, "salt")),
                                  document_bytes(body.get("kind", "text")))}


def revoke(body: dict) -> dict:
    return {"revoke_gas": CHAIN.revoke(bytes.fromhex(field(body, "id")))}


def batch_issue(body: dict) -> dict:
    cid, salt, batch_id, gas = CHAIN.batch_issue(document_bytes(body.get("kind", "text")))
    return {"id": cid, "salt": salt, "batch_id": batch_id, "batch_issue_gas": gas, "proof": CHAIN.batch_proof(batch_id)}


def proof_field(body: dict) -> list | None:
    proof = body.get("proof")
    if proof is None:
        return None
    if not isinstance(proof, list) or not all(isinstance(value, str) and HEX_32.fullmatch(value) for value in proof):
        raise ValueError("proof must be a list of 64-character hex strings")
    return proof


def batch_verify(body: dict) -> dict:
    return {"valid": CHAIN.batch_verify(bytes.fromhex(field(body, "batch_id")), bytes.fromhex(field(body, "id")),
                                        bytes.fromhex(field(body, "salt")), checked_document(body),
                                        proof_field(body))}


def batch_revoke(body: dict) -> dict:
    return {"revoke_gas": CHAIN.batch_revoke(bytes.fromhex(field(body, "batch_id")),
                                             bytes.fromhex(field(body, "id")))}


def reset() -> dict:
    global CHAIN
    CHAIN = Chain()
    return {"reset": True}


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def do_GET(self):
        if self.path != "/":
            return self._send(404, {"error": "not found"})
        payload = PAGE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self._send(415, {"error": "Content-Type must be application/json"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BODY_BYTES:
                return self._send(413, {"error": "request body too large"})
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body must be a JSON object")
            if self.path == "/issue":
                reply = issue(body)
            elif self.path == "/verify":
                reply = verify(body)
            elif self.path == "/tamper":
                reply = tamper(body)
            elif self.path == "/revoke":
                reply = revoke(body)
            elif self.path == "/batch/issue":
                reply = batch_issue(body)
            elif self.path == "/batch/verify":
                reply = batch_verify(body)
            elif self.path == "/batch/revoke":
                reply = batch_revoke(body)
            elif self.path == "/reset":
                reply = reset()
            else:
                return self._send(404, {"error": "not found"})
        except (KeyError, ValueError, RuntimeError, TransactionFailed) as error:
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
