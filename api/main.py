from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from datetime import datetime
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
import asyncio
import json
INFLUX_URL    = "http://localhost:8086"
INFLUX_TOKEN  = "AoTx2v51piOSzxFAt7I8e-oQsJ3bb-bS-3Np23DajAwFrYNfCiyVOCqgk2MKYxHhq7OzaMsQdW-btzVxHG1Whg=="
INFLUX_ORG    = "infra-monitoring"
INFLUX_BUCKET = "metrics"
client    = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = client.write_api(write_options=SYNCHRONOUS)
query_api = client.query_api()
app = FastAPI()
class ConnectionManager:
    def __init__(self):
        self.active_connections = []
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass
manager = ConnectionManager()
class Metric(BaseModel):
    hostname:    str
    cpu_percent: float
    ram_percent: float
    disk_used:   float
    disk_free:   float
    net_sent:    float
    net_recv:    float
@app.post("/metrics")
async def receive_metric(metric: Metric):
    point = (
        Point("system_metrics")
        .tag("hostname", metric.hostname)
        .field("cpu_percent", metric.cpu_percent)
        .field("ram_percent", metric.ram_percent)
        .field("disk_used",   metric.disk_used)
        .field("disk_free",   metric.disk_free)
        .field("net_sent",    metric.net_sent)
        .field("net_recv",    metric.net_recv)
        .time(datetime.utcnow(), "s")
    )
    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=point)
    data = metric.dict()
    data["timestamp"] = datetime.now().isoformat()
    await manager.broadcast(json.dumps(data))
    return {"status": "ok"}
@app.get("/metrics/latest")
def get_latest_metric():
    query = """
from(bucket: "metrics")
  |> range(start: -5m)
  |> filter(fn: (r) => r._measurement == "system_metrics")
  |> last()
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
"""
    tables = query_api.query(query, org=INFLUX_ORG)
    for table in tables:
        for record in table.records:
            return {
                "hostname":    record.values.get("hostname", "--"),
                "cpu_percent": record.values.get("cpu_percent"),
                "ram_percent": record.values.get("ram_percent"),
                "disk_used":   record.values.get("disk_used"),
                "disk_free":   record.values.get("disk_free"),
                "net_sent":    record.values.get("net_sent"),
                "net_recv":    record.values.get("net_recv"),
                "timestamp":   str(record.get_time()),
            }
    return {"hostname": None, "cpu_percent": None, "ram_percent": None,
            "disk_used": None, "disk_free": None,
            "net_sent": None, "net_recv": None, "timestamp": None}
@app.get("/metrics/history")
def get_history():
    query = """
from(bucket: "metrics")
  |> range(start: -10m)
  |> filter(fn: (r) => r._measurement == "system_metrics")
  |> filter(fn: (r) => r._field == "cpu_percent" or r._field == "ram_percent")
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"])
  |> limit(n: 50)
"""
    tables  = query_api.query(query, org=INFLUX_ORG)
    results = []
    for table in tables:
        for record in table.records:
            results.append({
                "timestamp":   str(record.get_time()),
                "cpu_percent": record.values.get("cpu_percent"),
                "ram_percent": record.values.get("ram_percent"),
            })
    return results
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
app.mount("/", StaticFiles(directory="static", html=True), name="static")
