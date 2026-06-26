import mysql.connector
from mysql.connector import pooling

db_config = {
    "host": "localhost",
    "user": "indira",
    "password": "5321@Indira",
    "database": "production_monitor"
}

connection_pool = pooling.MySQLConnectionPool(
    pool_name="monitor_pool",
    pool_size=5,
    **db_config
)

def get_connection():
    return connection_pool.get_connection()