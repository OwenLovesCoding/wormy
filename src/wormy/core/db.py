import sqlite3
import os
import json
import time
from pathlib import Path

DB_PATH = Path(".wormy/db.sqlite")

def get_db():
    os.makedirs(DB_PATH.parent, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    _init_db(conn)
    return conn

def _init_db(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT,
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT,
            version_tag TEXT,
            vmo_json TEXT,
            sha256 TEXT,
            parent_tag TEXT,
            branch TEXT DEFAULT 'main',
            created_at TEXT,
            pushed_at TEXT,
            FOREIGN KEY(project_id) REFERENCES projects(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            version_id INTEGER,
            timestamp_ms INTEGER,
            text TEXT,
            author TEXT,
            resolved BOOLEAN DEFAULT 0,
            resolved_note TEXT,
            FOREIGN KEY(version_id) REFERENCES versions(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()

def init_project(conn, project_id, name):
    conn.execute(
        "INSERT OR IGNORE INTO projects (id, name, created_at) VALUES (?, ?, ?)",
        (project_id, name, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
    )
    conn.commit()

def get_project(conn, project_id):
    cur = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,))
    return cur.fetchone()

def save_version(conn, project_id, vmo, tag=None):
    if not tag:
        cur = conn.execute("SELECT COUNT(*) as cnt FROM versions WHERE project_id = ?", (project_id,))
        count = cur.fetchone()["cnt"]
        tag = f"v{count+1}"
    conn.execute(
        """INSERT INTO versions (project_id, version_tag, vmo_json, sha256, parent_tag, branch, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (project_id, tag, json.dumps(vmo), vmo["sha256"], vmo.get("parent_version"), vmo.get("branch", "main"), vmo["timestamp"]),
    )
    conn.commit()
    return tag

def get_version_vmo(conn, tag, project_id=None):
    if project_id:
        cur = conn.execute(
            "SELECT vmo_json FROM versions WHERE version_tag = ? AND project_id = ? ORDER BY id DESC LIMIT 1",
            (tag, project_id),
        )
    else:
        cur = conn.execute(
            "SELECT vmo_json FROM versions WHERE version_tag = ? ORDER BY id DESC LIMIT 1",
            (tag,),
        )
    row = cur.fetchone()
    if row:
        return json.loads(row[0])
    return None

def get_version_vmo_by_tag(conn, project_id, tag):
    return get_version_vmo(conn, tag, project_id)

def get_version_id(conn, project_id, tag):
    cur = conn.execute(
        "SELECT id FROM versions WHERE project_id = ? AND version_tag = ?",
        (project_id, tag)
    )
    row = cur.fetchone()
    return row[0] if row else None

def save_comment(conn, project_id, version_tag, timestamp_ms, text, author="unknown"):
    vid = get_version_id(conn, project_id, version_tag)
    if not vid:
        return
    conn.execute(
        "INSERT INTO comments (version_id, timestamp_ms, text, author) VALUES (?, ?, ?, ?)",
        (vid, timestamp_ms, text, author),
    )
    conn.commit()

def get_comments_for_version(conn, project_id, version_tag):
    vid = get_version_id(conn, project_id, version_tag)
    if not vid:
        return []
    cur = conn.execute(
        "SELECT timestamp_ms, text, resolved FROM comments WHERE version_id = ? ORDER BY timestamp_ms",
        (vid,)
    )
    return [(row[0], row[1], row[2]) for row in cur.fetchall()]

def set_config(conn, key, value):
    conn.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)", (key, value))
    conn.commit()

def get_config(conn, key):
    cur = conn.execute("SELECT value FROM config WHERE key = ?", (key,))
    row = cur.fetchone()
    return row[0] if row else None