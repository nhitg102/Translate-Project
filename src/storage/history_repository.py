"""SQLite History/Favorites. Favorites must survive history removal."""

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
    created_at: str
    is_favorite: bool
    is_deleted: bool = False  # Hidden from History, but potentially still Favorite.


class HistoryRepository:
    """History and Favorites share records but have independent visibility."""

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
                    is_deleted INTEGER NOT NULL DEFAULT 0
                        CHECK (is_deleted IN (0, 1)),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Migration for users with the old database; preserves existing records.
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(translation_history)")
            }
            if "is_deleted" not in columns:
                connection.execute("""
                    ALTER TABLE translation_history
                    ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0
                    CHECK (is_deleted IN (0, 1))
                """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_history_visibility
                ON translation_history (is_deleted, id DESC)
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_history_favorites
                ON translation_history (is_favorite, id DESC)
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
            is_deleted=bool(row["is_deleted"]),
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
        """Includes hidden Favorites so other features can open them."""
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
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    WHERE is_deleted = 0
                      AND (
                         instr(lower(source_text), lower(?)) > 0
                         OR instr(lower(translated_text), lower(?)) > 0
                      )
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """, (text, text, limit, offset)).fetchall()
            else:
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    WHERE is_deleted = 0
                    ORDER BY id DESC
                    LIMIT ? OFFSET ?
                """, (limit, offset)).fetchall()
            return [self._entry(row) for row in rows]

    def list_favorites(self, query: str = "") -> list[HistoryEntry]:
        """Return all Favorites, even deleted/older than the latest 100 History."""
        if not isinstance(query, str):
            raise ValueError("query phải là chuỗi.")

        text = query.strip()
        with get_connection(self.db_path) as connection:
            if text:
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    WHERE is_favorite = 1
                      AND (
                          instr(lower(source_text), lower(?)) > 0
                          OR instr(lower(translated_text), lower(?)) > 0
                      )
                    ORDER BY id DESC
                """, (text, text)).fetchall()
            else:
                rows = connection.execute("""
                    SELECT * FROM translation_history
                    WHERE is_favorite = 1
                    ORDER BY id DESC
                """).fetchall()
            return [self._entry(row) for row in rows]

    def set_favorite(self, entry_id: int, is_favorite: bool) -> bool:
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                "SELECT is_deleted FROM translation_history WHERE id = ?",
                (entry_id,),
            ).fetchone()
            if row is None:
                return False

            # If it no longer belongs to History and user unstars it,
            # nothing needs to be retained.
            if row["is_deleted"] and not is_favorite:
                connection.execute(
                    "DELETE FROM translation_history WHERE id = ?",
                    (entry_id,),
                )
            else:
                connection.execute("""
                    UPDATE translation_history
                    SET is_favorite = ?
                    WHERE id = ?
                """, (int(bool(is_favorite)), entry_id))
            return True

    def delete(self, entry_id: int) -> bool:
        """Remove from History only; keep Favorite records in SQLite."""
        with get_connection(self.db_path) as connection:
            row = connection.execute("""
                SELECT is_favorite FROM translation_history
                WHERE id = ? AND is_deleted = 0
            """, (entry_id,)).fetchone()
            if row is None:
                return False
            if row["is_favorite"]:
                connection.execute("""
                    UPDATE translation_history SET is_deleted = 1
                    WHERE id = ?
                """, (entry_id,))
            else:
                connection.execute(
                    "DELETE FROM translation_history WHERE id = ?",
                    (entry_id,),
                )
            return True

    def delete_permanently(self, entry_id: int) -> bool:
        """Explicit permanent deletion (e.g. after a UI confirmation)."""
        with get_connection(self.db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM translation_history WHERE id = ?",
                (entry_id,),
            )
            return cursor.rowcount > 0

    def clear(self) -> int:
        """Clear visible History only, retain Favorites and translation_cache."""
        with get_connection(self.db_path) as connection:
            n = connection.execute("""
                SELECT COUNT(*) FROM translation_history
                WHERE is_deleted = 0
            """).fetchone()[0]
            connection.execute("""
                UPDATE translation_history SET is_deleted = 1
                WHERE is_deleted = 0 AND is_favorite = 1
            """)
            connection.execute("""
                DELETE FROM translation_history WHERE is_favorite = 0
            """)
            return n
