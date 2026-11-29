"""Local HTTP back end for the credential demo. Standard library only. Chain state lives in this process."""
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from eth_tester.exceptions import TransactionFailed
from .chain import setup, transact
from .credentials import new_credential, commitment, leaf, MerkleTree

PAGE = Path(__file__).resolve().parent.parent / "static" / "index.html"
DOCUMENT = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'
SYNTHETIC_PREFIX = b'SYNTHETIC credential:'
W3, ADMIN, ISSUER, ATTACKER, SINGLE, BATCH = setup()
BATCH_TREES = {}


def issue() -> dict:
    package = new_credential(DOCUMENT)
    cid, salt, digest = [bytes.fromhex(package[k]) for k in ("id", "salt", "commitment")]
    receipt = transact(W3, SINGLE.functions.issue(cid, digest), ISSUER)
    return {"id": package["id"], "salt": package["salt"], "issue_gas": receipt.gasUsed}


def field(body: dict, name: str) -> str:
    value = body.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def synthetic(document: bytes) -> bytes:
    if not document.startswith(SYNTHETIC_PREFIX):
        raise ValueError("only synthetic documents are accepted")
    return document


def single_valid(cid: bytes, salt: bytes, document: bytes) -> bool:
    digest = commitment(synthetic(document), salt)
    return SINGLE.functions.verify(cid, digest).call()


def verify(body: dict) -> dict:
    return {"valid": single_valid(bytes.fromhex(field(body, "id")), bytes.fromhex(field(body, "salt")),
                                  field(body, "document").encode())}


def tamper(body: dict) -> dict:
    document = synthetic(field(body, "document").encode())
    changed = document[:-1] + bytes([document[-1] ^ 1])
    return {"valid": single_valid(bytes.fromhex(field(body, "id")), bytes.fromhex(field(body, "salt")), changed)}


def revoke(body: dict) -> dict:
    receipt = transact(W3, SINGLE.functions.revoke(bytes.fromhex(field(body, "id"))), ISSUER)
    return {"revoke_gas": receipt.gasUsed}


def batch_issue() -> dict:
    package = new_credential(DOCUMENT)
    cid, salt, digest = [bytes.fromhex(package[k]) for k in ("id", "salt", "commitment")]
    batch_id = (len(BATCH_TREES) + 1).to_bytes(32, "big")
    tree = MerkleTree([leaf(ISSUER, batch_id, cid, digest)])
    receipt = transact(W3, BATCH.functions.issueBatch(batch_id, tree.root), ISSUER)
    BATCH_TREES[batch_id.hex()] = tree
    return {"id": package["id"], "salt": package["salt"], "batch_id": batch_id.hex(),
            "batch_issue_gas": receipt.gasUsed}


def batch_verify(body: dict) -> dict:
    tree = BATCH_TREES[field(body, "batch_id")]
    digest = commitment(synthetic(field(body, "document").encode()), bytes.fromhex(field(body, "salt")))
    proof = tree.proof(0)
    return {"valid": BATCH.functions.verify(bytes.fromhex(field(body, "batch_id")),
                                            bytes.fromhex(field(body, "id")), digest, proof).call()}


def batch_revoke(body: dict) -> dict:
    receipt = transact(W3, BATCH.functions.revokeCredential(bytes.fromhex(field(body, "batch_id")),
                                                            bytes.fromhex(field(body, "id"))), ISSUER)
    return {"revoke_gas": receipt.gasUsed}


def reset() -> dict:
    global W3, ADMIN, ISSUER, ATTACKER, SINGLE, BATCH
    W3, ADMIN, ISSUER, ATTACKER, SINGLE, BATCH = setup()
    BATCH_TREES.clear()
    return {"reset": True}


class Handler(BaseHTTPRequestHandler):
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
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("body must be a JSON object")
            if self.path == "/issue":
                reply = issue()
            elif self.path == "/verify":
                reply = verify(body)
            elif self.path == "/tamper":
                reply = tamper(body)
            elif self.path == "/revoke":
                reply = revoke(body)
            elif self.path == "/batch/issue":
                reply = batch_issue()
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
