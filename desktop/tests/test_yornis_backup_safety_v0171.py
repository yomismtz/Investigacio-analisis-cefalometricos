from __future__ import annotations

import sqlite3
from contextlib import closing
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from research_db import ResearchDB, _schema_needs_migration_snapshot
from yornis_backup_v015 import create_backup, restore_backup_archive, verify_backup


class ResearchDataProtectionTests(unittest.TestCase):
    def test_old_schema_is_snapshotted_before_columns_are_migrated(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "research.sqlite3"
            con = sqlite3.connect(path)
            try:
                con.executescript("""
                    CREATE TABLE studies (id INTEGER PRIMARY KEY);
                    CREATE TABLE cases (id INTEGER PRIMARY KEY, study_id INTEGER, status TEXT, file_hash TEXT);
                    CREATE TABLE landmarks (id INTEGER PRIMARY KEY, case_id INTEGER, protocol_version INTEGER);
                    CREATE TABLE results (id INTEGER PRIMARY KEY, case_id INTEGER, protocol_version INTEGER);
                    INSERT INTO studies(id) VALUES (1);
                    INSERT INTO cases(id,study_id,status,file_hash) VALUES (7,1,'complete','abc');
                    INSERT INTO landmarks(id,case_id,protocol_version) VALUES (8,7,1);
                    INSERT INTO results(id,case_id,protocol_version) VALUES (9,7,1);
                """)
            finally:
                con.close()
            self.assertTrue(_schema_needs_migration_snapshot(path))
            db = ResearchDB(path)
            self.assertTrue(db.pre_migration_snapshot.is_file())
            with closing(sqlite3.connect(db.pre_migration_snapshot)) as old:
                self.assertEqual(old.execute("SELECT file_hash FROM cases WHERE id=7").fetchone()[0], "abc")
            with db.connect() as con:
                case_columns = {r[1] for r in con.execute("PRAGMA table_info(cases)")}
                self.assertIn("image_revision", case_columns)
                for table in ("landmarks", "results"):
                    columns = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
                    self.assertTrue({"image_hash", "image_revision"}.issubset(columns))
            self.assertFalse(_schema_needs_migration_snapshot(path))

    def test_plain_backup_has_manifest_hashes_and_valid_sqlite(self):
        with tempfile.TemporaryDirectory() as temp:
            db = ResearchDB(Path(temp) / "research.sqlite3")
            study_id = db.create_study("Backup integrity")
            study_root = Path(db.db_path).parent / f"study_{study_id:04d}"
            study_root.mkdir(parents=True, exist_ok=True)
            (study_root / "radiograph.bin").write_bytes(b"radiograph-test-data")
            target = Path(temp) / "plain-backup.zip"
            create_backup(db, study_id, target)
            result = verify_backup(target)
            self.assertTrue(result["valid"])
            self.assertEqual(result["study_title"], "Backup integrity")
            self.assertEqual(result["study_id"], study_id)
            self.assertFalse(result["encrypted"])
            self.assertEqual(result["database_integrity"], "ok")
            self.assertGreaterEqual(result["file_count"], 2)

    def test_restore_creates_isolated_copy_and_refuses_existing_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db = ResearchDB(root / "active" / "research.sqlite3")
            study_id = db.create_study("Restore preview study")
            study_root = Path(db.db_path).parent / f"study_{study_id:04d}"
            study_root.mkdir(parents=True, exist_ok=True)
            (study_root / "image.dat").write_bytes(b"image-content")
            backup = root / "study.zip"
            create_backup(db, study_id, backup, "restore-pass")
            active_before = Path(db.db_path).read_bytes()
            destination = root / "recovered"
            result = restore_backup_archive(db, backup, destination, "restore-pass")
            self.assertEqual(result["integrity"], "ok")
            self.assertEqual(result["study_id"], study_id)
            self.assertEqual(result["files_restored"], 1)
            self.assertEqual((destination / "study_files" / "image.dat").read_bytes(), b"image-content")
            self.assertTrue(Path(result["database"]).is_file())
            self.assertEqual(Path(db.db_path).read_bytes(), active_before)
            with self.assertRaises(FileExistsError):
                restore_backup_archive(db, backup, destination, "restore-pass")

    def test_wrong_password_does_not_create_restore_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db = ResearchDB(root / "research.sqlite3")
            study_id = db.create_study("Password check")
            backup = root / "encrypted.zip"
            create_backup(db, study_id, backup, "correct-password")
            destination = root / "must-not-exist"
            with self.assertRaises(Exception):
                restore_backup_archive(db, backup, destination, "wrong-password")
            self.assertFalse(destination.exists())

    def test_aes_backup_requires_correct_passphrase_and_verifies(self):
        with tempfile.TemporaryDirectory() as temp:
            db = ResearchDB(Path(temp) / "research.sqlite3")
            study_id = db.create_study("Encrypted backup")
            target = Path(temp) / "encrypted-backup.zip"
            create_backup(db, study_id, target, "a-strong-test-passphrase")
            result = verify_backup(target, "a-strong-test-passphrase")
            self.assertTrue(result["valid"])
            self.assertTrue(result["encrypted"])
            with self.assertRaises(Exception):
                verify_backup(target, "incorrect-passphrase")


if __name__ == "__main__":
    unittest.main()
