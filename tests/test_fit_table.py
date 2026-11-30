import re

import pytest

from src import make_fit_table


def data_cells(path):
    return [
        [cell.strip() for cell in line.removesuffix(r'\\').split('&')]
        for line in path.read_text().splitlines()
        if re.match(r'\d+ & ', line)
    ]


def test_table_distinguishes_all_36_nominal_configurations(tmp_path):
    output, _ = make_fit_table.run(tmp_path / 'fit.tex')
    text = output.read_text()
    cells = data_cells(output)

    assert r'$n$ & $r$ & $k$ & $s$' in text
    assert r'\begin{tabular}{rrrrrrrrr}' in text
    assert len(cells) == 36
    assert all(len(row) == 9 for row in cells)
    assert [(int(row[0]), row[1]) for row in cells] == [
        (n, fraction)
        for n in (1, 3, 7, 8, 31, 32, 127, 128, 512)
        for fraction in ('0.00', '0.01', '0.10', '0.50')
    ]
    assert [(row[1], row[2], row[3]) for row in cells[:4]] == [
        ('0.00', '0', '0.000'),
        ('0.01', '0', '0.000'),
        ('0.10', '0', '0.000'),
        ('0.50', '0', '0.000'),
    ]


@pytest.mark.parametrize('n,s,expected_a,expected_b', [
    (1, 0, 73309, 73301),
    (3, 1 / 3, 89175.66666666667, 40703),
    (8, 0.5, 97109, 33566.625),
    (128, 12 / 128, 77771.5, 5148.4140625),
    (512, 5 / 512, 73773.84375, 619.806640625),
    (512, 0.5, 97109, 24547.166015625),
])
def test_fixed_models_keep_their_values(n, s, expected_a, expected_b):
    assert make_fit_table.model_a(n, s) == pytest.approx(expected_a, abs=1e-8, rel=0)
    assert make_fit_table.model_b(n, s) == pytest.approx(expected_b, abs=1e-8, rel=0)


def test_table_uses_realized_share_and_error_of_unrounded_means(tmp_path, monkeypatch):
    source = tmp_path / 'data/raw/benchmark.csv'
    source.parent.mkdir(parents=True)
    source.write_text(
        'method,batch_size,revocation_fraction,revoked_count,write_gas_per_credential\n'
        'individual,3,0.5,1,100000\n'
        'merkle_batch,3,0.5,1,40000\n'
        'individual,3,0.5,1,100100\n'
        'merkle_batch,3,0.5,1,40008\n'
    )
    monkeypatch.setattr(make_fit_table, 'ROOT', tmp_path)
    output, worst = make_fit_table.run(tmp_path / 'fit.tex')

    # Means are 100050 and 40004. At s = 1/3, the B model is 40703:
    # its 699 gas difference is 1.7473252674732527% of the measured mean.
    assert data_cells(output) == [[
        '3', '0.50', '1', '0.333', '100,050', '89,176', '40,004', '40,703', '1.75',
    ]]
    assert worst == pytest.approx(1.7473252674732527, abs=1e-12, rel=0)


def test_observed_worst_batch_error_and_reproducible_output(tmp_path):
    first, worst = make_fit_table.run(tmp_path / 'first.tex')
    second, second_worst = make_fit_table.run(tmp_path / 'second.tex')

    # n = 512, r = 0: measured 143.147265625, fixed model 143.166015625.
    assert worst == pytest.approx(0.013098398993614287, abs=1e-14, rel=0)
    assert second_worst == worst
    assert second.read_bytes() == first.read_bytes()
