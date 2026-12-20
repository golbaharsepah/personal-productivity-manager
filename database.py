"""SQLite persistence layer for Personal Productivity Manager."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).with_name("tasks.db")
PRIORITIES = ("Low", "Medium", "High")
STATUSES = ("Pending", "Completed")


class TaskDatabase:
    """Create and manage the local SQLite database."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = str(db_path)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL DEFAULT 'General',
                    priority TEXT NOT NULL DEFAULT 'Medium'
                        CHECK (priority IN ('Low', 'Medium', 'High')),
                    due_date TEXT,
                    status TEXT NOT NULL DEFAULT 'Pending'
                        CHECK (status IN ('Pending', 'Completed')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT
                )
                """
            )

    @staticmethod
    def _validate_task(data: dict[str, Any]) -> dict[str, str | None]:
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValueError("Task title cannot be empty.")

        priority = str(data.get("priority", "Medium")).strip().title()
        if priority not in PRIORITIES:
            raise ValueError("Priority must be Low, Medium, or High.")

        category = str(data.get("category", "General")).strip() or "General"
        due_date = str(data.get("due_date") or "").strip() or None
        if due_date:
            try:
                date.fromisoformat(due_date)
            except ValueError as exc:
                raise ValueError("Due date must use YYYY-MM-DD format.") from exc

        return {
            "title": title,
            "description": str(data.get("description", "")).strip(),
            "category": category,
            "priority": priority,
            "due_date": due_date,
        }

    def add_task(self, data: dict[str, Any]) -> int:
        task = self._validate_task(data)
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._connection() as connection:
            cursor = connection.execute(
                """INSERT INTO tasks
                   (title, description, category, priority, due_date,
                    created_at, updated_at)
                   VALUES (:title, :description, :category, :priority,
                           :due_date, :now, :now)""",
                {**task, "now": now},
            )
            return int(cursor.lastrowid)

    def update_task(self, task_id: int, data: dict[str, Any]) -> None:
        task = self._validate_task(data)
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE tasks SET title=:title, description=:description,
                   category=:category, priority=:priority, due_date=:due_date,
                   updated_at=:now WHERE id=:task_id""",
                {**task, "now": now, "task_id": task_id},
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} was not found.")

    def set_completed(self, task_id: int, completed: bool = True) -> None:
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        status = "Completed" if completed else "Pending"
        completed_at = now if completed else None
        with self._connection() as connection:
            cursor = connection.execute(
                """UPDATE tasks SET status=?, completed_at=?, updated_at=?
                   WHERE id=?""",
                (status, completed_at, now, task_id),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} was not found.")

    def delete_task(self, task_id: int) -> None:
        with self._connection() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} was not found.")

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
            return dict(row) if row else None

    def list_tasks(
        self,
        status: str = "All",
        category: str = "All",
        priority: str = "All",
        search: str = "",
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        parameters: list[str] = []
        if status != "All":
            if status not in STATUSES:
                raise ValueError("Unknown task status.")
            clauses.append("status = ?")
            parameters.append(status)
        if category != "All":
            clauses.append("category = ?")
            parameters.append(category)
        if priority != "All":
            if priority not in PRIORITIES:
                raise ValueError("Unknown priority.")
            clauses.append("priority = ?")
            parameters.append(priority)
        if search.strip():
            clauses.append("(title LIKE ? OR description LIKE ? OR category LIKE ?)")
            term = f"%{search.strip()}%"
            parameters.extend([term, term, term])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connection() as connection:
            rows = connection.execute(
                f"SELECT * FROM tasks {where} ORDER BY "
                "CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, "
                "CASE WHEN due_date IS NULL THEN 1 ELSE 0 END, due_date, id DESC",
                parameters,
            ).fetchall()
            return [dict(row) for row in rows]

    def list_categories(self) -> list[str]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT DISTINCT category FROM tasks ORDER BY category COLLATE NOCASE"
            ).fetchall()
            return [str(row[0]) for row in rows]

    def get_summary(self) -> dict[str, int | float]:
        today = date.today().isoformat()
        with self._connection() as connection:
            row = connection.execute(
                """SELECT COUNT(*) AS total,
                          SUM(CASE WHEN status='Completed' THEN 1 ELSE 0 END) AS completed,
                          SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) AS pending,
                          SUM(CASE WHEN status='Pending' AND due_date IS NOT NULL
                                    AND due_date < ? THEN 1 ELSE 0 END) AS overdue
                   FROM tasks""",
                (today,),
            ).fetchone()
        total = int(row["total"] or 0)
        completed = int(row["completed"] or 0)
        return {
            "total": total,
            "completed": completed,
            "pending": int(row["pending"] or 0),
            "overdue": int(row["overdue"] or 0),
            "completion_rate": round((completed / total) * 100, 1) if total else 0.0,
        }
