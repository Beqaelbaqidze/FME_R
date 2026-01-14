"""Helper utilities for FME Workflow Manager."""
import os
from datetime import datetime
from pathlib import Path


def get_timestamp() -> str:
    """
    Get current timestamp in format YYYYMMDD_HHMMSS.

    Returns:
        Formatted timestamp string
    """
    return datetime.now().strftime("%Y-%m-%d_%H-%M")


def get_prefix_from_path(path: str) -> str:
    """
    Extract prefix from a path (parent folder name).

    Args:
        path: Full path to a file or directory

    Returns:
        Parent folder name as prefix
    """
    path_obj = Path(path)
    if path_obj.is_file():
        return path_obj.parent.name
    return path_obj.name


def format_gdb_name(prefix: str, timestamp: str = None) -> str:
    """
    Format GDB output name with prefix, timestamp, and 93 suffix.

    Args:
        prefix: Project prefix
        timestamp: Optional timestamp (uses current if not provided)

    Returns:
        Formatted GDB name like 'PREFIX_20240115_143022_93.gdb'
    """
    if timestamp is None:
        timestamp = get_timestamp()
    return f"{prefix}_{timestamp}_93.gdb"


def format_txt_name(prefix: str, timestamp: str = None) -> str:
    """
    Format TXT index file name with prefix, timestamp, and 93 suffix.

    Args:
        prefix: Project prefix
        timestamp: Optional timestamp (uses current if not provided)

    Returns:
        Formatted TXT name like 'PREFIX_20240115_143022_93.txt'
    """
    if timestamp is None:
        timestamp = get_timestamp()
    return f"created_93_database.txt"


def validate_path(path: str, must_exist: bool = True) -> tuple:
    """
    Validate a path exists and is accessible.

    Args:
        path: Path to validate
        must_exist: Whether path must exist

    Returns:
        Tuple of (is_valid, error_message)
    """
    if not path:
        return False, "Path is empty"

    path_obj = Path(path)

    if must_exist and not path_obj.exists():
        return False, f"Path does not exist: {path}"

    return True, None


def ensure_directory(path: str) -> Path:
    """
    Ensure a directory exists, create if necessary.

    Args:
        path: Directory path

    Returns:
        Path object
    """
    path_obj = Path(path)
    path_obj.mkdir(parents=True, exist_ok=True)
    return path_obj


def get_file_age_days(path: str) -> float:
    """
    Get the age of a file in days.

    Args:
        path: File path

    Returns:
        Age in days (float)
    """
    path_obj = Path(path)
    if not path_obj.exists():
        return -1

    mtime = datetime.fromtimestamp(path_obj.stat().st_mtime)
    age = datetime.now() - mtime
    return age.total_seconds() / (24 * 3600)


def format_size(size_bytes: int) -> str:
    """
    Format file size in human readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string (e.g., '1.5 MB')
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} PB"
