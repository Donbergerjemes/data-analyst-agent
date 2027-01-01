import pytest

from mistralai import agents

from csv_tools import (
    Aggregation,
    Condition,
    aggregate_by_group,
    describe_columns,
    filter_rows,
    load_csv,
)

CSV_CONTENT = """date,region,produit,quantite,prix_unitaire
2026-01-05,Nord,A,10,20.5
2026-01-05,Sud,B,5,15.0
2026-01-06,Nord,B,3,15.0
2026-01-07,Est,A,7,20.5
2026-01-07,Sud,A,2,20.5
"""


@pytest.fixture
def csv_file(tmp_path):
    file = tmp_path / "data.csv"
    file.write_text(CSV_CONTENT, encoding="utf-8")
    return str(file)


def test_load_csv_structure(csv_file):
    result = load_csv(csv_file)
    assert result["rows"] == 5
    assert result["columns"] == ["date", "region", "produit", "quantite", "prix_unitaire"]
    assert result["dtypes"]["quantite"] == "int64"
    assert len(result["preview"]) == 5
    assert result["preview"][0]["region"] == "Nord"


def test_load_csv_missing_file():
    with pytest.raises(agents.ToolError, match="not found"):
        load_csv("/chemin/inexistant/data.csv")


def test_describe_columns_numeric_and_text(csv_file):
    result = describe_columns(csv_file)
    by_name = {entry["column"]: entry for entry in result}
    quantite = by_name["quantite"]
    assert quantite["missing"] == 0
    assert quantite["min"] == 2
    assert quantite["max"] == 10
    assert quantite["mean"] == 5.4
    region = by_name["region"]
    assert region["unique"] == 3
    assert region["most_common"][0]["count"] == 2


def test_filter_rows_equality_and_comparison(csv_file):
    result = filter_rows(csv_file, [Condition(column="region", op="=", value="Nord")])
    assert result["matched_rows"] == 2
    assert result["total_rows"] == 5

    result = filter_rows(csv_file, [Condition(column="quantite", op=">=", value="7")])
    assert result["matched_rows"] == 2


def test_filter_rows_contains_and_in(csv_file):
    result = filter_rows(csv_file, [Condition(column="produit", op="contains", value="a")])
    assert result["matched_rows"] == 3

    result = filter_rows(
        csv_file,
        [Condition(column="region", op="in", value=["Nord", "Est"])],
    )
    assert result["matched_rows"] == 3


def test_filter_rows_unknown_column(csv_file):
    with pytest.raises(agents.ToolError, match="inconnu"):
        filter_rows(csv_file, [Condition(column="inconnu", op="=", value="x")])


def test_aggregate_by_group_sum(csv_file):
    result = aggregate_by_group(
        csv_file,
        group_by=["region"],
        aggregations=[Aggregation(column="quantite", func="sum")],
    )
    assert result["total_groups"] == 3
    sums = {row["region"]: row["quantite_sum"] for row in result["results"]}
    assert sums == {"Nord": 13, "Sud": 7, "Est": 7}
    assert all(row["group_rows"] in (1, 2) for row in result["results"])


def test_aggregate_by_group_mean(csv_file):
    result = aggregate_by_group(
        csv_file,
        group_by=["produit"],
        aggregations=[Aggregation(column="prix_unitaire", func="mean")],
    )
    means = {row["produit"]: row["prix_unitaire_mean"] for row in result["results"]}
    assert means["A"] == 20.5
    assert means["B"] == 15.0
