import os
import sqlite3
import threading

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(PROJECT_ROOT, "files_index.sqlite3")

init_lock = threading.Lock()
initialized = False

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    path      TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    norm      TEXT NOT NULL,
    stem_norm TEXT NOT NULL,
    is_dir    INTEGER NOT NULL,
    depth     INTEGER NOT NULL,
    parent    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entries_norm   ON entries (is_dir, norm);
CREATE INDEX IF NOT EXISTS idx_entries_stem   ON entries (is_dir, stem_norm);
CREATE INDEX IF NOT EXISTS idx_entries_parent ON entries (parent);
CREATE TABLE IF NOT EXISTS dirs (
    path     TEXT PRIMARY KEY,
    mtime_ns INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

"""

ENTRY_COLUMNS = "name, norm, stem_norm, path, is_dir, depth"


def connect(timeout: float = 60) -> sqlite3.Connection:
    """Нове підключення (кожен потік працює зі своїм)."""
    global initialized
    with init_lock:
        first = not initialized
        initialized = True

    conn = sqlite3.connect(DB_PATH, timeout=timeout)
    if first:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        conn.commit()
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


def get_meta(conn, key: str, default=None):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_meta(conn, key: str, value: str):
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))


def count_entries(conn=None) -> int:
    own = conn is None
    conn = conn or connect()
    try:
        return conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    finally:
        if own:
            conn.close()



def delete_subtree(conn, path: str):
    """Видаляє папку з усім вмістом (з entries і dirs)."""
    prefix = path.rstrip("\\/") + os.sep
    for table in ("entries", "dirs"):
        conn.execute(f"DELETE FROM {table} WHERE path = ? OR substr(path, 1, ?) = ?", (path, len(prefix), prefix))


def clear_all(conn):
    """Повністю очищає індекс (entries, dirs) і службові мітки сканування."""
    conn.execute("DELETE FROM entries")
    conn.execute("DELETE FROM dirs")
    conn.execute("DELETE FROM meta WHERE key IN ('roots', 'last_full_scan')")
    conn.commit()


def delete_path(path: str):
    """Видаляє запис і його піддерево з індексу."""
    try:
        conn = connect(timeout=0.3)
    except sqlite3.Error:
        return
    try:
        delete_subtree(conn, path)
        conn.commit()
    except sqlite3.OperationalError:
        pass
    finally:
        conn.close()


def query_entries(sql_where: str, params: tuple, limit: int = 5000) -> list:
    from core import control
    conn = connect(timeout=5)
    conn.set_progress_handler(lambda: 1 if control.is_cancelled() else 0, 20000)
    try:
        cur = conn.execute(f"SELECT {ENTRY_COLUMNS} FROM entries WHERE {sql_where} LIMIT ?", (*params, limit))
        return cur.fetchall()
    except sqlite3.OperationalError:
        control.raise_if_cancelled()
        raise
    finally:
        conn.close()
