"""Write figures/revoke_batch.pdf: write gas per credential when every credential is revoked.

Three curves against batch size: per-record issuance with per-record revocation, batch issuance
with per-leaf revocation, and batch issuance with one whole-batch revocation. Inputs are the
two raw CSV files; no values are typed in by hand.
"""
import csv
import statistics
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
from .chain import ROOT


def mean_by_size(rows, column, predicate=lambda r: True):
    groups = defaultdict(list)
    for r in rows:
        if predicate(r):
            groups[int(r['batch_size'])].append(float(r[column]))
    return {n: statistics.mean(v) for n, v in sorted(groups.items())}


def run(output=ROOT / 'figures/revoke_batch.pdf'):
    bench = list(csv.DictReader(open(ROOT / 'data/raw/benchmark.csv', encoding='utf-8')))
    rb = list(csv.DictReader(open(ROOT / 'data/raw/revoke_batch.csv', encoding='utf-8')))
    per_issue = mean_by_size(bench, 'issue_gas_per_credential', lambda r: r['method'] == 'individual')
    per_revoke = statistics.mean(float(r['revoke_mean_gas']) for r in bench
                                 if r['method'] == 'individual' and int(r['revoked_count']) > 0)
    leaf_all = mean_by_size(rb, 'write_gas_per_credential_leaf_revoked')
    whole = mean_by_size(rb, 'write_gas_per_credential_batch_revoked')
    sizes = sorted(set(per_issue) & set(leaf_all))
    fig, ax = plt.subplots(figsize=(3.5, 3.1))
    ax.plot(sizes, [per_issue[n] + per_revoke for n in sizes], 'o-', label='per-record, all revoked')
    ax.plot(sizes, [leaf_all[n] for n in sizes], 's-', label='batch, all leaves revoked')
    ax.plot(sizes, [whole[n] for n in sizes], '^-', label='batch, whole batch revoked')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('batch size $n$')
    ax.set_ylabel('write gas per credential')
    ax.grid(True, which='both', linewidth=0.3)
    ax.set_xticks([1, 8, 32, 128, 512])
    ax.set_xticklabels(['1', '8', '32', '128', '512'])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.legend(fontsize=6, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.02), ncol=1)
    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output)
    return output


if __name__ == '__main__':
    print(run())
