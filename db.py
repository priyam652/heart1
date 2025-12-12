import sqlite3
from datetime import datetime
import csv
import os

DB_NAME = "heart_data.db"

def connect_db():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = connect_db()
    cursor = conn.cursor()

    # Patient predictions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            age REAL,
            bp REAL,
            chol REAL,
            max_hr REAL,
            ecg TEXT,
            risk TEXT,
            disease TEXT,
            timestamp TEXT
        )
    """)

    # Chat history
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,          -- 'user' or 'assistant'
            content TEXT,
            timestamp TEXT
        )
    """)

    # Users (doctor/patient)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,      -- in production, hash this!
            role TEXT,          -- 'doctor' or 'patient'
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

# ---------------------------
# Users
# ---------------------------
def save_user(username, password, role):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (username, password, role, created_at)
        VALUES (?, ?, ?, ?)
    """, (username, password, role, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def authenticate_user(username, password):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM users WHERE username=? AND password=?", (username, password))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------
# Predictions
# ---------------------------
def save_prediction(name, age, bp, chol, max_hr, ecg, risk, disease):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO predictions (name, age, bp, chol, max_hr, ecg, risk, disease, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (name, age, bp, chol, max_hr, ecg, risk, disease, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def fetch_patient_history(name):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT age, bp, chol, max_hr, ecg, risk, disease, timestamp
        FROM predictions
        WHERE name = ?
        ORDER BY timestamp DESC
    """, (name,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def fetch_all_predictions():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT name, age, bp, chol, max_hr, ecg, risk, disease, timestamp
        FROM predictions
        ORDER BY timestamp DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows

def export_patient_history_csv(name, filename="patient_history.csv"):
    rows = fetch_patient_history(name)
    headers = ["Age", "BP", "Chol", "Max HR", "ECG", "Risk", "Disease", "Timestamp"]
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return filename

def export_all_predictions_csv(filename="all_predictions.csv"):
    rows = fetch_all_predictions()
    headers = ["Name", "Age", "BP", "Chol", "Max HR", "ECG", "Risk", "Disease", "Timestamp"]
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    return filename

# ---------------------------
# Chat history
# ---------------------------
def save_message(role, content):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_history (role, content, timestamp)
        VALUES (?, ?, ?)
    """, (role, content, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def fetch_chat_history(limit=200):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT role, content, timestamp
        FROM chat_history
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [{"role": r, "content": c, "timestamp": t} for r, c, t in rows][::-1]

def export_chat_history_csv(filename="chat_history.csv", limit=1000):
    rows = fetch_chat_history(limit=limit)
    headers = ["Role", "Content", "Timestamp"]
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row["role"], row["content"], row["timestamp"]])
    return filename

# ---------------------------
# Maintenance
# ---------------------------
def clear_all_patient_data():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM predictions")
    conn.commit()
    conn.close()

def clear_patient_history(name):
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM predictions WHERE name = ?", (name,))
    conn.commit()
    conn.close()

def clear_chat_history():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_history")
    conn.commit()
    conn.close()

def drop_all_tables():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS predictions")
    cursor.execute("DROP TABLE IF EXISTS chat_history")
    cursor.execute("DROP TABLE IF EXISTS users")
    conn.commit()
    conn.close()

def reset_database():
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
    init_db()