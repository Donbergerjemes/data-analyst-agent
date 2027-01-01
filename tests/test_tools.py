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


def test_load_csv_structure():
    result = load_csv(CSV_CONTENT)
    assert result["rows"] == 5
    assert result["columns"] == ["date", "region", "produit", "quantite", "prix_unitaire"]
    assert result["dtypes"]["quantite"] == "int64"
    assert len(result["preview"]) == 5
    assert result["preview"][0]["region"] == "Nord"


def test_describe_columns_numeric_and_text():
    result = describe_columns(CSV_CONTENT)
    by_name = {entry["column"]: entry for entry in result}
    quantite = by_name["quantite"]
    assert quantite["missing"] == 0
    assert quantite["min"] == 2
    assert quantite["max"] == 10
    assert quantite["mean"] == 5.4
    region = by_name["region"]
    assert region["unique"] == 3
    assert region["most_common"][0]["count"] == 2


def test_filter_rows_equality_and_comparison():
    result = filter_rows(
        CSV_CONTENT, [Condition(column="region", op="=", value="Nord")]
    )
    assert result["matched_rows"] == 2
    assert result["total_rows"] == 5

    result = filter_rows(
        CSV_CONTENT, [Condition(column="quantite", op=">=", value="7")]
    )
    assert result["matched_rows"] == 2


def test_filter_rows_contains_and_in():
    result = filter_rows(
        CSV_CONTENT, [Condition(column="produit", op="contains", value="a")]
    )
    assert result["matched_rows"] == 3

    result = filter_rows(
        CSV_CONTENT,
        [Condition(column="region", op="in", value=["Nord", "Est"])],
    )
    assert result["matched_rows"] == 3


def test_filter_rows_unknown_column():
    try:
        filter_rows(CSV_CONTENT, [Condition(column="inconnu", op="=", value="x")])
    except Exception as exc:
        assert "inconnu" in str(exc)
    else:
        raise AssertionError("Expected an error for an unknown column")


def test_aggregate_by_group_sum():
    result = aggregate_by_group(
        CSV_CONTENT,
        group_by=["region"],
        aggregations=[Aggregation(column="quantite", func="sum")],
    )
    assert result["total_groups"] == 3
    sums = {row["region"]: row["quantite_sum"] for row in result["results"]}
    assert sums == {"Nord": 13, "Sud": 7, "Est": 7}
    assert all(row["group_rows"] == 2 or row["group_rows"] == 1 for row in result["results"])


def test_aggregate_by_group_mean():
    result = aggregate_by_group(
        CSV_CONTENT,
        group_by=["produit"],
        aggregations=[Aggregation(column="prix_unitaire", func="mean")],
    )
    means = {row["produit"]: row["prix_unitaire_mean"] for row in result["results"]}
    assert means["A"] == 20.5
    assert means["B"] == 15.0
