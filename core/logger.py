"""Logging system for FME Workflow Manager."""
import logging
import os
from datetime import datetime
from pathlib import Path


class WorkflowLogger:
    """Handles logging for the FME workflow manager."""

    def __init__(self, base_path: str, project_prefix: str = None):
        """
        Initialize the logger.

        Args:
            base_path: Base path where logs directory is located
            project_prefix: Optional project prefix for project-specific logs
        """
        self.base_path = Path(base_path)
        self.logs_dir = self.base_path / "logs"
        self.logs_dir.mkdir(exist_ok=True)

        self.project_prefix = project_prefix
        self.master_log = self.logs_dir / "fme_manager.log"

        if project_prefix:
            self.project_log = self.logs_dir / f"{project_prefix}_workflow.log"
        else:
            self.project_log = None

        self._setup_logging()

    def _setup_logging(self):
        """Configure logging handlers."""
        self.logger = logging.getLogger(
            f"fme_workflow_{self.project_prefix}" if self.project_prefix else "fme_workflow"
        )
        self.logger.setLevel(logging.DEBUG)

        if self.logger.handlers:
            self.logger.handlers.clear()

        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        master_handler = logging.FileHandler(self.master_log, encoding='utf-8')
        master_handler.setLevel(logging.INFO)
        master_handler.setFormatter(formatter)
        self.logger.addHandler(master_handler)

        if self.project_log:
            project_handler = logging.FileHandler(self.project_log, encoding='utf-8')
            project_handler.setLevel(logging.DEBUG)
            project_handler.setFormatter(formatter)
            self.logger.addHandler(project_handler)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

    def info(self, message: str):
        """Log info message."""
        prefix = f"[{self.project_prefix}] " if self.project_prefix else ""
        self.logger.info(f"{prefix}{message}")

    def warning(self, message: str):
        """Log warning message."""
        prefix = f"[{self.project_prefix}] " if self.project_prefix else ""
        self.logger.warning(f"{prefix}{message}")

    def error(self, message: str):
        """Log error message."""
        prefix = f"[{self.project_prefix}] " if self.project_prefix else ""
        self.logger.error(f"{prefix}{message}")

    def success(self, message: str):
        """Log success message (as INFO with SUCCESS tag)."""
        prefix = f"[{self.project_prefix}] " if self.project_prefix else ""
        self.logger.info(f"{prefix}[SUCCESS] {message}")

    def debug(self, message: str):
        """Log debug message."""
        prefix = f"[{self.project_prefix}] " if self.project_prefix else ""
        self.logger.debug(f"{prefix}{message}")

    @staticmethod
    def get_log_files(logs_dir: Path) -> list:
        """Get list of all log files."""
        if not logs_dir.exists():
            return []
        return sorted(logs_dir.glob("*.log"), key=os.path.getmtime, reverse=True)

    @staticmethod
    def read_log_file(log_path: Path, lines: int = 50) -> list:
        """Read last N lines from a log file."""
        if not log_path.exists():
            return []

        with open(log_path, 'r', encoding='utf-8') as f:
            all_lines = f.readlines()
            return all_lines[-lines:] if len(all_lines) > lines else all_lines
