#!/usr/bin/env python3
"""
FME Runner - Automated GIS Data Workflow Script
================================================
Executes FME workspace, converts output to ArcGIS 9.3 compatible GDB,
manages file versioning, and handles cleanup with comprehensive logging.

Author: Automated Script
Version: 1.1.0
"""

import os
import sys
import subprocess
import shutil
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class Config:
    """Configuration settings for FME Runner."""

    # FME Settings
    fme_exe_path: str = r"C:\Program Files\FME\fme.exe"
    fme_workspace_path: str = r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\FME_PROJ\MERIA.fmw"

    # GDAL Settings (use "ogr2ogr" if available in PATH via conda)
    ogr2ogr_path: str = "ogr2ogr"

    # Input/Output Paths
    fme_output_gdb: str = r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA_GDBS\output.gdb"
    destination_folder: str = r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\test"

    # Retention Policy (days)
    retention_days: int = 2

    # Logging - Two separate files
    log_file: str = r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_log.txt"
    error_file: str = r"C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_errors.txt"
    log_level: str = "INFO"


class StepStatus(Enum):
    """Status codes for workflow steps."""
    SUCCESS = "SUCCESS"
    FAILURE = "FAILURE"
    SKIPPED = "SKIPPED"


# =============================================================================
# LOGGING SETUP (Logs + Errors in separate files)
# =============================================================================

class WorkflowLogger:
    """Custom logger with separate log and error files."""

    def __init__(self, log_file: str, error_file: str, log_level: str = "INFO"):
        self.log_file = Path(log_file)
        self.error_file = Path(error_file)

        # Create directories if needed
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self.error_file.parent.mkdir(parents=True, exist_ok=True)

        # Create main logger
        self.logger = logging.getLogger("FME_Runner")
        self.logger.setLevel(getattr(logging, log_level.upper()))
        self.logger.handlers.clear()

        # Log file handler (ALL logs)
        log_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        log_handler.setLevel(logging.DEBUG)
        log_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        log_handler.setFormatter(log_format)

        # Error file handler (ERRORS ONLY)
        error_handler = logging.FileHandler(self.error_file, encoding='utf-8')
        error_handler.setLevel(logging.ERROR)
        error_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        error_handler.setFormatter(error_format)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter('%(levelname)-8s | %(message)s')
        console_handler.setFormatter(console_format)

        self.logger.addHandler(log_handler)
        self.logger.addHandler(error_handler)
        self.logger.addHandler(console_handler)

    def info(self, message: str):
        self.logger.info(message)

    def error(self, message: str):
        self.logger.error(message)

    def warning(self, message: str):
        self.logger.warning(message)

    def debug(self, message: str):
        self.logger.debug(message)

    def success(self, message: str):
        self.logger.info(f"[SUCCESS] {message}")


# =============================================================================
# WORKFLOW STEPS
# =============================================================================

class FMEExecutor:
    """Handles FME workspace execution."""

    def __init__(self, config: Config, logger: WorkflowLogger):
        self.config = config
        self.logger = logger

    def validate_paths(self) -> bool:
        """Validate FME paths exist."""
        if not Path(self.config.fme_exe_path).exists():
            self.logger.error(f"FME executable not found: {self.config.fme_exe_path}")
            return False

        if not Path(self.config.fme_workspace_path).exists():
            self.logger.error(f"FME workspace not found: {self.config.fme_workspace_path}")
            return False

        return True

    def execute(self) -> Tuple[bool, str]:
        """
        Execute FME workspace.

        Returns:
            Tuple of (success: bool, message: str)
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 1: FME Workspace Execution")
        self.logger.info("=" * 60)

        if not self.validate_paths():
            return False, "Path validation failed"

        self.logger.info(f"Executing workspace: {self.config.fme_workspace_path}")

        try:
            # Build FME command
            cmd = [
                self.config.fme_exe_path,
                self.config.fme_workspace_path
            ]

            # Execute FME
            self.logger.info(f"Command: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )

            # Check return code
            if result.returncode == 0:
                self.logger.success("FME workspace completed successfully")
                if result.stdout:
                    self.logger.debug(f"FME Output: {result.stdout[:500]}")
                return True, "FME execution successful"
            else:
                error_msg = f"FME failed with return code: {result.returncode}"
                if result.stderr:
                    error_msg += f"\nStderr: {result.stderr}"
                self.logger.error(error_msg)
                return False, error_msg

        except subprocess.TimeoutExpired:
            error_msg = "FME execution timed out (exceeded 1 hour)"
            self.logger.error(error_msg)
            return False, error_msg

        except Exception as e:
            error_msg = f"FME execution error: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg


class GDALConverter:
    """Handles GDAL conversion to ArcGIS 9.3 compatible GDB."""

    def __init__(self, config: Config, logger: WorkflowLogger):
        self.config = config
        self.logger = logger
        self.output_gdb_path: Optional[str] = None
        self.metadata_file_path: Optional[str] = None

    def validate_paths(self) -> bool:
        """Validate GDAL and input paths."""
        # Check if ogr2ogr is available (either as full path or in PATH)
        ogr2ogr_path = Path(self.config.ogr2ogr_path)
        if ogr2ogr_path.is_absolute() and not ogr2ogr_path.exists():
            self.logger.error(f"ogr2ogr not found: {self.config.ogr2ogr_path}")
            return False
        elif not ogr2ogr_path.is_absolute():
            # Check if ogr2ogr is available in PATH
            result = subprocess.run(
                [self.config.ogr2ogr_path, "--version"],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                self.logger.error(f"ogr2ogr not found in PATH: {self.config.ogr2ogr_path}")
                return False
            self.logger.info(f"ogr2ogr version: {result.stdout.strip()}")

        # Check available drivers
        result = subprocess.run(
            [self.config.ogr2ogr_path, "--formats"],
            capture_output=True,
            text=True
        )
        if "OpenFileGDB" in result.stdout:
            self.logger.info("OpenFileGDB driver: Available")
        else:
            self.logger.warning("OpenFileGDB driver: Not found - conversion may fail")

        if not Path(self.config.fme_output_gdb).exists():
            self.logger.error(f"FME output GDB not found: {self.config.fme_output_gdb}")
            return False

        return True

    def generate_output_name(self) -> str:
        """Generate timestamped output filename."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"Output_93_{timestamp}.gdb"

    def convert(self) -> Tuple[bool, str]:
        """
        Convert GDB to ArcGIS 9.3 compatible format.
        Creates output in same folder as source GDB, then moves to archive.

        Returns:
            Tuple of (success: bool, message: str)
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 2: GDAL Conversion (ArcGIS 9.3 Compatible)")
        self.logger.info("=" * 60)

        if not self.validate_paths():
            return False, "Path validation failed"

        # Generate output path - create in SAME folder as output.gdb first
        output_name = self.generate_output_name()
        source_folder = Path(self.config.fme_output_gdb).parent
        self.output_gdb_path = str(source_folder / output_name)

        self.logger.info(f"Input GDB: {self.config.fme_output_gdb}")
        self.logger.info(f"Output GDB: {self.output_gdb_path}")

        try:
            # Build ogr2ogr command for 9.3 compatibility
            # Use OpenFileGDB driver (included in GDAL by default)
            cmd = [
                self.config.ogr2ogr_path,
                "-f", "OpenFileGDB",
                self.output_gdb_path,
                self.config.fme_output_gdb
            ]

            self.logger.info(f"Command: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes timeout
            )

            if result.returncode == 0:
                self.logger.success("GDAL conversion completed successfully")

                # Create metadata file
                self._create_metadata_file(output_name)

                return True, f"Conversion successful: {output_name}"
            else:
                error_msg = f"ogr2ogr failed with return code: {result.returncode}"
                if result.stderr:
                    error_msg += f"\nStderr: {result.stderr}"
                self.logger.error(error_msg)
                return False, error_msg

        except subprocess.TimeoutExpired:
            error_msg = "GDAL conversion timed out (exceeded 30 minutes)"
            self.logger.error(error_msg)
            return False, error_msg

        except Exception as e:
            error_msg = f"GDAL conversion error: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def _create_metadata_file(self, gdb_name: str):
        """Create metadata text file with GDB name."""
        metadata_name = gdb_name.replace('.gdb', '_metadata.txt')
        self.metadata_file_path = str(
            Path(self.output_gdb_path).parent / metadata_name
        )

        metadata_content = f"""FME Runner Output Metadata
===========================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Output File: {gdb_name}
Format: FileGDB (ArcGIS 9.3 Compatible)
Source: {self.config.fme_workspace_path}
"""

        with open(self.metadata_file_path, 'w') as f:
            f.write(metadata_content)

        self.logger.info(f"Metadata file created: {self.metadata_file_path}")


class FileManager:
    """Handles file movement and cleanup operations."""

    def __init__(self, config: Config, logger: WorkflowLogger):
        self.config = config
        self.logger = logger

    def move_files(
        self,
        gdb_path: str,
        metadata_path: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Move output files to destination folder.

        Args:
            gdb_path: Path to the GDB folder
            metadata_path: Path to the metadata file

        Returns:
            Tuple of (success: bool, message: str)
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 3: File Management - Moving Files")
        self.logger.info("=" * 60)

        destination = Path(self.config.destination_folder)

        try:
            # Create destination if not exists
            destination.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Destination folder: {destination}")

            # Move GDB
            gdb_source = Path(gdb_path)
            gdb_dest = destination / gdb_source.name

            if gdb_dest.exists():
                self.logger.warning(f"Removing existing: {gdb_dest}")
                shutil.rmtree(gdb_dest)

            self.logger.info(f"Moving GDB: {gdb_source} -> {gdb_dest}")
            shutil.move(str(gdb_source), str(gdb_dest))
            self.logger.success(f"GDB moved successfully: {gdb_dest.name}")

            # Move metadata file
            if metadata_path and Path(metadata_path).exists():
                meta_source = Path(metadata_path)
                meta_dest = destination / meta_source.name

                self.logger.info(f"Moving metadata: {meta_source} -> {meta_dest}")
                shutil.move(str(meta_source), str(meta_dest))
                self.logger.success(f"Metadata moved successfully: {meta_dest.name}")

            return True, f"Files moved to {destination}"

        except Exception as e:
            error_msg = f"File move error: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg

    def cleanup_old_files(self) -> Tuple[bool, str]:
        """
        Remove files older than retention period.

        Returns:
            Tuple of (success: bool, message: str)
        """
        self.logger.info("=" * 60)
        self.logger.info("STEP 4: File Management - Cleanup Old Files")
        self.logger.info("=" * 60)

        destination = Path(self.config.destination_folder)
        cutoff_date = datetime.now() - timedelta(days=self.config.retention_days)

        self.logger.info(f"Retention policy: {self.config.retention_days} days")
        self.logger.info(f"Cutoff date: {cutoff_date.strftime('%Y-%m-%d %H:%M:%S')}")

        deleted_items = []
        errors = []

        try:
            if not destination.exists():
                self.logger.warning(f"Destination folder does not exist: {destination}")
                return True, "No cleanup needed - folder does not exist"

            for item in destination.iterdir():
                try:
                    # Get modification time
                    mtime = datetime.fromtimestamp(item.stat().st_mtime)

                    if mtime < cutoff_date:
                        self.logger.info(
                            f"Deleting (older than {self.config.retention_days} days): "
                            f"{item.name} (modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')})"
                        )

                        if item.is_dir():
                            shutil.rmtree(item)
                        else:
                            item.unlink()

                        deleted_items.append(item.name)

                except Exception as e:
                    error = f"Error deleting {item.name}: {str(e)}"
                    self.logger.error(error)
                    errors.append(error)

            # Summary
            if deleted_items:
                self.logger.success(f"Cleanup completed: {len(deleted_items)} items deleted")
                for item in deleted_items:
                    self.logger.info(f"  - Deleted: {item}")
            else:
                self.logger.info("No files exceeded retention period")

            if errors:
                return False, f"Cleanup completed with errors: {'; '.join(errors)}"

            return True, f"Cleanup successful: {len(deleted_items)} items removed"

        except Exception as e:
            error_msg = f"Cleanup error: {str(e)}"
            self.logger.error(error_msg)
            return False, error_msg


# =============================================================================
# MAIN WORKFLOW
# =============================================================================

class FMEWorkflow:
    """Main workflow orchestrator."""

    def __init__(self, config: Config):
        self.config = config
        self.logger = WorkflowLogger(
            config.log_file,
            config.error_file,
            config.log_level
        )

        # Initialize workflow components
        self.fme_executor = FMEExecutor(config, self.logger)
        self.gdal_converter = GDALConverter(config, self.logger)
        self.file_manager = FileManager(config, self.logger)

        # Track workflow state
        self.workflow_success = True
        self.failed_step: Optional[str] = None
        self.error_message: Optional[str] = None

    def run(self) -> bool:
        """
        Execute the complete workflow.

        Returns:
            True if all steps completed successfully, False otherwise
        """
        start_time = datetime.now()

        self.logger.info("=" * 60)
        self.logger.info("FME RUNNER WORKFLOW STARTED")
        self.logger.info(f"Start Time: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info("=" * 60)

        try:
            # Step 1: Execute FME Workspace
            success, message = self.fme_executor.execute()
            if not success:
                self._handle_failure("FME Execution", message)
                return False

            # Step 2: GDAL Conversion
            success, message = self.gdal_converter.convert()
            if not success:
                self._handle_failure("GDAL Conversion", message)
                return False

            # Step 3: Move Files
            success, message = self.file_manager.move_files(
                self.gdal_converter.output_gdb_path,
                self.gdal_converter.metadata_file_path
            )
            if not success:
                self._handle_failure("File Movement", message)
                return False

            # Step 4: Cleanup Old Files
            success, message = self.file_manager.cleanup_old_files()
            if not success:
                self.logger.warning(f"Cleanup completed with issues: {message}")

            # Workflow completed successfully
            self._handle_success()
            return True

        except Exception as e:
            self._handle_failure("Unexpected Error", str(e))
            return False

        finally:
            end_time = datetime.now()
            duration = end_time - start_time

            self.logger.info("=" * 60)
            self.logger.info("FME RUNNER WORKFLOW COMPLETED")
            self.logger.info(f"End Time: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            self.logger.info(f"Duration: {duration}")
            self.logger.info(f"Status: {'SUCCESS' if self.workflow_success else 'FAILED'}")
            self.logger.info(f"Log file: {self.config.log_file}")
            self.logger.info(f"Error file: {self.config.error_file}")
            self.logger.info("=" * 60)

    def _handle_failure(self, step_name: str, error_message: str):
        """Handle workflow step failure."""
        self.workflow_success = False
        self.failed_step = step_name
        self.error_message = error_message

        self.logger.error(f"WORKFLOW FAILED at step: {step_name}")
        self.logger.error(f"Error: {error_message}")

    def _handle_success(self):
        """Handle successful workflow completion."""
        output_file = Path(self.config.destination_folder) / Path(
            self.gdal_converter.output_gdb_path
        ).name

        self.logger.success("All workflow steps completed successfully!")
        self.logger.info(f"Final output: {output_file}")


# =============================================================================
# CONFIGURATION LOADER
# =============================================================================

def load_config_from_env() -> Config:
    """
    Load configuration from environment variables.
    Falls back to defaults if not set.
    """
    config = Config()

    # Override with environment variables if set
    config.fme_exe_path = os.environ.get('FME_EXE_PATH', config.fme_exe_path)
    config.fme_workspace_path = os.environ.get('FME_WORKSPACE_PATH', config.fme_workspace_path)
    config.ogr2ogr_path = os.environ.get('OGR2OGR_PATH', config.ogr2ogr_path)
    config.fme_output_gdb = os.environ.get('FME_OUTPUT_GDB', config.fme_output_gdb)
    config.destination_folder = os.environ.get('DESTINATION_FOLDER', config.destination_folder)

    # Retention
    config.retention_days = int(os.environ.get('RETENTION_DAYS', config.retention_days))

    # Logging
    config.log_file = os.environ.get('LOG_FILE', config.log_file)
    config.error_file = os.environ.get('ERROR_FILE', config.error_file)
    config.log_level = os.environ.get('LOG_LEVEL', config.log_level)

    return config


def load_config_from_file(config_file: str) -> Config:
    """
    Load configuration from a Python config file.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location("config", config_file)
    config_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(config_module)

    return config_module.config


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description='FME Runner - Automated GIS Data Workflow',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python fme_runner.py
  python fme_runner.py --config my_config.py
  python fme_runner.py --workspace "C:\\FME\\my_workspace.fmw"
        """
    )

    parser.add_argument(
        '--config', '-c',
        help='Path to configuration file (Python)'
    )
    parser.add_argument(
        '--workspace', '-w',
        help='Override FME workspace path'
    )
    parser.add_argument(
        '--destination', '-d',
        help='Override destination folder'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print configuration and exit without running'
    )

    args = parser.parse_args()

    # Load configuration
    if args.config:
        config = load_config_from_file(args.config)
    else:
        config = load_config_from_env()

    # Apply command-line overrides
    if args.workspace:
        config.fme_workspace_path = args.workspace
    if args.destination:
        config.destination_folder = args.destination

    # Dry run - just print config
    if args.dry_run:
        print("=" * 60)
        print("FME RUNNER - DRY RUN")
        print("=" * 60)
        print(f"FME Executable:    {config.fme_exe_path}")
        print(f"FME Workspace:     {config.fme_workspace_path}")
        print(f"ogr2ogr Path:      {config.ogr2ogr_path}")
        print(f"FME Output GDB:    {config.fme_output_gdb}")
        print(f"Destination:       {config.destination_folder}")
        print(f"Retention Days:    {config.retention_days}")
        print(f"Log File:          {config.log_file}")
        print(f"Error File:        {config.error_file}")
        print("=" * 60)
        return 0

    # Run workflow
    workflow = FMEWorkflow(config)
    success = workflow.run()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
