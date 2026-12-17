from __future__ import annotations

"""Verified, optionally AES-encrypted, study-scoped YOM DENTAL research backups."""

import hashlib
import json
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from research_db import ResearchDB

_INSTALLED = False
_DATABASE_MEMBER = "database/yomceph_research.sqlite3"  # Legacy restore-compatible archive name.
_DATABASE_COMPAT_MEMBER = "database/yornis_research.sqlite3"
_MANIFEST_MEMBER = "manifest.json"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _archive_reader(target: str | Path, secret: str = ""):
    if secret:
        import pyzipper
        archive = pyzipper.AESZipFile(target, "r")
        archive.setpassword(secret.encode("utf-8"))
        return archive
    return zipfile.ZipFile(target, "r")


def _study_scoped_snapshot(db_path: str | Path, study_id: int, snapshot: Path) -> None:
    """Copy the live WAL database and remove every other study from the snapshot."""
    source = sqlite3.connect(db_path, timeout=15)
    destination = sqlite3.connect(snapshot)
    try:
        source.backup(destination)
        destination.execute("PRAGMA foreign_keys=OFF")
        tables = [
            row[0] for row in destination.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        ]
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            columns = {
                row[1] for row in destination.execute(f"PRAGMA table_info({quoted})").fetchall()
            }
            if table == "studies" and "id" in columns:
                destination.execute(f"DELETE FROM {quoted} WHERE id<>?", (int(study_id),))
            elif "study_id" in columns:
                destination.execute(
                    f"DELETE FROM {quoted} WHERE study_id IS NULL OR study_id<>?",
                    (int(study_id),),
                )
            elif "case_id" in columns:
                destination.execute(
                    f"DELETE FROM {quoted} WHERE case_id IS NULL OR case_id NOT IN "
                    "(SELECT id FROM cases WHERE study_id=?)",
                    (int(study_id),),
                )
        destination.commit()
        remaining = destination.execute("SELECT COUNT(*) FROM studies").fetchone()[0]
        if remaining != 1:
            raise sqlite3.DatabaseError("El respaldo no quedó limitado a una investigación.")
        actual_id = destination.execute("SELECT id FROM studies").fetchone()[0]
        if int(actual_id) != int(study_id):
            raise sqlite3.DatabaseError("La investigación del respaldo no coincide con la seleccionada.")
        integrity = destination.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise sqlite3.DatabaseError(f"La base de datos no superó integrity_check: {integrity}")
        foreign_key_errors = destination.execute("PRAGMA foreign_key_check").fetchall()
        if foreign_key_errors:
            raise sqlite3.DatabaseError("El respaldo contiene relaciones de base de datos incompletas.")
    finally:
        try:
            destination.close()
        finally:
            source.close()


def verify_backup(target: str | Path, secret: str = "") -> dict:
    """Verify safe archive paths, SHA-256 manifest and SQLite integrity without extraction."""
    with _archive_reader(target, secret) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("El respaldo contiene nombres de archivo duplicados.")
        for name in names:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or "\\" in name or not name:
                raise ValueError("El respaldo contiene una ruta insegura.")
        if _MANIFEST_MEMBER not in names:
            raise ValueError("El respaldo no contiene manifiesto.")
        database_member = _DATABASE_MEMBER if _DATABASE_MEMBER in names else _DATABASE_COMPAT_MEMBER
        if database_member not in names:
            raise ValueError("El respaldo no contiene la base de datos.")
        manifest = json.loads(archive.read(_MANIFEST_MEMBER).decode("utf-8"))
        expected = manifest.get("files", {})
        if set(expected) != set(names) - {_MANIFEST_MEMBER}:
            raise ValueError("El contenido del respaldo no coincide con su manifiesto.")
        for name, digest in expected.items():
            if _sha256(archive.read(name)) != digest:
                raise ValueError(f"La verificación SHA-256 falló para {name}.")
        database_bytes = archive.read(database_member)
    with tempfile.TemporaryDirectory(prefix="yornis_backup_verify_") as temp_dir:
        database_path = Path(temp_dir) / "research.sqlite3"
        database_path.write_bytes(database_bytes)
        with closing(sqlite3.connect(database_path)) as con:
            integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_key_errors = con.execute("PRAGMA foreign_key_check").fetchall()
            study_count = con.execute("SELECT COUNT(*) FROM studies").fetchone()[0]
            study_row = con.execute("SELECT * FROM studies LIMIT 1").fetchone()
            study_column_names = [row[1] for row in con.execute("PRAGMA table_info(studies)")]
            study_title = study_row[study_column_names.index("title")] if study_row is not None and "title" in study_column_names else ""
            restored_study_id = study_row[study_column_names.index("id")] if study_row is not None and "id" in study_column_names else manifest.get("study_id")
            case_count = 0
            case_columns = {row[1] for row in con.execute("PRAGMA table_info(cases)")}
            if "study_id" in case_columns:
                case_count = con.execute("SELECT COUNT(*) FROM cases WHERE study_id=?", (restored_study_id,)).fetchone()[0]
        if integrity != "ok" or foreign_key_errors:
            raise sqlite3.DatabaseError("La base de datos del respaldo no superó las comprobaciones de integridad.")
        if study_count != 1:
            raise ValueError("El respaldo debe contener exactamente una investigación.")
        if restored_study_id is not None and manifest.get("study_id") is not None and int(restored_study_id) != int(manifest["study_id"]):
            raise ValueError("El ID de investigación del manifiesto no coincide con la base de datos.")
    return {
        "valid": True,
        "encrypted": bool(manifest.get("encrypted")),
        "file_count": len(expected),
        "created_at": manifest.get("created_at", ""),
        "study_id": manifest.get("study_id"),
        "study_title": study_title,
        "case_count": int(case_count),
        "database_integrity": integrity,
    }


def create_backup(db, study_id: int, target: str | Path, secret: str = "") -> str:
    """Create a transaction-consistent, study-scoped backup and verify it before success."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    root = Path(db.db_path).parent / f"study_{int(study_id):04d}"
    with tempfile.TemporaryDirectory(prefix="yornis_backup_") as temp_dir:
        snapshot = Path(temp_dir) / "yomceph_research.sqlite3"
        _study_scoped_snapshot(db.db_path, study_id, snapshot)
        database_bytes = snapshot.read_bytes()
        payload = {
            _DATABASE_MEMBER: database_bytes,
            _DATABASE_COMPAT_MEMBER: database_bytes,
        }
        if root.exists():
            for path in sorted(root.rglob("*")):
                if path.is_file():
                    member = (PurePosixPath("study_files") / PurePosixPath(path.relative_to(root).as_posix())).as_posix()
                    payload[member] = path.read_bytes()
        manifest = {
            "format": "YOM-DENTAL-RESEARCH-BACKUP",
            "format_version": 1,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "study_id": int(study_id),
            "encrypted": bool(secret),
            "database_integrity": "ok",
            "files": {name: _sha256(data) for name, data in payload.items()},
        }
        manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
        if secret:
            import pyzipper
            with pyzipper.AESZipFile(
                target, "w", compression=zipfile.ZIP_DEFLATED,
                encryption=pyzipper.WZ_AES,
            ) as archive:
                archive.setpassword(secret.encode("utf-8"))
                for name, data in payload.items():
                    archive.writestr(name, data)
                archive.writestr(_MANIFEST_MEMBER, manifest_bytes)
        else:
            with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, data in payload.items():
                    archive.writestr(name, data)
                archive.writestr(_MANIFEST_MEMBER, manifest_bytes)
    verify_backup(target, secret)
    if hasattr(db, "audit"):
        db.audit(study_id, "backup_created", target=str(target), encrypted=bool(secret), verified=True, sqlite_snapshot=True)
    return str(target)


def restore_backup_archive(db, source: str | Path, destination: str | Path, secret: str = "") -> dict:
    """Verify and atomically restore an archive into a new, isolated folder.

    The destination must not exist. The active research database is never opened
    for writing and an incomplete restore is removed with its staging directory.
    """
    verification = verify_backup(source, secret)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"La carpeta de destino ya existe: {destination}")

    with tempfile.TemporaryDirectory(prefix="yornis_restore_", dir=destination.parent) as temp_dir:
        staging = Path(temp_dir) / "recovered"
        staging.mkdir()
        restored_database = staging / "database" / "yomceph_research.sqlite3"
        restored_database.parent.mkdir(parents=True, exist_ok=True)
        with _archive_reader(source, secret) as archive:
            names = archive.namelist()
            database_member = _DATABASE_MEMBER if _DATABASE_MEMBER in names else _DATABASE_COMPAT_MEMBER
            restored_database.write_bytes(archive.read(database_member))
            restored_files = 0
            for name in names:
                if not name.startswith("study_files/"):
                    continue
                relative = PurePosixPath(name).relative_to("study_files")
                output = staging / "study_files" / Path(*relative.parts)
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(archive.read(name))
                restored_files += 1
        with closing(sqlite3.connect(restored_database)) as con:
            integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_key_errors = con.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != "ok" or foreign_key_errors:
            raise sqlite3.DatabaseError("La base restaurada no superó las comprobaciones de integridad.")
        staging.rename(destination)

    return {
        "integrity": integrity,
        "database": str(destination / "database" / "yomceph_research.sqlite3"),
        "files_restored": restored_files,
        "study_id": verification.get("study_id"),
        "encrypted": verification.get("encrypted", False),
        "destination": str(destination),
    }


def install() -> None:
    global _INSTALLED
    if _INSTALLED:
        return
    ResearchDB.yornis_backup = create_backup
    ResearchDB.restore_backup_archive = restore_backup_archive
    _INSTALLED = True
