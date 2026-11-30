import re
import pytest
from src import make_table1

# Batch sizes n in the compressed table, and the distinct actual k per n in figures/summary.csv:
# n = 1 -> k in {0}; n = 8 -> {0, 4}; n = 32 -> {0, 3, 16}; n = 128 -> {0, 1, 12, 64};
# n = 512 -> {0, 5, 51, 256}. Total 1 + 2 + 3 + 4 + 4 rows.
EXPECTED_ROWS = 14


def generate(tmp_dir):
    out = tmp_dir / 'table1.tex'
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr('sys.argv', ['make_table1', '--output', str(out)])
        make_table1.main()
    return out


@pytest.fixture(scope='module')
def table_path(tmp_path_factory):
    return generate(tmp_path_factory.mktemp('table1'))


def data_lines(tex_path):
    return [line.rstrip() for line in tex_path.read_text().splitlines() if re.match(r'\d+ & ', line)]


def test_table_has_one_row_per_n_and_actual_k(table_path):
    assert len(data_lines(table_path)) == EXPECTED_ROWS


def test_every_repeats_value_is_at_least_one(table_path):
    repeats = [int(line.removesuffix(r'\\').split('&')[-1]) for line in data_lines(table_path)]
    assert len(repeats) == EXPECTED_ROWS
    assert all(value >= 1 for value in repeats)


def test_output_is_byte_identical_across_runs(table_path, tmp_path):
    second = generate(tmp_path)
    assert second.read_bytes() == table_path.read_bytes()


def test_caption_states_mean_over_actual_k_without_fixed_repeat_count(table_path):
    text = table_path.read_text()
    assert 'Mean over all repeats with the same actual' in text
    assert 'five' not in text.lower()
