import psutil
import requests
import time
import socket
API_URL = "http://localhost:8000/metrics"
HOSTNAME = socket.gethostname()
_last_net = psutil.net_io_counters()
def get_metrics():
    global _last_net
    current_net = psutil.net_io_counters()
    net_sent = round((current_net.bytes_sent - _last_net.bytes_sent) / 1024 / 1024, 3)
    net_recv = round((current_net.bytes_recv - _last_net.bytes_recv) / 1024 / 1024, 3)
    _last_net = current_net
    return {
        "hostname":    HOSTNAME,
        "cpu_percent": psutil.cpu_percent(interval=1),
        "ram_percent": psutil.virtual_memory().percent,
        "disk_used":   round(psutil.disk_usage('/').used  / 1024**3, 2),
        "disk_free":   round(psutil.disk_usage('/').free  / 1024**3, 2),
        "net_sent":    net_sent,
        "net_recv":    net_recv,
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
