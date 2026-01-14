"""FME Workspace execution module."""
import subprocess
import os
from pathlib import Path
from typing import Optional

from .logger import WorkflowLogger


class FMERunner:
    """Handles FME workspace execution."""

    def __init__(self, fme_executable: str = "fme.exe", logger: WorkflowLogger = None):
        """
        Initialize FME Runner.

        Args:
            fme_executable: Path or name of FME executable
            logger: WorkflowLogger instance
        """
        self.fme_executable = fme_executable
        self.logger = logger

    def _log(self, level: str, message: str):
        """Log message if logger is available."""
        if self.logger:
            getattr(self.logger, level)(message)

    def run_workspace(self, workspace_path: str, timeout: int = 3600) -> tuple:
        """
        Execute an FME workspace.

        Args:
            workspace_path: Path to .fmw file
            timeout: Maximum execution time in seconds

        Returns:
            Tuple of (success: bool, message: str, output: str)
        """
        workspace = Path(workspace_path)

        if not workspace.exists():
            error_msg = f"Workspace not found: {workspace_path}"
            self._log('error', error_msg)
            return False, error_msg, ""

        if not workspace.suffix.lower() == '.fmw':
            error_msg = f"Invalid workspace file (must be .fmw): {workspace_path}"
            self._log('error', error_msg)
            return False, error_msg, ""

        self._log('info', f"Starting FME workspace: {workspace.name}")
        self._log('debug', f"Full path: {workspace_path}")

        try:
            working_dir = workspace.parent

            result = subprocess.run(
                [self.fme_executable, str(workspace)],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(working_dir),
                shell=True
            )

            if result.returncode == 0:
                self._log('success', f"FME workspace completed successfully: {workspace.name}")
                return True, "Workspace executed successfully", result.stdout
            else:
                error_msg = f"FME workspace failed with return code {result.returncode}"
                self._log('error', error_msg)
                self._log('error', f"STDERR: {result.stderr}")
                return False, error_msg, result.stderr

        except subprocess.TimeoutExpired:
            error_msg = f"FME workspace timed out after {timeout} seconds"
            self._log('error', error_msg)
            return False, error_msg, ""

        except FileNotFoundError:
            error_msg = f"FME executable not found: {self.fme_executable}"
            self._log('error', error_msg)
            return False, error_msg, ""

        except Exception as e:
            error_msg = f"Unexpected error running FME: {str(e)}"
            self._log('error', error_msg)
            return False, error_msg, ""

    def validate_workspace(self, workspace_path: str) -> tuple:
        """
        Validate a workspace file exists and is valid.

        Args:
            workspace_path: Path to .fmw file

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        workspace = Path(workspace_path)

        if not workspace.exists():
            return False, f"Workspace file not found: {workspace_path}"

        if not workspace.suffix.lower() == '.fmw':
            return False, f"Invalid file extension (expected .fmw): {workspace.suffix}"

        if not workspace.is_file():
            return False, f"Path is not a file: {workspace_path}"

        return True, "Workspace file is valid"

    def check_fme_available(self) -> tuple:
        """
        Check if FME executable is available.

        Returns:
            Tuple of (available: bool, message: str)
        """
        try:
            result = subprocess.run(
                [self.fme_executable, '--version'],
                capture_output=True,
                text=True,
                timeout=30,
                shell=True
            )
            if result.returncode == 0:
                return True, f"FME is available: {result.stdout.strip()}"
            return True, "FME executable found"
        except FileNotFoundError:
            return False, f"FME executable not found: {self.fme_executable}"
        except Exception as e:
            return False, f"Error checking FME: {str(e)}"
