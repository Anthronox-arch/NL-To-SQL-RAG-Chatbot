import sqlglot
from sqlglot import exp
import re
from schema_generator import ALLOWED_TABLES

class SQLValidationError(Exception):
    pass



def validate_sql(sql, table_columns):
    if sql is None:
        raise SQLValidationError("No SQL was generated.")

    stripped = sql.strip().rstrip(";")

    if ";" in stripped:
        raise SQLValidationError("Multiple statements are  not allowed.")

    try:
        parsed = sqlglot.parse_one(stripped, read = "mysql")
    except Exception as e:
        raise SQLValidationError(f"Could not parse SQL: {e}")

    if not isinstance(parsed, exp.Select):
        raise SQLValidationError(f"Only SELECT statements are allowed.")

    alias_map = {}
    for table in parsed.find_all(exp.Table):
        table_name = table.name.lower()
        if table_name not in ALLOWED_TABLES:
            raise SQLValidationError(f"Unrecognized table referenced: {table_name}")
        alias_map[table.alias_or_name.lower()] = table_name

    for column in parsed.find_all(exp.Column):
        col_name = column.name.lower()
        prefix = column.table.lower() if column.table else None

        if prefix:
            real_table = alias_map.get(prefix)
            if real_table is None:
                raise SQLValidationError(f"Unrecognized table alias: {prefix}")
            if col_name not in table_columns.get(real_table, set()):
                raise SQLValidationError(
                    f"Unrecognized column '{col_name}' on table '{real_table}'"
                )
        else:
            possible_tables = set(alias_map.values())
            if not any(col_name.lower() in table_columns.get(t, set()) for t in possible_tables):
                raise SQLValidationError(f"Unrecognized column: {col_name}")
    

    return stripped
