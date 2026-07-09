import psutil
import requests
import time
import socket

API_URL = "http://localhost:8000/metrics"
HOSTNAME = socket.gethostname()

def get_metrics():
    disk = psutil.disk_usage('/')
    net = psutil.net_io_counters()
    
    return {
        "hostname": HOSTNAME,
        "cpu_percent": psutil.cpu_percent(interval=1),
        "ram_percent": psutil.virtual_memory().percent,
        
        "disk_used": round(disk.used / (1024 ** 3), 2), 
        "disk_free": round(disk.free / (1024 ** 3), 2),
        "net_sent": net.bytes_sent,
        "net_recv": net.bytes_recv
    }

def send_metric(metrics):
    try:
        response = requests.post(API_URL, json=metrics, timeout=5)
        print(f"Envoye: {metrics} -> Statut: {response.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"Erreur d'envoi: {e}")

if __name__ == "__main__":
    print(f"Agent demarre sur {HOSTNAME}. Envoi vers {API_URL}")
    while True:
        metrics = get_metrics()
        send_metric(metrics)
        time.sleep(5)