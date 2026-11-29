"""Whole-batch revocation gas on BatchCredentialRegistry.revokeBatch.

Compares one revokeBatch transaction with revoking every leaf of the same batch
through revokeCredential. Each repeat uses fresh contracts. Gas is the
receipt gasUsed value, as in benchmark.py.
"""
import argparse
import csv
import json
import random
import subprocess
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import importlib.metadata
import platform
from .chain import ROOT, setup_with_gas, transact, artifact
from .credentials import commitment, leaf, MerkleTree


DEFAULT_SIZES = [1, 3, 7, 8, 31, 32, 127, 128, 512]
DEFAULT_REPEATS = 5


def expect(condition, message):
    if not condition:
        raise RuntimeError(f"benchmark outcome wrong: {message}")


def git_revision():
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'


def build_batch(rng, n, batch_id):
    w3, admin, issuer_acct, attacker, single, batch, setup_gas = setup_with_gas()
    ids = [rng.randbytes(32) for _ in range(n)]
    salts = [rng.randbytes(32) for _ in range(n)]
    documents = [json.dumps({"student": i, "degree": "BSc CS", "year": 2026,
                             "synthetic": True}, sort_keys=True).encode() for i in range(n)]
    digests = [commitment(d, s) for d, s in zip(documents, salts)]
    tree = MerkleTree([leaf(issuer_acct, batch_id, cid, h) for cid, h in zip(ids, digests)])
    issue_gas = transact(w3, batch.functions.issueBatch(batch_id, tree.root), issuer_acct).gasUsed
    return w3, issuer_acct, attacker, batch, setup_gas, ids, digests, tree, issue_gas


def run(sizes, repeats, seed, output):
    if any(n < 1 or n > 512 for n in sizes) or repeats < 1:
        raise ValueError('sizes must be 1..512 and repeats positive')
    rng = random.Random(seed)
    rows = []
    for n in sizes:
        for repeat in range(repeats):
            batch_id = rng.randbytes(32)
            w3, issuer, attacker, batch, setup_gas, ids, digests, tree, issue_gas = build_batch(
                rng, n, batch_id)
            whole_gas = transact(w3, batch.functions.revokeBatch(batch_id), issuer).gasUsed
            for i in range(n):
                f = batch.functions.verify(batch_id, ids[i], digests[i], tree.proof(i))
                expect(f.call() is False, f"credential {i} still verifies after batch revocation")

            w3b, issuer_b, _, batch_b, _, ids_b, digests_b, tree_b, issue_b = build_batch(
                rng, n, batch_id)
            per_leaf_gas = 0
            for i in range(n):
                per_leaf_gas += transact(w3b, batch_b.functions.revokeCredential(batch_id, ids_b[i]),
                                         issuer_b).gasUsed
            for i in range(n):
                f = batch_b.functions.verify(batch_id, ids_b[i], digests_b[i], tree_b.proof(i))
                expect(f.call() is False, f"credential {i} still verifies after leaf revocation")
            rows.append({"batch_size": n, "repeat": repeat, "seed": seed,
                         "issue_batch_gas": issue_gas,
                         "revoke_batch_gas": whole_gas,
                         "revoke_batch_gas_per_credential": whole_gas / n,
                         "revoke_per_leaf_total_gas": per_leaf_gas,
                         "revoke_per_leaf_gas_per_credential": per_leaf_gas / n,
                         "revoke_batch_tx_count": 1, "revoke_per_leaf_tx_count": n,
                         "write_gas_per_credential_batch_revoked": (issue_gas + whole_gas) / n,
                         "write_gas_per_credential_leaf_revoked": (issue_b + per_leaf_gas) / n})
        print(f"completed n={n}", flush=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = {"created_utc": datetime.now(timezone.utc).isoformat(), "seed": seed,
                "sizes": sizes, "repeats": repeats,
                "backend": "EthereumTester/PyEVM", "platform": platform.platform(),
                "python": platform.python_version(),
                "compiler_settings": artifact('BatchCredentialRegistry')['settings'],
                "packages": {k: importlib.metadata.version(k) for k in ['web3', 'eth-tester', 'py-evm']},
                "git_revision": git_revision(),
                "csv_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
    output.with_suffix('.metadata.json').write_text(json.dumps(metadata, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sizes', nargs='+', type=int, default=DEFAULT_SIZES)
    p.add_argument('--repeats', type=int, default=DEFAULT_REPEATS)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--output', type=Path, default=ROOT / 'data/raw/revoke_batch.csv')
    args = p.parse_args()
    run(args.sizes, args.repeats, args.seed, args.output)


if __name__ == '__main__':
    main()
