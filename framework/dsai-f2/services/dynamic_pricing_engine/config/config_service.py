import sqlite3
import json
import os
import yaml
from datetime import datetime

DB_PATH = "database/config_store.db"


def init_config_db():
    os.makedirs("database", exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config_versions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version TEXT,
        config_json TEXT,
        is_active INTEGER,
        created_at TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config_audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version TEXT,
        change_description TEXT,
        changed_at TEXT
    )
    """)

    conn.commit()
    conn.close()

def bootstrap_config_from_yaml(yaml_path="config/config.yaml"):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM config_versions")
    count = cursor.fetchone()[0]

    if count > 0:
        conn.close()
        return  # already initialized

    with open(yaml_path, "r") as f:
        config_data = yaml.safe_load(f)

    version = "v1.0"
    
    cursor.execute("""
        INSERT INTO config_versions (version, config_json, is_active, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        version,
        json.dumps(config_data),
        1,
        datetime.utcnow().isoformat()
    ))

    conn.commit()
    conn.close()

def get_active_config():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT config_json FROM config_versions
        WHERE is_active=1
        ORDER BY id DESC LIMIT 1
    """)

    row = cursor.fetchone()
    conn.close()

    if row:
        return json.loads(row[0])
    else:
        raise Exception("No active config found")
    
def create_new_config_version(new_config, description):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    version = f"v{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    cursor.execute("UPDATE config_versions SET is_active=0")

    cursor.execute("""
        INSERT INTO config_versions
        (version, config_json, is_active, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        version,
        json.dumps(new_config),
        1,
        datetime.utcnow().isoformat()
    ))

    cursor.execute("""
        INSERT INTO config_audit
        (version, change_description, changed_at)
        VALUES (?, ?, ?)
    """, (
        version,
        description,
        datetime.utcnow().isoformat()
    ))

    conn.commit()
    conn.close()

    print(f" Config version created: {version}")