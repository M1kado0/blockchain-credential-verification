"""Credential lifecycle shared by the command-line demo and the HTTP back end."""
import itertools
from .chain import setup, transact
from .credentials import new_credential, commitment, leaf, MerkleTree


class Chain:
    _batch_numbers = itertools.count(1)

    def __init__(self):
        self.w3, self.admin, self.issuer, self.attacker, self.single, self.batch = setup()
        self.batch_trees = {}

    def issue(self, document):
        package = new_credential(document)
        cid, salt, digest = [bytes.fromhex(package[k]) for k in ("id", "salt", "commitment")]
        receipt = transact(self.w3, self.single.functions.issue(cid, digest), self.issuer)
        return package, receipt.gasUsed

    def verify(self, cid, salt, document):
        return self.single.functions.verify(cid, commitment(document, salt)).call()

    def tamper(self, cid, salt, document):
        changed = document[:-1] + bytes([document[-1] ^ 1])
        return self.verify(cid, salt, changed)

    def revoke(self, cid):
        return transact(self.w3, self.single.functions.revoke(cid), self.issuer).gasUsed

    def batch_issue(self, document):
        package = new_credential(document)
        cid, salt, digest = [bytes.fromhex(package[k]) for k in ("id", "salt", "commitment")]
        batch_id = next(self._batch_numbers).to_bytes(32, "big")
        tree = MerkleTree([leaf(self.issuer, batch_id, cid, digest)])
        receipt = transact(self.w3, self.batch.functions.issueBatch(batch_id, tree.root), self.issuer)
        self.batch_trees[batch_id.hex()] = tree
        return package["id"], package["salt"], batch_id.hex(), receipt.gasUsed

    def batch_proof(self, batch_id_hex):
        return [value.hex() for value in self.batch_trees[batch_id_hex].proof(0)]

    def batch_verify(self, batch_id, cid, salt, document, proof=None):
        digest = commitment(document, salt)
        if proof is None:
            proof = self.batch_trees[batch_id.hex()].proof(0)
        else:
            proof = [bytes.fromhex(value) for value in proof]
        return self.batch.functions.verify(batch_id, cid, digest, proof).call()

    def batch_revoke(self, batch_id, cid):
        return transact(self.w3, self.batch.functions.revokeCredential(batch_id, cid), self.issuer).gasUsed
