"""Run an end-to-end synthetic issuance, tampering and revocation demonstration."""
import json
from .lifecycle import Chain


def run_lifecycle(document):
    chain = Chain()
    package, single_issue_gas = chain.issue(document)
    cid, salt = bytes.fromhex(package["id"]), bytes.fromhex(package["salt"])
    valid = chain.verify(cid, salt, document)
    tampered = chain.tamper(cid, salt, document)
    chain.revoke(cid)
    revoked = chain.verify(cid, salt, document)
    batch_cid_hex, batch_salt_hex, batch_id_hex, batch_issue_gas = chain.batch_issue(document)
    batch_id, batch_cid = bytes.fromhex(batch_id_hex), bytes.fromhex(batch_cid_hex)
    batch_salt = bytes.fromhex(batch_salt_hex)
    batch_valid = chain.batch_verify(batch_id, batch_cid, batch_salt, document)
    chain.batch_revoke(batch_id, batch_cid)
    batch_revoked = chain.batch_verify(batch_id, batch_cid, batch_salt, document)
    outcomes = {"valid": valid, "tampered": tampered, "revoked": revoked,
                "batch_valid": batch_valid, "batch_revoked": batch_revoked}
    expected = {"valid": True, "tampered": False, "revoked": False,
                "batch_valid": True, "batch_revoked": False}
    for name, want in expected.items():
        if outcomes[name] != want:
            raise AssertionError(f"{name}: expected {want}, got {outcomes[name]}")
    return {"single_registry": chain.single.address, "batch_registry": chain.batch.address,
        "issuer": chain.issuer, "valid": valid, "tampered": tampered, "revoked": revoked,
        "batch_valid": batch_valid, "batch_revoked": batch_revoked,
        "single_issue_gas": single_issue_gas, "batch_issue_gas": batch_issue_gas}


def main():
    document = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'
    result = run_lifecycle(document)
    print(json.dumps({"backend": "local PyEVM", "single_registry": result["single_registry"],
        "batch_registry": result["batch_registry"], "issuer": result["issuer"],
        "valid_document": result["valid"], "tampered_document": result["tampered"],
        "revoked_document": result["revoked"], "batch_valid": result["batch_valid"],
        "batch_after_revocation": result["batch_revoked"],
        "single_issue_gas": result["single_issue_gas"],
        "batch_issue_gas": result["batch_issue_gas"]}, indent=2))


if __name__ == '__main__':
    main()
