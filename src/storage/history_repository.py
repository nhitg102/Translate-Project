"""Luu lich su cac lan dich do nguoi dung thuc hien.

History khac Cache: mot ban dich co the duoc lay tu cache nhung van
la mot muc lich su moi neu nguoi dung thuc hien mot yeu cau dich moi.
"""

from dataclasses import dataclass
from pathlib import Path

from src.storage.database import get_connection, initialize_database


@dataclass(frozen=True)
class HistoryEntry:
    id: int
    source_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    provider: str
    created_at: str  # SQLite CURRENT_TIMESTAMP: UTC, "YYYY-MM-DD HH:MM:SS"
    is_favorite: bool


class HistoryRepository:
    """CRUD lich su dich trong SQLite. Khong can PySide6 hoac API key."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = Path(db_path) if db_path is not None else None
        self.initialize_table()

    def initialize_table(self) -> None:
        initialize_database(self.db_path)
        with get_connection(self.db_path) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS translation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_text TEXT NOT NULL,
                    translated_text TEXT NOT NULL,
                    source_lang TEXT NOT NULL,
                    target_lang TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    is_favorite INTEGER NOT NULL DEFAULT 0
                        CHECK (is_favorite IN (0, 1)),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @staticmethod
    def _entry(row) -> HistoryEntry | None:
        if row is None:
            return None
        return HistoryEntry(
            id=row["id"],
            source_text=row["source_text"],
            translated_text=row["translated_text"],
            source_lang=row["source_lang"],
            target_lang=row["target_lang"],
            provider=row["provider"],
            created_at=row["created_at"],
            is_favorite=bool(row["is_favorite"]),
        )

    def save(
        self,
        source_text: str,
        translated_text: str,
        source_lang: str = "en",
        target_lang: str = "vi",
        provider: str = "microsoft",
    ) -> HistoryEntry:
        if not isinstance(source_text, str) or not source_text.strip():
            raise ValueError("Văn bản gốc không được để trống.")
        if not isinstance(translated_text, str) or not translated_text.strip():
            raise ValueError("Bản dịch không được để trống.")
        if any(
            not isinstance(value, str) or not value.strip()
            for value in (source_lang, target_lang, provider)
        ):
            raise ValueError("Ngôn ngữ và provider không được để trống.")

        with get_connection(self.db_path) as connection:
            cursor = connection.execute("""
                INSERT INTO translation_history (
                    source_text, translated_text, source_lang,
                    target_lang, provider
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                source_text,
                translated_text,
                source_lang.lower(),
                target_lang.lower(),
                provider.lower(),
            ))
            row = connection.execute(
                "SELECT * FROM translation_history WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return self._entry(row)

    def get_by_id(self, entry_id: int) -> HistoryEntry | None:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT * FROM translation_history WHERE id = ?",
                (entry_id,),
            ).fetchone()
            return self._entry(row)

    def list_recent(
        self,
        limit: int = 100,
        offset: int = 0,
        query: str = "",
    ) -> list[HistoryEntry]:
        if not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit phải từ 1 đến 500.")
        if not isinstance(offset, int) or offset < 0:
            raise ValueError("offset không được âm.")
        if not isinstance(query, str):
            raise ValueError("query phải là chuỗi.")

        text = query.strip()
        with get_connection(self.db_path) as connection:
            if text:
                # instr: ky tu % va _ duoc hieu la chu thuong, khong la wildcard.
                # SQLite lower() mac dinh ho tro case-insensitive chu ASCII.
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    WHERE instr(lower(source_text), lower(?)) > 0
                       OR instr(lower(translated_text), lower(?)) > 0
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """, (text, text, limit, offset)).fetchall()
            else:
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """, (limit, offset)).fetchall()
            return [self._entry(row) for row in rows]

    def set_favorite(self, entry_id: int, is_favorite: bool) -> bool:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute("""
                UPDATE translation_history
                SET is_favorite = ?
                WHERE id = ?
            """, (int(bool(is_favorite)), entry_id))
            return cursor.rowcount > 0

    def delete(self, entry_id: int) -> bool:
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM translation_history WHERE id = ?",
                (entry_id,),
            )
            return cursor.rowcount > 0

    def clear(self) -> int:
        """Xoa chi lich su, KHONG dong vao translation_cache."""
        with get_connection(self.db_path) as connection:
            cursor = connection.execute("DELETE FROM translation_history")
            return cursor.rowcount
