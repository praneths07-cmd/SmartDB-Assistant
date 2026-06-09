import pytest
from unittest.mock import patch
from sql_agent import _clean_sql, validate_select_sql, generate_sql, is_database_question, generate_corrected_sql

def test_clean_sql():
    sql_with_markdown = "```sql\nSELECT * FROM users;\n```"
    assert _clean_sql(sql_with_markdown) == "SELECT * FROM users;"
    
    sql_with_trailing = "  SELECT id FROM employees;   "
    assert _clean_sql(sql_with_trailing) == "SELECT id FROM employees;"
    
    # Missing semicolon is automatically appended
    sql_no_semicolon = "SELECT count(*) FROM orders"
    assert _clean_sql(sql_no_semicolon) == "SELECT count(*) FROM orders;"

def test_validate_select_sql_safe():
    sql = "SELECT id, name FROM employees WHERE id = 1;"
    assert validate_select_sql(sql) == "SELECT id, name FROM employees WHERE id = 1;"

def test_validate_select_sql_unsafe():
    # Attempting to run a DELETE query
    with pytest.raises(ValueError, match="Unsafe SQL blocked"):
        validate_select_sql("DELETE FROM employees;")
        
    with pytest.raises(ValueError, match="Unsafe SQL blocked"):
        validate_select_sql("SELECT * FROM employees; DROP TABLE employees;")

def test_validate_select_sql_non_select():
    with pytest.raises(ValueError, match="Unsafe SQL blocked"):
        validate_select_sql("INSERT INTO employees (name) VALUES ('Alice');")

@patch("sql_agent._chat_with_ollama")
def test_generate_sql(mock_chat):
    mock_chat.return_value = {
        "message": {
            "content": "```sql\nSELECT name FROM employees COLLATE NOCASE='sales';\n```"
        }
    }
    sql = generate_sql("Who works in sales?", "employees(id INTEGER, name TEXT, department TEXT)")
    assert sql == "SELECT name FROM employees COLLATE NOCASE='sales';"
    mock_chat.assert_called_once()

@patch("sql_agent._chat_with_ollama")
def test_is_database_question_yes(mock_chat):
    mock_chat.return_value = {
        "message": {
            "content": "YES"
        }
    }
    assert is_database_question("Who works in sales?", "employees(id, name, department)") is True

@patch("sql_agent._chat_with_ollama")
def test_is_database_question_no(mock_chat):
    mock_chat.return_value = {
        "message": {
            "content": "NO"
        }
    }
    assert is_database_question("What is the weather today?", "employees(id, name, department)") is False

@patch("sql_agent._chat_with_ollama")
def test_generate_corrected_sql(mock_chat):
    mock_chat.return_value = {
        "message": {
            "content": "SELECT EmployeeID FROM Employees;"
        }
    }
    corrected = generate_corrected_sql(
        question="How many employees?",
        schema_text="Employees(EmployeeID INTEGER)",
        relationship_text="",
        failed_sql="SELECT salary FROM Employees;",
        error_message="no such column: salary"
    )
    assert corrected == "SELECT EmployeeID FROM Employees;"
