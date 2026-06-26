from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
import joblib
import numpy as np
from datetime import datetime
import mysql.connector

app = FastAPI(title="Production Monitor API")

# Load model
try:
    model = joblib.load('model/anomaly_model.pkl')
    scaler = joblib.load('model/scaler.pkl')
    print("Model loaded OK")
except Exception as e:
    print(f"MODEL LOAD ERROR: {e}")
    model = None
    scaler = None

# DB connection — simple direct connect, no pool
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="monitor_user",
        password="monitor123",
        database="production_monitor"
    )

class LogEntry(BaseModel):
    timestamp: Optional[str] = None
    status_code: int
    response_time_ms: float
    cpu_usage_pct: float
    memory_usage_pct: float
    error_count: int

def get_severity(rt, cpu, err):
    if rt > 800 or cpu > 90: return "CRITICAL"
    if rt > 500 or cpu > 75: return "HIGH"
    if err > 5:               return "MEDIUM"
    return "LOW"

@app.post("/api/v1/logs/ingest")
def ingest_log(log: LogEntry):
    try:
        if model is None:
            return JSONResponse(status_code=500,
                                content={"error": "Model not loaded"})

        feats = np.array([[log.response_time_ms,
                           log.cpu_usage_pct,
                           log.memory_usage_pct,
                           log.error_count]])
        scaled = scaler.transform(feats)
        pred   = model.predict(scaled)[0]
        score  = float(model.score_samples(scaled)[0])

        # ← THE FIX: wrap in bool() so FastAPI can serialize it
        is_anomaly = bool(pred == -1)

        ts = log.timestamp or datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = get_connection()
        cur  = conn.cursor()
        cur.execute(
            """INSERT INTO logs
               (timestamp, status_code, response_time_ms,
                cpu_usage_pct, memory_usage_pct,
                error_count, is_anomaly)
               VALUES (%s,%s,%s,%s,%s,%s,%s)""",
            (ts, log.status_code, log.response_time_ms,
             log.cpu_usage_pct, log.memory_usage_pct,
             log.error_count, int(is_anomaly))
        )
        log_id   = cur.lastrowid
        severity = None

        if is_anomaly:
            severity = get_severity(log.response_time_ms,
                                    log.cpu_usage_pct,
                                    log.error_count)
            cur.execute(
                """INSERT INTO alerts
                   (log_id, alert_type, severity, message)
                   VALUES (%s,%s,%s,%s)""",
                (log_id, "ANOMALY", severity,
                 f"Anomaly at {ts}. "
                 f"RT:{log.response_time_ms}ms "
                 f"CPU:{log.cpu_usage_pct}%")
            )

        conn.commit()
        cur.close()
        conn.close()

        return {
            "log_id":     int(log_id),
            "is_anomaly": is_anomaly,
            "score":      round(score, 4),
            "severity":   severity
        }

    except Exception as e:
        print(f"INGEST ERROR: {e}")
        return JSONResponse(status_code=500,
                            content={"error": str(e)})

@app.get("/api/v1/alerts/active")
def active_alerts():
    try:
        conn = get_connection()
        cur  = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT a.id, a.severity, a.message,
                   CAST(a.created_at AS CHAR) as created_at,
                   l.response_time_ms, l.status_code
            FROM   alerts a
            JOIN   logs   l ON a.log_id = l.id
            WHERE  a.resolved = 0
            ORDER  BY a.created_at DESC
            LIMIT  50
        """)
        rows = cur.fetchall()
        cur.close(); conn.close()
        return {"alerts": rows}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.put("/api/v1/alerts/{alert_id}/resolve")
def resolve(alert_id: int):
    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("UPDATE alerts SET resolved=1 WHERE id=%s", (alert_id,))
        conn.commit()
        cur.close(); conn.close()
        return {"message": f"Alert {alert_id} resolved"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.get("/api/v1/stats/summary")
def summary():
    try:
        conn = get_connection()
        cur  = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT
                COUNT(*)                        AS total,
                SUM(is_anomaly)                 AS anomalies,
                ROUND(AVG(response_time_ms), 2) AS avg_rt,
                ROUND(AVG(cpu_usage_pct), 2)    AS avg_cpu
            FROM logs
        """)
        stats = cur.fetchone()
        cur.execute(
            "SELECT COUNT(*) AS open_alerts FROM alerts WHERE resolved=0"
        )
        stats['open_alerts'] = cur.fetchone()['open_alerts']
        cur.close(); conn.close()
        # convert any remaining numpy/decimal types to plain Python
        return {k: (int(v) if hasattr(v,'__int__') and not isinstance(v,float)
                    else v)
                for k, v in stats.items()}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
    
    
