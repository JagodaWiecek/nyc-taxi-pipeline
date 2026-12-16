"""Load table and column descriptions of a schema from Unity Catalog."""
from collections.abc import Callable
from dataclasses import dataclass

RunQuery = Callable[[str, dict[str, str]], list[tuple]]


@dataclass(frozen=True)
class Column:
    name: str
    data_type: str
    comment: str | None


@dataclass(frozen=True)
class Table:
    name: str
    comment: str | None
    columns: tuple[Column, ...] = ()


def load_metadata(run_query: RunQuery, catalog: str, schema: str) -> tuple[Table, ...]:
    """Read table and column descriptions from Unity Catalog's information_schema."""
    params = {"catalog": catalog, "schema": schema}
    tables_sql = """
        SELECT table_name, comment
        FROM system.information_schema.tables
        WHERE table_catalog = :catalog AND table_schema = :schema
        ORDER BY table_name
    """
    table_rows = run_query(tables_sql, params)

    columns_sql = """
        SELECT table_name, column_name, data_type, comment
        FROM system.information_schema.columns
        WHERE table_catalog = :catalog AND table_schema = :schema
        ORDER BY table_name, ordinal_position
    """
    column_rows = run_query(columns_sql, params)
    columns_by_table: dict[str, list[Column]] = {}
    for table_name, column_name, data_type, comment in column_rows:
        column = Column(column_name, data_type, comment)
        columns_by_table.setdefault(table_name, []).append(column)

    return tuple(
        Table(name, comment, tuple(columns_by_table.get(name, ())))
        for name, comment in table_rows
    )