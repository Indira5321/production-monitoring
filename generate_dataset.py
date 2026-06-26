import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

n_normal = 9000
n_anomaly = 1000
total = n_normal + n_anomaly

timestamps = [datetime(2025,1,1) + timedelta(seconds=i*10) for i in range(total)]
status_codes = (
    [random.choice([200,200,200,201,204]) for _ in range(n_normal)] +
    [random.choice([500,503,404,429,502]) for _ in range(n_anomaly)]
)
response_times = (
    list(np.random.normal(120, 20, n_normal)) +
    list(np.random.normal(850, 150, n_anomaly))
)
cpu_usage = (
    list(np.random.normal(35, 10, n_normal)) +
    list(np.random.normal(88, 8, n_anomaly))
)
memory_usage = (
    list(np.random.normal(45, 12, n_normal)) +
    list(np.random.normal(82, 10, n_anomaly))
)
error_counts = (
    list(np.random.poisson(0.5, n_normal)) +
    list(np.random.poisson(8, n_anomaly))
)
labels = [0]*n_normal + [1]*n_anomaly

idx = list(range(total))
random.shuffle(idx)

df = pd.DataFrame({
    'timestamp': [str(timestamps[i]) for i in idx],
    'status_code': [status_codes[i] for i in idx],
    'response_time_ms': [round(response_times[i],2) for i in idx],
    'cpu_usage_pct': [round(min(max(cpu_usage[i],0),100),2) for i in idx],
    'memory_usage_pct': [round(min(max(memory_usage[i],0),100),2) for i in idx],
    'error_count': [max(0,error_counts[i]) for i in idx],
    'label': [labels[i] for i in idx]
})

df.to_csv('data/raw_logs.csv', index=False)
print(f"Created {len(df)} rows | {df['label'].sum()} anomalies")