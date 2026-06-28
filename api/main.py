from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sqlite3
from datetime import datetime

app = FastAPI()

def init_db():
    conn = sqlite3.connect("metrics.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hostname TEXT,
            cpu_percent REAL,
            ram_percent REAL,
            timestamp TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

class Metric(BaseModel):
    hostname: str
    cpu_percent: float
    ram_percent: float

@app.post("/metrics")
def receive_metric(metric: Metric):
    conn = sqlite3.connect("metrics.db")
    conn.execute(
        "INSERT INTO metrics (hostname, cpu_percent, ram_percent, timestamp) VALUES (?, ?, ?, ?)",
        (metric.hostname, metric.cpu_percent, metric.ram_percent, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.get("/metrics/latest")
def get_latest_metric():
    conn = sqlite3.connect("metrics.db")
    cursor = conn.execute(
        "SELECT hostname, cpu_percent, ram_percent, timestamp FROM metrics ORDER BY id DESC LIMIT 1"
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return {"hostname": row[0], "cpu_percent": row[1], "ram_percent": row[2], "timestamp": row[3]}
    return {"hostname": None, "cpu_percent": None, "ram_percent": None, "timestamp": None}

app.mount("/", StaticFiles(directory="static", html=True), name="static")