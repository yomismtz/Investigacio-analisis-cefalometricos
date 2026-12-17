from __future__ import annotations

"""Verified, optionally AES-encrypted backups for YOM DENTAL research studies."""

import hashlib
import json
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from research_db import ResearchDB

_INSTALLED = False
_DATABASE_MEMBER = "database/yornis_research.sqlite3"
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


def verify_backup(target: str | Path, secret: str = "") -> dict:
    """Verify archive paths, SHA-256 manifest and SQLite integrity without extracting files."""
    with _archive_reader(target, secret) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("El respaldo contiene nombres de archivo duplicados.")
        for name in names:
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("El respaldo contiene una ruta insegura.")
        if _MANIFEST_MEMBER not in names or _DATABASE_MEMBER not in names:
            raise ValueError("El respaldo no contiene manifiesto y base de datos.")
        manifest = json.loads(archive.read(_MANIFEST_MEMBER).decode("utf-8"))
        expected = manifest.get("files", {})
        if set(expected) != set(names) - {_MANIFEST_MEMBER}:
            raise ValueError("El contenido del respaldo no coincide con su manifiesto.")
        for name, digest in expected.items():
            if _sha256(archive.read(name)) != digest:
                raise ValueError(f"La verificación SHA-256 falló para {name}.")
        database_bytes = archive.read(_DATABASE_MEMBER)
    with tempfile.TemporaryDirectory(prefix="yornis_backup_verify_") as temp_dir:
        database_path = Path(temp_dir) / "research.sqlite3"
        database_path.write_bytes(database_bytes)
        with sqlite3.connect(database_path) as con:
            integrity = con.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise sqlite3.DatabaseError(f"La base de datos del respaldo no superó integrity_check: {integrity}")
    return {
        "valid": True,
        "encrypted": bool(manifest.get("encrypted")),
        "file_count": len(expected),
        "created_at": manifest.get("created_at", ""),
        "database_integrity": integrity,
    }


def create_backup(db, study_id: int, target: str | Path, secret: str = "") -> str:
    """Create a transaction-consistent backup and verify it before reporting success."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    root = db.study_root(study_id) if hasattr(db, "study_root") else Path(db.db_path).parent / f"study_{study_id:04d}"
    with tempfile.TemporaryDirectory(prefix="yornis_backup_") as temp_dir:
        snapshot = Path(temp_dir) / "yornis_research.sqlite3"
        with sqlite3.connect(db.db_path, timeout=15) as source:
            with sqlite3.connect(snapshot) as destination:
                source.backup(destination)
                integrity = destination.execute("PRAGMA integrity_check").fetchone()[0]
                if integrity != "ok":
                    raise sqlite3.DatabaseError(f"La base de datos no superó integrity_check: {integrity}")
        payload = {_DATABASE_MEMBER: snapshot.read_bytes()}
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
            "database_integrity": integrity,
            "files": {name: _sha256(data) for name, data in payload.items()},
        }
        if secret:
            import pyzipper
            with pyzipper.AESZipFile(
                target, "w", compression=zipfile.ZIP_DEFLATED,
                encryption=pyzipper.WZ_AES,
            ) as archive:
                archive.setpassword(secret.encode("utf-8"))
                for name, data in payload.items():
                    archive.writestr(name, data)
                archive.writestr(_MANIFEST_MEMBER, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
        else:
            with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                for name, data in payload.items():
                    archive.writestr(name, data)
                archive.writestr(_MANIFEST_MEMBER, json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"))
    verify_backup(target, secret)
    if hasattr(db, "audit"):
        db.audit(study_id, "backup_created", target=str(target), encrypted=bool(secret), verified=True, sqlite_snapshot=True)
    return str(target)


def install() -> None:
    global _INSTALLED
    if _INSTALLED:
        return
    ResearchDB.yornis_backup = create_backup
    _INSTALLED = True
