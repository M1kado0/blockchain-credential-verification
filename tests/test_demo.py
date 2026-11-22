from src.demo import run_lifecycle


def test_lifecycle_outcomes_for_synthetic_document():
    result = run_lifecycle(b'SYNTHETIC credential: Example University; CS; 2026. NOT A REAL DIPLOMA.')
    assert result["valid"] is True
    assert result["tampered"] is False
    assert result["revoked"] is False
    assert result["batch_valid"] is True
    assert result["batch_revoked"] is False
