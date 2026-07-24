ALLOWED_TABLES = ["customers", "products", "invoices", "invoice_items"]


def get_table_columns(cursor, database_name):
    query = """SELECT TABLE_NAME, COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
          AND TABLE_NAME IN ({placeholders})
    """.format(placeholders = ", ".join(["%s"] * len(ALLOWED_TABLES)))

    params = (database_name, *ALLOWED_TABLES)
    cursor.execute(query, params)
    rows = cursor.fetchall()

    table_columns = {}
    for table_name, column_name in rows:
        table_columns.setdefault(table_name.lower(), set()).add(column_name.lower())

    return table_columns


def get_schema_description(cursor, database_name):
    query = """
        SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = %s
            AND TABLE_NAME IN ({placeholders})
        ORDER BY TABLE_NAME, ORDINAL_POSITION;
    """.format(placeholders = ", ".join(["%s"] * len(ALLOWED_TABLES)))

    params = (database_name, *ALLOWED_TABLES)
    cursor.execute(query, params)
    rows = cursor.fetchall()

    schema_by_table = {}
    for table_name, column_name, data_type, is_nullable, column_key in rows:
        schema_by_table.setdefault(table_name, []).append(
            f"{column_name} {data_type}"
            + (" PK" if column_key == "PRI" else "")
            + (" NULLABLE" if is_nullable == "YES" else "")
        )

    lines = []
    for table_name, columns in schema_by_table.items():
        lines.append(f"{table_name}: " + ", ".join(columns))

    return "\n".join(lines)

BUSINESS_RULES = """
Business rules:
- unit_price lives in invoice_items, not products, because price is captured at time of sale.
- invoices.customer_id is nullable - NULL means guest order, not missing data.
- Cancelled orders are flagged via invoices.is_cancelled = TRUE, not deleted.
- Country lives in customers, not invoices.
"""
