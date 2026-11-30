"""Write paper/tables/fit.tex: measured and modeled write gas per credential.

Models: W_A = 73,309 + 47,600 s and W_B = 73,301 / n + 48,808 s,
with s = k / n the realized revoked share. Input: data/raw/benchmark.csv.

Coefficient provenance
----------------------
Commit fbb0d96 introduced all four numbers verbatim. The available repository
history records no fitting or selection procedure, so no unique derivation can
be established. They are treated as representative fixed constants. This generator
evaluates them without estimating or changing them.

Comparison with the current 360-row CSV (not a historical selection claim):
* 73,309 gas per individual credential is close to the mean of the 180
  individual issue_gas_per_credential values, 73,308.8732 (range 73,300--73,312).
* 47,600 gas per individual revocation is the maximum of revoke_mean_gas
  over the 80 individual rows with revoked_count > 0. Their mean is
  47,598.6783 and their range is 47,588--47,600.
* 73,301 gas per batch root is the mode and maximum of the 180 batch
  issue_total_gas values (145 occurrences). Their mean is 73,298.3333
  and their range is 73,265--73,301.
* 48,808 gas per batch-leaf revocation lies within the revoke_mean_gas
  range 48,789--48,813 over the 80 batch rows with revoked_count > 0.
  Their mean is 48,810.0283, so 48,808 is not its rounded value.
The revocation statistics above give each CSV row equal weight, not each call.

The table retains each nominal (n, r) configuration, including those with the
same k = floor(r*n). Measured W values are means over its five repeats.
Batch error is 100 * abs(measured_mean - model) / measured_mean, calculated
before display rounding. The returned worst error is also unrounded.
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
             r'\caption{Measured and modeled write gas per credential for all 36 configurations. Measured values are means over five repeats. Models use the fixed constants of Section~\ref{sec:evaluation}. The nominal fraction is $r$; the realized share is $s=k/n$.}',
             r'\label{tab:fit}', r'\small', r'\begin{tabular}{rrrrrrrrr}', r'\toprule',
             r'$n$ & $r$ & $k$ & $s$ & $W_A$ measured & $W_A$ model & $W_B$ measured & $W_B$ model & $|$error$|$ B, \%\\', r'\midrule']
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
        lines.append(f"{n} & {float(fraction):.2f} & {k} & {s:.3f} & {wa:,.0f} & {ma:,.0f} & {wb:,.0f} & {mb:,.0f} & {err:.2f} \\\\")
    lines += [r'\bottomrule', r'\end{tabular}', r'\end{table*}', '']
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines), encoding='utf-8')
    return output, worst


if __name__ == '__main__':
    path, worst = run()
    print(path, f'worst batch error {worst:.3f}%')
