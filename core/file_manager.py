"""File management operations module."""
import os
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Tuple, Optional

from .logger import WorkflowLogger
from utils.helpers import get_file_age_days, format_size


class FileManager:
    """Handles file copy, delete, and cleanup operations."""

    def __init__(self, logger: WorkflowLogger = None):
        """
        Initialize File Manager.

        Args:
            logger: WorkflowLogger instance
        """
        self.logger = logger

    def _log(self, level: str, message: str):
        """Log message if logger is available."""
        if self.logger:
            getattr(self.logger, level)(message)

    def copy_gdb(self, source_gdb: str, destination_dir: str) -> tuple:
        """
        Copy a GDB folder to destination directory.

        Args:
            source_gdb: Path to source GDB
            destination_dir: Destination directory path

        Returns:
            Tuple of (success: bool, dest_path: str, message: str)
        """
        source = Path(source_gdb)
        dest_dir = Path(destination_dir)

        if not source.exists():
            error_msg = f"Source GDB not found: {source_gdb}"
            self._log('error', error_msg)
            return False, "", error_msg

        dest_dir.mkdir(parents=True, exist_ok=True)

        dest_path = dest_dir / source.name

        self._log('info', f"Copying GDB: {source.name}")
        self._log('debug', f"From: {source_gdb}")
        self._log('debug', f"To: {dest_path}")

        try:
            if dest_path.exists():
                self._log('warning', f"Destination exists, removing: {dest_path}")
                shutil.rmtree(dest_path)

            shutil.copytree(source, dest_path)

            self._log('success', f"GDB copied successfully: {source.name}")
            return True, str(dest_path), "Copy successful"

        except Exception as e:
            error_msg = f"Failed to copy GDB: {str(e)}"
            self._log('error', error_msg)
            return False, "", error_msg

    def delete_gdb(self, gdb_path: str) -> tuple:
        """
        Delete a GDB folder.

        Args:
            gdb_path: Path to GDB to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        gdb = Path(gdb_path)

        if not gdb.exists():
            return True, f"GDB does not exist: {gdb_path}"

        self._log('info', f"Deleting GDB: {gdb.name}")

        try:
            if gdb.is_dir():
                shutil.rmtree(gdb)
            else:
                gdb.unlink()
            self._log('success', f"Deleted GDB: {gdb.name}")
            return True, "GDB deleted successfully"
        except Exception as e:
            error_msg = f"Failed to delete GDB: {str(e)}"
            self._log('error', error_msg)
            return False, error_msg

    def copy_file(self, source_file: str, destination_dir: str) -> tuple:
        """
        Copy a file to destination directory.

        Args:
            source_file: Path to source file
            destination_dir: Destination directory path

        Returns:
            Tuple of (success: bool, dest_path: str, message: str)
        """
        source = Path(source_file)
        dest_dir = Path(destination_dir)

        if not source.exists():
            error_msg = f"Source file not found: {source_file}"
            self._log('error', error_msg)
            return False, "", error_msg

        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / source.name

        self._log('info', f"Copying file: {source.name}")

        try:
            shutil.copy2(source, dest_path)
            self._log('success', f"File copied: {source.name}")
            return True, str(dest_path), "Copy successful"
        except Exception as e:
            error_msg = f"Failed to copy file: {str(e)}"
            self._log('error', error_msg)
            return False, "", error_msg

    def cleanup_old_data(
        self,
        directory: str,
        days: int = 2,
        patterns: List[str] = None,
        dry_run: bool = False
    ) -> tuple:
        """
        Delete files and folders older than specified days.

        Args:
            directory: Directory to clean
            days: Age threshold in days (delete if older)
            patterns: List of patterns to match (e.g., ['*.gdb', '*.txt'])
            dry_run: If True, only report what would be deleted

        Returns:
            Tuple of (success: bool, deleted_items: list, message: str)
        """
        dir_path = Path(directory)

        if not dir_path.exists():
            return True, [], f"Directory does not exist: {directory}"

        if patterns is None:
            patterns = ['*.gdb', '*_93.txt']

        deleted_items = []
        errors = []

        self._log('info', f"{'[DRY RUN] ' if dry_run else ''}Cleaning up data older than {days} days in: {directory}")

        for pattern in patterns:
            for item in dir_path.glob(pattern):
                age = get_file_age_days(str(item))

                if age > days:
                    item_info = {
                        'path': str(item),
                        'name': item.name,
                        'age_days': round(age, 2),
                        'is_dir': item.is_dir()
                    }

                    if dry_run:
                        self._log('info', f"[DRY RUN] Would delete: {item.name} (age: {age:.1f} days)")
                        deleted_items.append(item_info)
                    else:
                        try:
                            if item.is_dir():
                                shutil.rmtree(item)
                            else:
                                item.unlink()
                            self._log('info', f"Deleted: {item.name} (age: {age:.1f} days)")
                            deleted_items.append(item_info)
                        except Exception as e:
                            error_msg = f"Failed to delete {item.name}: {str(e)}"
                            self._log('error', error_msg)
                            errors.append(error_msg)

        if errors:
            return False, deleted_items, f"Cleanup completed with {len(errors)} errors"

        action = "Would delete" if dry_run else "Deleted"
        self._log('success', f"Cleanup complete. {action} {len(deleted_items)} items")
        return True, deleted_items, f"Cleanup successful. {action} {len(deleted_items)} items"

    def list_gdb_files(self, directory: str) -> List[dict]:
        """
        List all GDB files in a directory with metadata.

        Args:
            directory: Directory to scan

        Returns:
            List of dicts with GDB info
        """
        dir_path = Path(directory)
        gdbs = []

        if not dir_path.exists():
            return gdbs

        for item in dir_path.glob('*.gdb'):
            if item.is_dir():
                size = sum(f.stat().st_size for f in item.rglob('*') if f.is_file())
                gdbs.append({
                    'name': item.name,
                    'path': str(item),
                    'size': format_size(size),
                    'size_bytes': size,
                    'age_days': round(get_file_age_days(str(item)), 2),
                    'modified': datetime.fromtimestamp(item.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })

        return sorted(gdbs, key=lambda x: x['age_days'])

    def validate_directory(self, directory: str, create: bool = False) -> tuple:
        """
        Validate a directory exists or create it.

        Args:
            directory: Directory path
            create: Create if doesn't exist

        Returns:
            Tuple of (valid: bool, message: str)
        """
        dir_path = Path(directory)

        if dir_path.exists():
            if dir_path.is_dir():
                return True, "Directory exists"
            return False, f"Path exists but is not a directory: {directory}"

        if create:
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                return True, f"Directory created: {directory}"
            except Exception as e:
                return False, f"Failed to create directory: {str(e)}"

        return False, f"Directory does not exist: {directory}"

    def get_directory_size(self, directory: str) -> tuple:
        """
        Get total size of a directory.

        Args:
            directory: Directory path

        Returns:
            Tuple of (size_bytes: int, formatted_size: str)
        """
        dir_path = Path(directory)

        if not dir_path.exists():
            return 0, "0 B"

        total_size = sum(f.stat().st_size for f in dir_path.rglob('*') if f.is_file())
        return total_size, format_size(total_size)
