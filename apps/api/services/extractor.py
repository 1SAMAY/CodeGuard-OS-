from __future__ import annotations

import shutil
import stat
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile, ZipInfo


DANGEROUS_SUFFIXES = {".exe", ".bat", ".cmd", ".ps1", ".sh", ".com", ".scr"}
TEXT_SAMPLE_SIZE = 1024


class ExtractionError(ValueError):
    pass


@dataclass(frozen=True)
class ExtractionResult:
    extract_dir: Path
    file_count: int
    total_lines: int
    extracted_size_bytes: int


@dataclass(frozen=True)
class ZipSafetyReport:
    file_count: int
    total_uncompressed_bytes: int
    total_compressed_bytes: int
    max_member_compression_ratio: float


def is_zip_symlink(info: ZipInfo) -> bool:
    mode = info.external_attr >> 16
    return stat.S_IFMT(mode) == stat.S_IFLNK


def normalize_member_name(member_name: str) -> PurePosixPath:
    if "\x00" in member_name:
        raise ExtractionError("ZIP contains a file name with a null byte.")

    normalized = member_name.replace("\\", "/")
    path = PurePosixPath(normalized)
    parts = path.parts

    if not parts or path.is_absolute() or normalized.startswith("/"):
        raise ExtractionError(f"ZIP contains an absolute path: {member_name}")
    if parts[0].endswith(":"):
        raise ExtractionError(f"ZIP contains a drive-qualified path: {member_name}")
    if any(":" in part for part in parts):
        raise ExtractionError(f"ZIP contains an invalid path segment: {member_name}")
    if any(part in {"..", ""} for part in parts):
        raise ExtractionError(f"ZIP contains an unsafe relative path: {member_name}")

    return path


def compression_ratio(info: ZipInfo) -> float:
    if info.file_size == 0:
        return 0
    if info.compress_size == 0:
        return float("inf")
    return info.file_size / info.compress_size


def validate_zip_member(
    info: ZipInfo,
    max_file_bytes: int,
    max_compression_ratio: int,
) -> PurePosixPath | None:
    member_path = normalize_member_name(info.filename)

    if info.is_dir():
        return None
    if is_zip_symlink(info):
        raise ExtractionError(f"ZIP contains a symlink, which is not allowed: {info.filename}")
    if member_path.suffix.lower() in DANGEROUS_SUFFIXES:
        raise ExtractionError(f"ZIP contains a blocked executable file type: {info.filename}")
    if info.file_size > max_file_bytes:
        raise ExtractionError(f"ZIP contains a file larger than the per-file limit: {info.filename}")
    ratio = compression_ratio(info)
    if ratio > max_compression_ratio:
        raise ExtractionError(f"ZIP member has a suspicious compression ratio: {info.filename}")

    return member_path


def check_zip_safety(
    zip_path: Path,
    *,
    max_file_bytes: int,
    max_total_bytes: int,
    max_file_count: int,
    max_compression_ratio: int,
) -> ZipSafetyReport:
    try:
        with ZipFile(zip_path) as archive:
            members = archive.infolist()
            if not members:
                raise ExtractionError("ZIP file is empty.")

            file_count = 0
            total_uncompressed_bytes = 0
            total_compressed_bytes = 0
            max_member_ratio = 0.0

            for info in members:
                member_path = validate_zip_member(info, max_file_bytes, max_compression_ratio)
                if member_path is None:
                    continue

                file_count += 1
                if file_count > max_file_count:
                    raise ExtractionError("ZIP contains more files than the configured limit.")

                total_uncompressed_bytes += info.file_size
                total_compressed_bytes += info.compress_size
                if total_uncompressed_bytes > max_total_bytes:
                    raise ExtractionError("ZIP extracted size exceeds the configured limit.")

                ratio = compression_ratio(info)
                if ratio > max_member_ratio:
                    max_member_ratio = ratio

            if file_count == 0:
                raise ExtractionError("ZIP does not contain any extractable files.")

            return ZipSafetyReport(
                file_count=file_count,
                total_uncompressed_bytes=total_uncompressed_bytes,
                total_compressed_bytes=total_compressed_bytes,
                max_member_compression_ratio=max_member_ratio,
            )
    except BadZipFile as exc:
        raise ExtractionError("Uploaded file is not a valid ZIP archive.") from exc


def ensure_inside_directory(base_dir: Path, target_path: Path) -> None:
    base_resolved = base_dir.resolve()
    target_resolved = target_path.resolve()
    if not target_resolved.is_relative_to(base_resolved):
        raise ExtractionError(f"ZIP entry would extract outside the project folder: {target_path}")


def count_text_lines(path: Path) -> int:
    with path.open("rb") as file:
        sample = file.read(TEXT_SAMPLE_SIZE)
        if b"\0" in sample:
            return 0

    try:
        return len(path.read_text(encoding="utf-8", errors="replace").splitlines())
    except OSError:
        return 0


def safe_extract(
    zip_path: Path,
    destination: Path,
    *,
    max_file_bytes: int,
    max_total_bytes: int,
    max_file_count: int,
    max_compression_ratio: int,
) -> ExtractionResult:
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True, exist_ok=True)

    file_count = 0
    total_lines = 0
    extracted_size_bytes = 0

    try:
        safety = check_zip_safety(
            zip_path,
            max_file_bytes=max_file_bytes,
            max_total_bytes=max_total_bytes,
            max_file_count=max_file_count,
            max_compression_ratio=max_compression_ratio,
        )
        with ZipFile(zip_path) as archive:
            for info in archive.infolist():
                member_path = validate_zip_member(info, max_file_bytes, max_compression_ratio)
                if member_path is None:
                    continue

                target_path = destination / Path(*member_path.parts)
                ensure_inside_directory(destination, target_path)
                target_path.parent.mkdir(parents=True, exist_ok=True)

                with archive.open(info) as source, target_path.open("wb") as target:
                    shutil.copyfileobj(source, target)

                file_count += 1
                extracted_size_bytes += info.file_size
                total_lines += count_text_lines(target_path)
    except BadZipFile as exc:
        raise ExtractionError("Uploaded file is not a valid ZIP archive.") from exc
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise

    if file_count == 0:
        shutil.rmtree(destination, ignore_errors=True)
        raise ExtractionError("ZIP does not contain any extractable files.")

    return ExtractionResult(
        extract_dir=destination,
        file_count=safety.file_count,
        total_lines=total_lines,
        extracted_size_bytes=extracted_size_bytes,
    )


def list_zip_members(zip_path: Path) -> list[str]:
    with ZipFile(zip_path) as archive:
        return archive.namelist()
