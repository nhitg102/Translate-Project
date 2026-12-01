"""Kiem thu HistoryRepository bang database tam, khong can API/PySide6."""
import tempfile
import unittest
from pathlib import Path

from src.storage.history_repository import HistoryRepository
from src.storage.cache_repository import CacheRepository


class TestHistoryRepository(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "history_test.db"
        self.repo = HistoryRepository(db_path=self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def _save(self, text="Hello", result="Xin chào"):
        return self.repo.save(text, result, "en", "vi", "microsoft")

    def test_save_and_get_by_id(self):
        entry = self._save()
        self.assertGreater(entry.id, 0)
        self.assertEqual(entry.source_text, "Hello")
        self.assertEqual(entry.translated_text, "Xin chào")
        self.assertEqual(entry.source_lang, "en")
        self.assertEqual(entry.target_lang, "vi")
        self.assertEqual(entry.provider, "microsoft")
        self.assertFalse(entry.is_favorite)
        self.assertTrue(entry.created_at)
        self.assertEqual(self.repo.get_by_id(entry.id), entry)

    def test_reopen_database_preserves_history(self):
        entry = self._save()
        another_repo = HistoryRepository(db_path=self.db_path)
        self.assertEqual(another_repo.get_by_id(entry.id), entry)

    def test_same_text_can_be_saved_multiple_times(self):
        a = self._save()
        b = self._save()
        self.assertNotEqual(a.id, b.id)
        self.assertEqual(len(self.repo.list_recent()), 2)

    def test_list_recent_newest_first_and_pagination(self):
        first = self._save("A", "a")
        second = self._save("B", "b")
        third = self._save("C", "c")
        self.assertEqual(
            [r.id for r in self.repo.list_recent(limit=2)],
            [third.id, second.id],
        )
        self.assertEqual(
            [r.id for r in self.repo.list_recent(limit=2, offset=2)],
            [first.id],
        )

    def test_search_text(self):
        self._save("Hello world", "Xin chào thế giới")
        self._save("Good morning", "Chào buổi sáng")
        self.assertEqual(len(self.repo.list_recent(query="HELLO")), 1)
        self.assertEqual(len(self.repo.list_recent(query="sáng")), 1)
        self.assertEqual(len(self.repo.list_recent(query="unknown")), 0)

    def test_search_wildcards_are_literal(self):
        self._save("20% OFF", "Giảm giá")
        self._save("Good morning", "Chào buổi sáng")
        self.assertEqual(len(self.repo.list_recent(query="%")), 1)

    def test_toggle_favorite(self):
        entry = self._save()
        self.assertTrue(self.repo.set_favorite(entry.id, True))
        self.assertTrue(self.repo.get_by_id(entry.id).is_favorite)
        self.assertTrue(self.repo.set_favorite(entry.id, False))
        self.assertFalse(self.repo.get_by_id(entry.id).is_favorite)
        self.assertFalse(self.repo.set_favorite(999999, True))

    def test_delete_single_entry(self):
        a = self._save("A", "a")
        b = self._save("B", "b")
        self.assertTrue(self.repo.delete(a.id))
        self.assertIsNone(self.repo.get_by_id(a.id))
        self.assertIsNotNone(self.repo.get_by_id(b.id))
        self.assertFalse(self.repo.delete(a.id))

    def test_clear_history_does_not_clear_cache(self):
        CacheRepository.initialize_table(self.db_path)
        CacheRepository.save("Hello", "Xin chào", db_path=self.db_path)
        self._save()
        self._save("World", "Thế giới")
        self.assertEqual(self.repo.clear(), 2)
        self.assertEqual(self.repo.list_recent(), [])
        self.assertEqual(
            CacheRepository.get("Hello", db_path=self.db_path), "Xin chào"
        )


    def test_favorite_survives_delete_from_history(self):
        entry = self._save("Protected", "Được lưu")
        self.repo.set_favorite(entry.id, True)
        self.assertTrue(self.repo.delete(entry.id))
        self.assertEqual(self.repo.list_recent(), [])
        saved = self.repo.get_by_id(entry.id)
        self.assertIsNotNone(saved)
        self.assertTrue(saved.is_favorite)
        self.assertTrue(saved.is_deleted)
        self.assertEqual([x.id for x in self.repo.list_favorites()], [entry.id])
        self.assertFalse(self.repo.delete(entry.id))  # Already hidden.

    def test_favorite_older_than_recent_100_still_listed(self):
        favorite = self._save("Old", "Cũ")
        self.repo.set_favorite(favorite.id, True)
        for index in range(101):
            self._save(f"New {index}", f"Mới {index}")
        self.assertNotIn(favorite.id, [x.id for x in self.repo.list_recent(limit=100)])
        self.assertIn(favorite.id, [x.id for x in self.repo.list_favorites()])

    def test_clear_preserves_favorites_and_cache(self):
        CacheRepository.initialize_table(self.db_path)
        CacheRepository.save("Hello", "Xin chào", db_path=self.db_path)
        favorite = self._save("Save me", "Giữ lại")
        nonfavorite = self._save("Discard", "Bỏ")
        self.repo.set_favorite(favorite.id, True)
        self.assertEqual(self.repo.clear(), 2)
        self.assertEqual(self.repo.list_recent(), [])
        self.assertEqual([x.id for x in self.repo.list_favorites()], [favorite.id])
        self.assertIsNone(self.repo.get_by_id(nonfavorite.id))
        self.assertEqual(CacheRepository.get("Hello", db_path=self.db_path), "Xin chào")

    def test_unfavorite_hidden_record_deletes_orphan(self):
        favorite = self._save()
        self.repo.set_favorite(favorite.id, True)
        self.repo.delete(favorite.id)
        self.assertTrue(self.repo.set_favorite(favorite.id, False))
        self.assertIsNone(self.repo.get_by_id(favorite.id))

    def test_delete_permanently_requires_explicit_repo_method(self):
        favorite = self._save()
        self.repo.set_favorite(favorite.id, True)
        self.repo.delete(favorite.id)
        self.assertTrue(self.repo.delete_permanently(favorite.id))
        self.assertEqual(self.repo.list_favorites(), [])
        self.assertFalse(self.repo.delete_permanently(favorite.id))

    def test_legacy_database_migration_does_not_erase_records(self):
        import sqlite3
        legacy_db = Path(self.temp_dir.name) / "legacy.db"
        with sqlite3.connect(legacy_db) as connection:
            connection.execute("""
                CREATE TABLE translation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_text TEXT NOT NULL,
                    translated_text TEXT NOT NULL,
                    source_lang TEXT NOT NULL,
                    target_lang TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    is_favorite INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            connection.execute("""
                INSERT INTO translation_history (
                    source_text, translated_text,
                    source_lang, target_lang, provider, is_favorite
                ) VALUES ('hello', 'chào', 'en', 'vi', 'microsoft', 1)
            """)
        migrated = HistoryRepository(legacy_db)
        self.assertEqual(len(migrated.list_recent()), 1)
        self.assertEqual(len(migrated.list_favorites()), 1)
        self.assertFalse(migrated.list_favorites()[0].is_deleted)
        # Reopening must also be safe.
        HistoryRepository(legacy_db)

    def test_invalid_inputs_and_limits(self):
        with self.assertRaises(ValueError):
            self._save("   ", "Xin chào")
        with self.assertRaises(ValueError):
            self._save("Hello", "")
        with self.assertRaises(ValueError):
            self.repo.list_recent(limit=0)
        with self.assertRaises(ValueError):
            self.repo.list_recent(limit=501)
        with self.assertRaises(ValueError):
            self.repo.list_recent(offset=-1)


if __name__ == "__main__":
    unittest.main()
