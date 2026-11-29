import json

import pytest

import src.lifecycle
from src.demo import run_lifecycle, main

DOCUMENT = b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.'
CLI_KEYS = {"backend", "single_registry", "batch_registry", "issuer", "valid_document",
            "tampered_document", "revoked_document", "batch_valid", "batch_after_revocation",
            "single_issue_gas", "batch_issue_gas"}


def test_lifecycle_outcomes_for_synthetic_document():
    result = run_lifecycle(DOCUMENT)
    assert result["valid"] is True
    assert result["tampered"] is False
    assert result["revoked"] is False
    assert result["batch_valid"] is True
    assert result["batch_revoked"] is False


def test_lifecycle_raises_when_an_outcome_is_wrong(monkeypatch):
    monkeypatch.setattr(src.lifecycle, "commitment", lambda document, salt: bytes(32))
    with pytest.raises(AssertionError):
        run_lifecycle(DOCUMENT)


def test_cli_json_keys_are_exact(capsys):
    main()
    printed = json.loads(capsys.readouterr().out)
    assert set(printed) == CLI_KEYS
