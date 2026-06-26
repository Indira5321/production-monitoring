import pandas as pd
import requests
import time

df  = pd.read_csv('data/raw_logs.csv')
URL = "http://localhost:8001/api/v1/logs/ingest"

print(f"Sending 200 log entries to API...")
anomalies = 0

for i, row in df.head(200).iterrows():
    payload = {
        "timestamp":        str(row['timestamp']),
        "status_code":      int(row['status_code']),
        "response_time_ms": float(row['response_time_ms']),
        "cpu_usage_pct":    float(row['cpu_usage_pct']),
        "memory_usage_pct": float(row['memory_usage_pct']),
        "error_count":      int(row['error_count'])
    }
    r      = requests.post(URL, json=payload, timeout=5)
    result = r.json()
    if result.get('is_anomaly'):
        anomalies += 1
        print(f"  ANOMALY row {i} | "
              f"severity={result['severity']} | "
              f"RT={row['response_time_ms']}ms")
    time.sleep(0.02)

print(f"\nDone! {anomalies} anomalies detected in 200 logs.")