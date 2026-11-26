"""SQLite-хранилище базы знаний об объектах проекта.

Таблицы:
- objects: объекты (название, описание);
- facts: факты об объектах (раздел, заголовок, содержание, источник);
- chat_state: выбранный объект для каждого чата.
"""
import sqlite3
from datetime import datetime

from config import DB_PATH

OBJ_SELECT = """
SELECT o.*, (SELECT COUNT(*) FROM facts f WHERE f.object_id = o.id) AS fact_count
FROM objects o
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _execute(query: str, params: tuple = (), fetch: str | None = None):
    conn = _connect()
    try:
        cur = conn.execute(query, params)
        if fetch == "all":
            rows = cur.fetchall()
        elif fetch == "one":
            rows = cur.fetchone()
        else:
            rows = cur.lastrowid
        conn.commit()
        return rows
    finally:
        conn.close()


def init_db() -> None:
    conn = _connect()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS objects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_id INTEGER NOT NULL REFERENCES objects(id) ON DELETE CASCADE,
                category TEXT NOT NULL DEFAULT 'общее',
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chat_state (
                chat_id INTEGER PRIMARY KEY,
                object_id INTEGER REFERENCES objects(id) ON DELETE SET NULL
            );
            CREATE INDEX IF NOT EXISTS idx_facts_object ON facts(object_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


# ---------- Объекты ----------

def create_object(name: str, description: str = "") -> int:
    now = _now()
    try:
        return _execute(
            "INSERT INTO objects (name, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (name.strip(), description.strip(), now, now),
        )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Объект с названием «{name.strip()}» уже существует.") from exc


def list_objects():
    return _execute(OBJ_SELECT + " ORDER BY o.name", fetch="all")


def get_object(object_id: int):
    return _execute(OBJ_SELECT + " WHERE o.id = ?", (object_id,), fetch="one")


def find_object(name_or_id: str):
    """Находит объект по числовому id, точному или частичному названию."""
    arg = name_or_id.strip()
    if arg.isdigit():
        return get_object(int(arg))
    row = _execute(OBJ_SELECT + " WHERE lower(o.name) = lower(?)", (arg,), fetch="one")
    if row:
        return row
    return _execute(OBJ_SELECT + " WHERE o.name LIKE ? ORDER BY o.name LIMIT 1", (f"%{arg}%",), fetch="one")


# ---------- Выбранный объект чата ----------

def set_chat_object(chat_id: int, object_id: int) -> None:
    _execute(
        """
        INSERT INTO chat_state (chat_id, object_id) VALUES (?, ?)
        ON CONFLICT(chat_id) DO UPDATE SET object_id = excluded.object_id
        """,
        (chat_id, object_id),
    )


def get_chat_object(chat_id: int):
    return _execute(
        OBJ_SELECT
        + " JOIN chat_state s ON s.object_id = o.id WHERE s.chat_id = ?",
        (chat_id,),
        fetch="one",
    )


# ---------- Факты ----------

def add_fact(object_id: int, category: str, title: str, content: str, source: str = "") -> int:
    now = _now()
    return _execute(
        """
        INSERT INTO facts (object_id, category, title, content, source, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (object_id, (category or "общее").strip(), title.strip(), content.strip(), source.strip(), now, now),
    )


def list_facts(object_id: int):
    return _execute(
        "SELECT * FROM facts WHERE object_id = ? ORDER BY category, id",
        (object_id,),
        fetch="all",
    )


def list_facts_all():
    return _execute(
        """
        SELECT f.*, o.name AS object_name
        FROM facts f JOIN objects o ON o.id = f.object_id
        ORDER BY o.name, f.category, f.id
        """,
        fetch="all",
    )


def get_fact(fact_id: int):
    return _execute(
        """
        SELECT f.*, o.name AS object_name
        FROM facts f JOIN objects o ON o.id = f.object_id
        WHERE f.id = ?
        """,
        (fact_id,),
        fetch="one",
    )


def delete_fact(fact_id: int) -> None:
    _execute("DELETE FROM facts WHERE id = ?", (fact_id,))


def list_categories(object_id: int):
    rows = _execute(
        "SELECT DISTINCT category FROM facts WHERE object_id = ? ORDER BY category",
        (object_id,),
        fetch="all",
    )
    return [row["category"] for row in rows]
