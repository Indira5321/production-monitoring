import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report
import joblib, os

df = pd.read_csv('data/raw_logs.csv')
features = ['response_time_ms','cpu_usage_pct',
            'memory_usage_pct','error_count']
X = df[features]
y = df['label']

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

model = IsolationForest(
    n_estimators=100,
    contamination=0.1,
    random_state=42
)
model.fit(X_scaled)

preds = model.predict(X_scaled)
y_pred = [1 if p==-1 else 0 for p in preds]

print("=== Model Results ===")
print(classification_report(y, y_pred,
      target_names=['Normal','Anomaly']))

joblib.dump(model, 'model/anomaly_model.pkl')
joblib.dump(scaler, 'model/scaler.pkl')
print("Model saved to model/anomaly_model.pkl")