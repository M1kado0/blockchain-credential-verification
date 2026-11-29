from src.demo import run_lifecycle
from src.lifecycle import Chain

DOCUMENT = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'


def test_chain_methods_match_run_lifecycle_outcomes():
    expected = run_lifecycle(DOCUMENT)
    chain = Chain()
    package, _ = chain.issue(DOCUMENT)
    cid, salt = bytes.fromhex(package["id"]), bytes.fromhex(package["salt"])
    valid = chain.verify(cid, salt, DOCUMENT)
    tampered = chain.tamper(cid, salt, DOCUMENT)
    chain.revoke(cid)
    revoked = chain.verify(cid, salt, DOCUMENT)
    batch_cid_hex, batch_salt_hex, batch_id_hex, _ = chain.batch_issue(DOCUMENT)
    batch_id, batch_cid = bytes.fromhex(batch_id_hex), bytes.fromhex(batch_cid_hex)
    batch_salt = bytes.fromhex(batch_salt_hex)
    batch_valid = chain.batch_verify(batch_id, batch_cid, batch_salt, DOCUMENT)
    chain.batch_revoke(batch_id, batch_cid)
    batch_revoked = chain.batch_verify(batch_id, batch_cid, batch_salt, DOCUMENT)
    assert valid == expected["valid"] is True
    assert tampered == expected["tampered"] is False
    assert revoked == expected["revoked"] is False
    assert batch_valid == expected["batch_valid"] is True
    assert batch_revoked == expected["batch_revoked"] is False


def test_batch_verify_with_batch_proof_matches_server_tree():
    chain = Chain()
    batch_cid_hex, batch_salt_hex, batch_id_hex, _ = chain.batch_issue(DOCUMENT)
    batch_id, batch_cid = bytes.fromhex(batch_id_hex), bytes.fromhex(batch_cid_hex)
    batch_salt = bytes.fromhex(batch_salt_hex)
    proof = chain.batch_proof(batch_id_hex)
    assert chain.batch_verify(batch_id, batch_cid, batch_salt, DOCUMENT, proof) is True
    assert chain.batch_verify(batch_id, batch_cid, batch_salt, DOCUMENT) is True
