from db_interface import get_connector

connector = get_connector()
schema = connector.get_schema()

print("\n===== DATABASE SCHEMA =====\n")

for table_name, columns in schema.items():
    print(f"\nTable: {table_name}")
    for column in columns:
        print(f"  - {column['name']} ({column['type']})")