# create_db.py

import sqlite3

import mysql.connector

conn = mysql.connector.connect(
    host="192.168.1.100",
    user="chatbot_reader",
    password="password",
    database="company_db"
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS employees(
    id INTEGER PRIMARY KEY,
    name TEXT,
    department TEXT COLLATE NOCASE,
    salary INTEGER,
    experience INTEGER
)
""")

employees = [
    (1,"John","IT",60000,5),
    (2,"Alice","HR",50000,3),
    (3,"David","IT",80000,8),
    (4,"Sara","Sales",45000,2),
    (5,"Mike","Sales",70000,6)
]

cursor.executemany(
    "INSERT OR REPLACE INTO employees VALUES (?,?,?,?,?)",
    employees
)

conn.commit()
conn.close()

print("Database Created")
