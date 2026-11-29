"""Модуль работы с базой данных SQLite для DeadlineBot.

Данные хранятся в локальном файле deadlines.db рядом с этим модулем и
сохраняются между перезапусками программы.

Запуск `python database.py` создаёт базу (если её нет), добавляет тестовую
запись и выводит содержимое на экран.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "deadlines.db"

# CREATE TABLE IF NOT EXISTS: таблицы создаются только если их ещё нет,
# поэтому схему можно безопасно выполнять при каждом запуске.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id     INTEGER PRIMARY KEY,
    first_name  TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', '+3 hours'))
);

CREATE TABLE IF NOT EXISTS deadlines (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    subject       TEXT NOT NULL,
    title         TEXT NOT NULL,
    due_at        TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'done')),
    reminded_24h  INTEGER NOT NULL DEFAULT 0,
    reminded_3h   INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_deadlines_user_status
    ON deadlines (user_id, status, due_at);
"""


@contextmanager
def connect(db_path: Path = DB_PATH):
    """Открывает соединение, сохраняет изменения и закрывает его."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Создаёт файл базы и таблицы, если они ещё отсутствуют."""
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)


def list_tables(db_path: Path = DB_PATH) -> list[str]:
    """Возвращает названия пользовательских таблиц в базе."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    return [row["name"] for row in rows]


def add_user(user_id: int, first_name: str | None = None,
             db_path: Path = DB_PATH) -> None:
    """Добавляет пользователя или обновляет его имя, если он уже есть."""
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO users (user_id, first_name) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET first_name = excluded.first_name",
            (user_id, first_name),
        )


def add_deadline(user_id: int, subject: str, title: str, due_at: str,
                 db_path: Path = DB_PATH) -> int:
    """Сохраняет дедлайн и возвращает его номер (id).

    due_at хранится строкой в формате «ГГГГ-ММ-ДД ЧЧ:ММ» по московскому времени.
    """
    with connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO deadlines (user_id, subject, title, due_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, subject, title, due_at),
        )
        return cursor.lastrowid


def get_active_deadlines(user_id: int, db_path: Path = DB_PATH) -> list[dict]:
    """Возвращает активные дедлайны пользователя, ближайшие сроки первыми."""
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT id, subject, title, due_at, status, reminded_24h, reminded_3h "
            "FROM deadlines WHERE user_id = ? AND status = 'active' "
            "ORDER BY due_at",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def _demo() -> None:
    """Проверка: инициализация, запись тестовой строки и чтение."""
    test_user_id = 1
    test_deadline = ("Программирование", "Курсовая работа", "2026-12-20 23:59")

    init_db()
    print(f"База данных готова: {DB_PATH.name}")
    print("Таблицы:", ", ".join(list_tables()))

    add_user(test_user_id, "Тестовый пользователь")
    already_saved = any(
        (d["subject"], d["title"], d["due_at"]) == test_deadline
        for d in get_active_deadlines(test_user_id)
    )
    if already_saved:
        print("Тестовая запись уже есть в базе, повторно не добавляется.")
    else:
        new_id = add_deadline(test_user_id, *test_deadline)
        print(f"Тестовая запись добавлена, id = {new_id}")

    print("Дедлайны пользователя 1:")
    for d in get_active_deadlines(test_user_id):
        print(f"  #{d['id']} | {d['subject']} | {d['title']} | до {d['due_at']}")


if __name__ == "__main__":
    _demo()
