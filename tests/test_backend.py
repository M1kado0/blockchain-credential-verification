import json
import threading
import urllib.error
import urllib.request

import pytest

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


def test_lifecycle_smoke_single_and_batch():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        issue_status, issued = post(port, "/issue", {})
        assert issue_status == 200
        verify_status, verified = post(port, "/verify",
                                       {"id": issued["id"], "salt": issued["salt"], "document": DOCUMENT})
        assert verify_status == 200
        assert verified["valid"] is True
        tamper_status, tampered = post(port, "/tamper",
                                       {"id": issued["id"], "salt": issued["salt"], "document": DOCUMENT})
        assert tamper_status == 200
        assert tampered["valid"] is False
        revoke_status, revoked = post(port, "/revoke", {"id": issued["id"]})
        assert revoke_status == 200
        assert revoked["revoke_gas"] > 0
        after_status, after = post(port, "/verify",
                                   {"id": issued["id"], "salt": issued["salt"], "document": DOCUMENT})
        assert after_status == 200
        assert after["valid"] is False
        batch_issue_status, batch = post(port, "/batch/issue", {})
        assert batch_issue_status == 200
        assert batch["batch_issue_gas"] > 0
        batch_status, batch_valid = post(port, "/batch/verify",
                                         {"batch_id": batch["batch_id"], "id": batch["id"],
                                          "salt": batch["salt"], "document": DOCUMENT})
        assert batch_status == 200
        assert batch_valid["valid"] is True
        batch_revoke_status, batch_revoked = post(port, "/batch/revoke",
                                                  {"batch_id": batch["batch_id"], "id": batch["id"]})
        assert batch_revoke_status == 200
        assert batch_revoked["revoke_gas"] > 0
        batch_after_status, batch_after = post(port, "/batch/verify",
                                               {"batch_id": batch["batch_id"], "id": batch["id"],
                                                "salt": batch["salt"], "document": DOCUMENT})
        assert batch_after_status == 200
        assert batch_after["valid"] is False
    finally:
        server.shutdown()
        server.server_close()
    assert key_fields(batch) == []


def test_revoke_twice_returns_400():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {})
        assert post(port, "/revoke", {"id": issued["id"]})[0] == 200
        status, _ = post(port, "/revoke", {"id": issued["id"]})
        assert status == 400
    finally:
        server.shutdown()
        server.server_close()


def test_reset_invalidates_earlier_credential():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {})
        reset_status, reset = post(port, "/reset", {})
        assert reset_status == 200
        assert key_fields(reset) == []
        status, verified = post(port, "/verify",
                                {"id": issued["id"], "salt": issued["salt"], "document": DOCUMENT})
        assert status == 200
        assert verified["valid"] is False
    finally:
        server.shutdown()
        server.server_close()


def test_reset_clears_batch_trees():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, batch = post(port, "/batch/issue", {})
        assert post(port, "/reset", {})[0] == 200
        status, _ = post(port, "/batch/verify",
                         {"batch_id": batch["batch_id"], "id": batch["id"],
                          "salt": batch["salt"], "document": DOCUMENT})
        assert status == 400
    finally:
        server.shutdown()
        server.server_close()


def test_batch_issue_returns_proof_that_verifies():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        status, batch = post(port, "/batch/issue", {})
        assert status == 200
        assert isinstance(batch["proof"], list)
        status, verified = post(port, "/batch/verify",
                                {"batch_id": batch["batch_id"], "id": batch["id"],
                                 "salt": batch["salt"], "document": DOCUMENT, "proof": batch["proof"]})
        assert status == 200
        assert verified["valid"] is True
    finally:
        server.shutdown()
        server.server_close()


def test_batch_verify_with_changed_proof_value_is_not_valid():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, batch = post(port, "/batch/issue", {})
        changed = batch["proof"] + ["01" * 32]
        status, verified = post(port, "/batch/verify",
                                {"batch_id": batch["batch_id"], "id": batch["id"],
                                 "salt": batch["salt"], "document": DOCUMENT, "proof": changed})
        assert status == 200
        assert verified["valid"] is False
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("proof", [
    "00",
    ["00"],
    ["g" * 64],
    [5],
], ids=["string", "short-hex", "non-hex", "integer"])
def test_batch_verify_malformed_proof_returns_400(proof):
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, batch = post(port, "/batch/issue", {})
        status, reply = post(port, "/batch/verify",
                             {"batch_id": batch["batch_id"], "id": batch["id"],
                              "salt": batch["salt"], "document": DOCUMENT, "proof": proof})
        assert status == 400
        assert "error" in reply
    finally:
        server.shutdown()
        server.server_close()


def test_get_root_serves_html_page():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            assert response.status == 200
            assert response.headers["Content-Type"].startswith("text/html")
            page = response.read().decode()
        assert "local" in page
        assert "synthetic" in page
    finally:
        server.shutdown()
        server.server_close()


def test_get_root_page_has_tamper_revoke_and_method_labels():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            page = response.read().decode()
        for word in ("Tamper", "Revoke", "Individual", "Batch"):
            assert word in page
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("body", [
    [],
    None,
    {"id": 5, "salt": "00", "document": DOCUMENT},
    {"id": "00", "salt": "00", "document": None},
], ids=["list-body", "null-body", "integer-id", "null-document"])
def test_verify_malformed_json_returns_400(body):
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        status, reply = post(port, "/verify", body)
        assert status == 400
        assert "error" in reply
    finally:
        server.shutdown()
        server.server_close()


def test_post_requires_json_content_type_and_bounded_body():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        request = urllib.request.Request(f"http://127.0.0.1:{port}/issue", data=b"{}",
                                         headers={"Content-Type": "text/plain"}, method="POST")
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request)
        assert error.value.code == 415
        big = json.dumps({"document": "x" * (65 * 1024)}).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{port}/verify", data=big,
                                         headers={"Content-Type": "application/json"}, method="POST")
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request)
        assert error.value.code == 413
    finally:
        server.shutdown()
        server.server_close()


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


def test_verify_refuses_forged_text_with_synthetic_prefix():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {})
        forged = "SYNTHETIC credential: Forged Registry; MD; 1999. A REAL DIPLOMA, FORGED."
        status, reply = post(port, "/verify",
                             {"id": issued["id"], "salt": issued["salt"], "document": forged})
        assert status == 400
        assert "error" in reply
    finally:
        server.shutdown()
        server.server_close()


def test_tamper_accepts_text_one_byte_away_and_reports_not_valid():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {})
        one_byte_away = DOCUMENT.replace("Example", "Exampld")
        status, tampered = post(port, "/tamper",
                                {"id": issued["id"], "salt": issued["salt"], "document": one_byte_away})
        assert status == 200
        assert tampered["valid"] is False
    finally:
        server.shutdown()
        server.server_close()


def test_issue_then_verify_pdf_example():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        issue_status, issued = post(port, "/issue", {"kind": "pdf"})
        assert issue_status == 200
        verify_status, verified = post(port, "/verify",
                                       {"id": issued["id"], "salt": issued["salt"], "kind": "pdf"})
        assert verify_status == 200
        assert verified["valid"] is True
    finally:
        server.shutdown()
        server.server_close()


def test_tamper_pdf_example_is_not_valid():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        _, issued = post(port, "/issue", {"kind": "pdf"})
        tamper_status, tampered = post(port, "/tamper",
                                       {"id": issued["id"], "salt": issued["salt"], "kind": "pdf"})
        assert tamper_status == 200
        assert tampered["valid"] is False
    finally:
        server.shutdown()
        server.server_close()


def test_unknown_kind_returns_400():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        status, reply = post(port, "/issue", {"kind": "docx"})
        assert status == 400
        assert "error" in reply
    finally:
        server.shutdown()
        server.server_close()


def test_get_root_page_offers_pdf_example():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            page = response.read().decode()
        assert "PDF" in page
    finally:
        server.shutdown()
        server.server_close()


def test_get_root_page_has_batch_buttons():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            page = response.read().decode()
        for element_id in ("batch-issue-button", "batch-verify-button", "batch-revoke-button"):
            assert element_id in page
    finally:
        server.shutdown()
        server.server_close()


def test_get_root_page_has_reset_button():
    server = make_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            page = response.read().decode()
        assert "reset-button" in page
    finally:
        server.shutdown()
        server.server_close()
