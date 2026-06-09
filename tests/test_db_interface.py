import os
import tempfile
import pytest
from sqlalchemy import create_engine, text
from db_interface import SQLAlchemyConnector, format_schema, format_relationships

@pytest.fixture
def temp_db():
    # Create a temporary SQLite database file
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    # Create tables and insert data
    engine = create_engine(f"sqlite:///{path}")
    with engine.connect() as conn:
        conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);"))
        conn.execute(text("CREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT, user_id INTEGER, FOREIGN KEY(user_id) REFERENCES users(id));"))
        conn.execute(text("INSERT INTO users (id, name) VALUES (1, 'Alice'), (2, 'Bob');"))
        conn.execute(text("INSERT INTO posts (id, title, user_id) VALUES (10, 'Hello World', 1);"))
        conn.commit()
        
    yield f"sqlite:///{path}"
    
    # Cleanup temp file
    try:
        os.remove(path)
    except OSError:
        pass

def test_sqlalchemy_connector_schema(temp_db):
    connector = SQLAlchemyConnector(temp_db)
    schema = connector.get_schema()
    
    assert "users" in schema
    assert "posts" in schema
    
    users_cols = {col["name"]: col for col in schema["users"]}
    assert "id" in users_cols
    assert "name" in users_cols
    assert users_cols["id"]["primary_key"] is True
    assert "INTEGER" in users_cols["id"]["type"]

def test_sqlalchemy_connector_execute_query(temp_db):
    connector = SQLAlchemyConnector(temp_db)
    result = connector.execute_query("SELECT id, name FROM users ORDER BY id;")
    
    assert len(result) == 2
    assert result[0] == (1, "Alice")
    assert result[1] == (2, "Bob")

def test_sqlalchemy_connector_relationships(temp_db):
    connector = SQLAlchemyConnector(temp_db)
    relationships = connector.get_relationships()
    
    assert len(relationships) == 1
    assert "posts.user_id -> users.id" in relationships

def test_format_schema():
    schema = {
        "users": [{"name": "id", "type": "INTEGER", "primary_key": True}, {"name": "name", "type": "TEXT"}],
        "posts": [{"name": "id", "type": "INTEGER", "primary_key": True}]
    }
    formatted = format_schema(schema)
    expected = "users(id INTEGER, name TEXT)\nposts(id INTEGER)"
    assert formatted == expected

def test_format_relationships():
    rels = ["posts.user_id -> users.id"]
    formatted = format_relationships(rels)
    assert formatted == "posts.user_id -> users.id"
    
    assert format_relationships([]) == "No relationships found."
