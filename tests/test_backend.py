import json
import threading
import urllib.error
import urllib.request

from src.backend import make_server

DOCUMENT = 'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'


def post(port, path, body):
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def key_fields(value):
    if isinstance(value, dict):
        return [k for k in value if "key" in k.lower()] + [f for v in value.values() for f in key_fields(v)]
    if isinstance(value, list):
        return [f for v in value for f in key_fields(v)]
    return []


def test_issue_then_verify_untouched_document():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        issue_status, issued = post(port, "/issue", {})
        assert issue_status == 200
        assert issued["issue_gas"] > 0
        verify_status, verified = post(port, "/verify",
                                       {"id": issued["id"], "salt": issued["salt"], "document": DOCUMENT})
        assert verify_status == 200
        assert verified["valid"] is True
    finally:
        server.shutdown()
        server.server_close()
    assert key_fields(issued) == []
    assert key_fields(verified) == []


def test_verify_refuses_non_synthetic_document():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {})
        status, _ = post(port, "/verify",
                         {"id": issued["id"], "salt": issued["salt"], "document": "a real diploma"})
        assert status == 400
    finally:
        server.shutdown()
        server.server_close()
