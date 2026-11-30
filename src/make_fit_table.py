"""Write paper/tables/fit.tex: measured and fitted write gas per credential for every configuration.

Model (Section 4.4 of the paper): W_A = 73,309 + 47,600 s and W_B = 73,301 / n + 48,808 s,
with s = k / n the realized revoked share. Inputs: data/raw/benchmark.csv.
"""
import csv
import statistics
from collections import defaultdict
from .chain import ROOT


def model_a(n, s):
    return 73309 + 47600 * s


def model_b(n, s):
    return 73301 / n + 48808 * s


def run(output=ROOT / 'paper/tables/fit.tex'):
    rows = list(csv.DictReader(open(ROOT / 'data/raw/benchmark.csv', encoding='utf-8')))
    groups = defaultdict(list)
    for r in rows:
        groups[(r['method'], int(r['batch_size']), r['revocation_fraction'])].append(r)
    configs = sorted({(n, f) for _, n, f in groups}, key=lambda x: (x[0], float(x[1])))
    lines = [r'\begin{table*}[t]', r'\centering',
             r'\caption{Measured and fitted write gas per credential for all 36 configurations. Measured values are means over five repeats. Fitted values use the models of Section~\ref{sec:evaluation}. The realized share is $s=k/n$.}',
             r'\label{tab:fit}', r'\small', r'\begin{tabular}{rrrrrrrr}', r'\toprule',
             r'$n$ & $k$ & $s$ & $W_A$ measured & $W_A$ model & $W_B$ measured & $W_B$ model & $|$error$|$ B, \%\\', r'\midrule']
    worst = 0.0
    for n, fraction in configs:
        a = groups[('individual', n, fraction)]
        b = groups[('merkle_batch', n, fraction)]
        k = int(a[0]['revoked_count'])
        s = k / n
        wa = statistics.mean(float(r['write_gas_per_credential']) for r in a)
        wb = statistics.mean(float(r['write_gas_per_credential']) for r in b)
        ma, mb = model_a(n, s), model_b(n, s)
        err = abs(wb - mb) / wb * 100
        worst = max(worst, err)
        lines.append(f"{n} & {k} & {s:.3f} & {wa:,.0f} & {ma:,.0f} & {wb:,.0f} & {mb:,.0f} & {err:.2f} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}', r'\end{table*}', '']
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines), encoding='utf-8')
    return output, worst


if __name__ == '__main__':
    path, worst = run()
    print(path, f'worst batch error {worst:.3f}%')
