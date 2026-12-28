"""Private evidence storage abstraction and content-validation helpers."""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path

MAX_EVIDENCE_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt"}
ALLOWED_MEDIA_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
    "image/pjpeg",
    "image/webp",
    "text/plain",
}


class EvidenceValidationError(ValueError):
    """Raised when an uploaded evidence file fails security or format validation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def validate_magic_bytes(extension: str, content: bytes) -> bool:
    """Verify file magic bytes match the declared extension."""

    if extension == ".pdf":
        return len(content) >= 5 and content[:5] == b"%PDF-"
    if extension == ".png":
        return len(content) >= 8 and content[:8] == b"\x89PNG\r\n\x1a\n"
    if extension in {".jpg", ".jpeg"}:
        return len(content) >= 3 and content[:3] == b"\xff\xd8\xff"
    if extension == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if extension == ".txt":
        return b"\x00" not in content
    return False


@dataclass(frozen=True)
class StoredEvidenceObject:
    """Metadata returned after storing an evidence object privately."""

    object_key: str
    safe_filename: str
    extension: str
    media_type: str
    size_bytes: int
    checksum_sha256: str


class LocalPrivateStorageAdapter:
    """Store evidence bytes in a private local directory with opaque UUID object keys."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root_dir = Path(root_dir).resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def save_bytes(
        self,
        *,
        original_filename: str,
        declared_media_type: str,
        content: bytes,
    ) -> StoredEvidenceObject:
        """Validate size, extension, media type, and magic bytes, then persist privately."""

        if not content or len(content) > MAX_EVIDENCE_BYTES:
            raise EvidenceValidationError(
                "EVIDENCE_SIZE_INVALID",
                "File size must be between 1 byte and 5 MB.",
            )

        safe_name = Path(original_filename).name[:140] or "document"
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise EvidenceValidationError(
                "EVIDENCE_FILE_UNSUPPORTED",
                "Only PDF, PNG, JPG, WEBP, or TXT files are allowed.",
            )

        media = (declared_media_type or "").split(";", 1)[0].strip().lower()
        if media and media not in ALLOWED_MEDIA_TYPES:
            raise EvidenceValidationError(
                "EVIDENCE_FILE_UNSUPPORTED",
                "Declared file media type is not supported.",
            )

        if not validate_magic_bytes(ext, content):
            raise EvidenceValidationError(
                "EVIDENCE_CONTENT_MISMATCH",
                f"File contents do not match the {ext} file format.",
            )

        object_key = f"{uuid.uuid4().hex}{ext}"
        target_path = (self.root_dir / object_key).resolve()
        if target_path.parent != self.root_dir:
            raise EvidenceValidationError("EVIDENCE_PATH_INVALID", "Invalid storage path.")

        target_path.write_bytes(content)
        checksum = hashlib.sha256(content).hexdigest()
        effective_media = (
            media
            or {
                ".pdf": "application/pdf",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".txt": "text/plain",
            }[ext]
        )

        return StoredEvidenceObject(
            object_key=object_key,
            safe_filename=safe_name,
            extension=ext,
            media_type=effective_media,
            size_bytes=len(content),
            checksum_sha256=checksum,
        )

    def read_bytes(self, object_key: str) -> bytes | None:
        """Read bytes safely by opaque object key without path traversal."""

        safe_key = Path(object_key).name
        target = (self.root_dir / safe_key).resolve()
        if target.parent != self.root_dir or not target.exists():
            return None
        return target.read_bytes()

    def delete_object(self, object_key: str) -> None:
        """Remove an object from private storage."""

        safe_key = Path(object_key).name
        target = (self.root_dir / safe_key).resolve()
        if target.parent == self.root_dir and target.exists():
            target.unlink()
