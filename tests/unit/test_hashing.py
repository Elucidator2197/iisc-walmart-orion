"""Unit tests for ew.core.hashing."""

import tempfile
from pathlib import Path
from ew.core.hashing import sha256_str, sha256_file, code_hash, job_key, frame_hash


def test_sha256_helpers(tmp_path):
    s = "hello world"
    expected = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
    assert sha256_str(s) == expected

    f = tmp_path / "test.txt"
    f.write_text(s)
    assert sha256_file(f) == expected


def test_job_key_determinism_and_sensitivity():
    base_kwargs = {
        "contest": "toy",
        "candidate": "model_a",
        "params": {"lr": 0.01, "depth": 5},
        "fold": "2026-W36",
        "seed": 0,
        "scale": "dev",
        "frame_hash": "frame_hash_1",
        "code_hash": "code_hash_1",
        "variant": {"gap": 3},
    }

    key1 = job_key(**base_kwargs)
    key2 = job_key(**base_kwargs)
    assert key1 == key2, "Same inputs must produce exact same key"

    # Test sensitivity to each parameter
    for k, v in [
        ("contest", "toy2"),
        ("candidate", "model_b"),
        ("params", {"lr": 0.02, "depth": 5}),
        ("fold", "2026-W37"),
        ("seed", 1),
        ("scale", "full"),
        ("frame_hash", "frame_hash_2"),
        ("code_hash", "code_hash_2"),
        ("variant", {"gap": 1}),
    ]:
        modified = dict(base_kwargs)
        modified[k] = v
        assert job_key(**modified) != key1, f"Changing {k} must produce a different key"


def test_code_hash_isolation(tmp_path):
    cand_a = tmp_path / "cand_a.py"
    cand_b = tmp_path / "cand_b.py"
    yaml_file = tmp_path / "contest.yaml"

    cand_a.write_text("# candidate A")
    cand_b.write_text("# candidate B")
    yaml_file.write_text("contest: test")

    hash_a1 = code_hash(cand_a, yaml_file)
    hash_b1 = code_hash(cand_b, yaml_file)
    assert hash_a1 != hash_b1

    # Edit candidate A: hash A should change, hash B should remain identical
    cand_a.write_text("# candidate A modified")
    hash_a2 = code_hash(cand_a, yaml_file)
    hash_b2 = code_hash(cand_b, yaml_file)

    assert hash_a2 != hash_a1, "Modifying candidate A must change its code hash"
    assert hash_b2 == hash_b1, "Modifying candidate A must NOT change candidate B's code hash"

