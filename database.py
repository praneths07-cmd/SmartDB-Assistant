import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("northwind.db")


def get_connection():

    print("Database Path:", DB_PATH)

    conn = sqlite3.connect(DB_PATH)

    conn.execute("PRAGMA busy_timeout = 5000")

    return conn


def get_schema():

    schema = {}

    with get_connection() as conn:

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type='table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        )

        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:

            cursor.execute(
                f'PRAGMA table_info("{table}")'
            )

            schema[table] = [
                {
                    "name": row[1],
                    "type": row[2] or "UNKNOWN",
                    "primary_key": bool(row[5]),
                }
                for row in cursor.fetchall()
            ]

    return schema


def format_schema(schema):

    lines = []

    for table, columns in schema.items():

        column_text = ", ".join(
            f"{column['name']} {column['type']}"
            for column in columns
        )

        lines.append(
            f"{table}({column_text})"
        )

    return "\n".join(lines)


def execute_query(query):

    with get_connection() as conn:

        cursor = conn.cursor()

        cursor.execute(query)

        rows = cursor.fetchmany(100)

        return rows


def get_relationships():

    relationships = []

    with get_connection() as conn:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type='table'
            AND name NOT LIKE 'sqlite_%'
        """)

        tables = [row[0] for row in cursor.fetchall()]

        for table in tables:

            cursor.execute(
                f'PRAGMA foreign_key_list("{table}")'
            )

            for fk in cursor.fetchall():

                relationships.append(
                    f"{table}.{fk[3]} -> {fk[2]}.{fk[4]}"
                )

    return relationships

def format_relationships():

    rels = get_relationships()

    if not rels:
        return "No relationships found."

    return "\n".join(rels)