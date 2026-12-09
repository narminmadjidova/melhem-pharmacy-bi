"""
Static checks on the Power Query and DAX files.

Power BI does not run on Linux, so these files cannot be executed here. The
tests catch what usually breaks when files like these are edited by hand: a
renamed column, a measure that refers to one that does not exist, a missing
bracket, a type list that no longer matches the CSV.
"""
import csv
import re

import pytest

import expected_values
from conftest import ROOT

DAX_FILE = ROOT / "model" / "measures.dax"
QUERIES = sorted((ROOT / "powerquery").glob("*.pq"))
CSV_COLUMNS = {}
for path in sorted((ROOT / "data").glob("*.csv")):
    with path.open(encoding="utf-8") as fh:
        CSV_COLUMNS[path.stem] = next(csv.reader(fh))


def dax_measures():
    """[(table, name, body, format_line)] from the DEFINE part of measures.dax."""
    text = DAX_FILE.read_text(encoding="utf-8")
    define = text[text.index("DEFINE"):text.index("\nEVALUATE")]
    lines = define.splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip().startswith("MEASURE ")]
    measures = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        block = [line for line in lines[i:end] if not line.strip().startswith(("//", "--"))]
        head = re.match(r"\s*MEASURE (\w+)\[([^\]]+)\] =(.*)", block[0])
        body = "\n".join([head.group(3)] + block[1:])
        measures.append((head.group(1), head.group(2), body, lines[i - 1].strip()))
    return measures


def evaluate_part():
    text = DAX_FILE.read_text(encoding="utf-8")
    return text[text.index("\nEVALUATE"):]


MEASURES = dax_measures()
MEASURE_NAMES = {name for _, name, _, _ in MEASURES}


# ------------------------------------------------------------------ Power Query
def test_every_csv_has_a_query():
    assert {p.stem for p in QUERIES} == set(CSV_COLUMNS) | {"DataFolder"}


def test_data_folder_is_a_parameter():
    text = (ROOT / "powerquery" / "DataFolder.pq").read_text(encoding="utf-8")
    assert "IsParameterQuery = true" in text and text.count('"') >= 4


@pytest.mark.parametrize("path", [p for p in QUERIES if p.stem != "DataFolder"], ids=lambda p: p.stem)
def test_query_reads_its_csv_and_types_every_column(path):
    text = path.read_text(encoding="utf-8")
    assert f'DataFolder & "{path.stem}.csv"' in text
    typed = re.findall(r'\{"(\w+)", (?:type \w+|\w+\.Type)\}', text)
    assert typed == CSV_COLUMNS[path.stem]
    assert '"en-US")' in text                   # culture for decimal points and dates
    assert text.count("(") == text.count(")") and text.count("{") == text.count("}")


# ------------------------------------------------------------------ DAX
def test_measure_names_are_unique():
    names = [name.lower() for _, name, _, _ in MEASURES]
    assert len(names) == len(set(names))


def test_measure_names_do_not_clash_with_columns():
    columns = {c.lower() for cols in CSV_COLUMNS.values() for c in cols}
    assert not {name.lower() for name in MEASURE_NAMES} & columns


@pytest.mark.parametrize("table, name, body, fmt", MEASURES, ids=[m[1] for m in MEASURES])
def test_measure_references_exist(table, name, body, fmt):
    assert table in CSV_COLUMNS and table.startswith("fact_")
    for ref_table, column in re.findall(r"\b(\w+)\[([^\]]+)\]", body):
        assert column in CSV_COLUMNS[ref_table], f"{ref_table}[{column}]"
    for measure in re.findall(r"(?<![\w\]])\[([^\]]+)\]", body):
        assert measure in MEASURE_NAMES, f"[{measure}]"
    for ref_table in re.findall(r"(?:REMOVEFILTERS|ISCROSSFILTERED|COUNTROWS) \( (\w+) \)", body):
        assert ref_table in CSV_COLUMNS


@pytest.mark.parametrize("table, name, body, fmt", MEASURES, ids=[m[1] for m in MEASURES])
def test_measure_is_well_formed(table, name, body, fmt):
    assert body.count("(") == body.count(")")
    assert body.count('"') % 2 == 0
    assert fmt.startswith("-- format: ")
    assert "VAR" not in body or "RETURN" in body


def test_measures_do_not_refer_to_themselves_in_a_loop():
    graph = {name: set(re.findall(r"(?<![\w\]])\[([^\]]+)\]", body)) for _, name, body, _ in MEASURES}

    def visit(name, path):
        assert name not in path, " -> ".join(path + [name])
        for dep in graph.get(name, ()):
            visit(dep, path + [name])

    for name in graph:
        visit(name, [])


def test_check_query_matches_expected_values(tiny_tables):
    # the EVALUATE columns are the ones docs/expected_values.md lists, in the same order
    labels = re.findall(r'"([^"]+)", (?:ROUND \( )?\[([^\]]+)\]', evaluate_part())
    assert all(label == measure for label, measure in labels)
    assert [label for label, _ in labels] == list(expected_values.yearly(tiny_tables).columns)
