"""Write figures/verify_batch.pdf: verification gas estimate against batch size.

Both designs, means over all revocation fractions and repeats. Inputs: data/raw/benchmark.csv.
"""
import csv
import statistics
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
from .chain import ROOT


def run(output=ROOT / 'figures/verify_batch.pdf'):
    rows = list(csv.DictReader(open(ROOT / 'data/raw/benchmark.csv', encoding='utf-8')))
    groups = defaultdict(list)
    for r in rows:
        groups[(r['method'], int(r['batch_size']))].append(float(r['verify_estimate_gas']))
    sizes = sorted({n for _, n in groups})
    per = [statistics.mean(groups[('individual', n)]) for n in sizes]
    batch = [statistics.mean(groups[('merkle_batch', n)]) for n in sizes]
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.plot(sizes, per, 'o-', label='per-record')
    ax.plot(sizes, batch, 's-', label='batch')
    ax.set_xscale('log')
    ax.set_xlabel('batch size $n$')
    ax.set_ylabel('verification gas estimate')
    ax.grid(True, which='both', linewidth=0.3)
    ax.set_xticks([1, 8, 32, 128, 512])
    ax.set_xticklabels(['1', '8', '32', '128', '512'])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.legend(fontsize=6, frameon=False, loc='upper left')
    fig.tight_layout()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output)
    return output


if __name__ == '__main__':
    print(run())
