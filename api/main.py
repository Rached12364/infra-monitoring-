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
            disk_used REAL,
            disk_free REAL,
            net_sent INTEGER,
            net_recv INTEGER,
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
    disk_used: float
    disk_free: float
    net_sent: int
    net_recv: int

@app.post("/metrics")
def receive_metric(metric: Metric):
    conn = sqlite3.connect("metrics.db")
    conn.execute(
        "INSERT INTO metrics (hostname, cpu_percent, ram_percent, disk_used, disk_free, net_sent, net_recv, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (metric.hostname, metric.cpu_percent, metric.ram_percent, metric.disk_used, metric.disk_free, metric.net_sent, metric.net_recv, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}

@app.get("/metrics/latest")
def get_latest_metric():
    conn = sqlite3.connect("metrics.db")
    cursor = conn.execute(
        "SELECT hostname, cpu_percent, ram_percent, disk_used, disk_free, net_sent, net_recv, timestamp FROM metrics ORDER BY id DESC LIMIT 1"
    )
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "hostname": row[0], 
            "cpu_percent": row[1], 
            "ram_percent": row[2], 
            "disk_used": row[3],
            "disk_free": row[4],
            "net_sent": row[5],
            "net_recv": row[6],
            "timestamp": row[7]
        }
    return {} 

app.mount("/", StaticFiles(directory="static", html=True), name="static")