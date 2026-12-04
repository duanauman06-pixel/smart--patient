import sqlite3
import os
import pandas as pd
from datetime import datetime

DB_PATH = os.getenv("SMARTPATIENT_DB", "smartpatient.db")

def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS patients (
            patient_id TEXT PRIMARY KEY, display_name TEXT NOT NULL, age INTEGER NOT NULL,
            notes TEXT, created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT NOT NULL,
            heart_rate REAL NOT NULL, systolic REAL NOT NULL, diastolic REAL NOT NULL,
            spo2 REAL NOT NULL, temperature REAL NOT NULL, symptoms TEXT,
            recorded_at TEXT NOT NULL, FOREIGN KEY(patient_id) REFERENCES patients(patient_id))""")

def add_patient(pid, name, age, notes):
    with connect() as con:
        con.execute("INSERT INTO patients VALUES (?,?,?,?,?)",
                    (pid, name, age, notes, datetime.now().isoformat(timespec="seconds")))

def list_patients():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()]

def get_patient(pid):
    with connect() as con:
        row = con.execute("SELECT * FROM patients WHERE patient_id=?", (pid,)).fetchone()
        return dict(row) if row else None

def add_reading(pid, v, symptoms, measured_date):
    recorded = measured_date + " " + datetime.now().strftime("%H:%M:%S")
    with connect() as con:
        con.execute("""INSERT INTO readings
        (patient_id,heart_rate,systolic,diastolic,spo2,temperature,symptoms,recorded_at)
        VALUES (?,?,?,?,?,?,?,?)""",
        (pid,v["heart_rate"],v["systolic"],v["diastolic"],v["spo2"],v["temperature"],symptoms,recorded))

def get_readings(pid):
    with connect() as con:
        return pd.read_sql_query("SELECT heart_rate,systolic,diastolic,spo2,temperature,symptoms,recorded_at FROM readings WHERE patient_id=? ORDER BY recorded_at DESC", con, params=(pid,))
