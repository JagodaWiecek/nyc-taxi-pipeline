"""Tests for loading Unity Catalog metadata."""

from llm.metadata import Column, Table, load_metadata

TABLE_ROWS = [
    ("dim_payment_type", "Payment types."),
    ("dim_zone", None),
]

COLUMN_ROWS = [
    ("dim_payment_type", "payment_type", "INT", "Payment type code."),
    ("dim_payment_type", "payment_name", "STRING", "Payment type name."),
    ("dim_zone", "zone_id", "INT", None),
]


class FakeRunQuery:
    """Return prepared rows instead of querying Databricks and record every call."""

    def __init__(self, table_rows, column_rows):
        self.table_rows = table_rows
        self.column_rows = column_rows
        self.calls = []

    def __call__(self, sql, params):
        self.calls.append((sql, params))
        if "information_schema.columns" in sql:
            return self.column_rows
        return self.table_rows
    


def test_columns_are_grouped_under_their_tables():
    run_query = FakeRunQuery(TABLE_ROWS, COLUMN_ROWS)

    tables = load_metadata(run_query, "workspace", "gold")

    assert tables == (
        Table(
            "dim_payment_type",
            "Payment types.",
            (
                Column("payment_type", "INT", "Payment type code."),
                Column("payment_name", "STRING", "Payment type name."),
            ),
        ),
        Table("dim_zone", None, (Column("zone_id", "INT", None),)),
    )



def test_catalog_and_schema_are_passed_as_query_parameters():
    run_query = FakeRunQuery(TABLE_ROWS, COLUMN_ROWS)

    load_metadata(run_query, "test_catalog", "test_schema")

    assert len(run_query.calls) == 2
    for sql, params in run_query.calls:
        assert params == {"catalog": "test_catalog", "schema": "test_schema"}
        assert "test_catalog" not in sql
        assert "test_schema" not in sql



def test_table_without_columns_gets_no_columns():
    run_query = FakeRunQuery([("empty_table", "No columns.")], [])

    tables = load_metadata(run_query, "workspace", "gold")

    assert tables == (Table("empty_table", "No columns."),)




def test_columns_of_unknown_table_are_skipped():
    column_rows = [*COLUMN_ROWS, ("new_table", "id", "INT", "Created meanwhile.")]
    run_query = FakeRunQuery(TABLE_ROWS, column_rows)

    tables = load_metadata(run_query, "workspace", "gold")

    assert [table.name for table in tables] == ["dim_payment_type", "dim_zone"]