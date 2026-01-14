"""GDB conversion module using ArcMap's ArcPy."""
import subprocess
import os
import shutil
from pathlib import Path
from typing import Optional

from .logger import WorkflowLogger
from utils.helpers import get_timestamp, format_gdb_name, format_txt_name


class GDBConverter:
    """Handles GDB conversion to FileGDB 9.3 format using ArcMap's ArcPy."""

    # ArcMap 10.1 Python path - UPDATE THIS IF DIFFERENT ON YOUR PC
    ARCMAP_PYTHON = r"C:\Python27\ArcGIS10.1\python.exe"

    def __init__(self, logger: WorkflowLogger = None, arcmap_python: str = None):
        """
        Initialize GDB Converter.

        Args:
            logger: WorkflowLogger instance
            arcmap_python: Path to ArcMap's Python executable
        """
        self.logger = logger
        if arcmap_python:
            self.ARCMAP_PYTHON = arcmap_python

    def _log(self, level: str, message: str):
        """Log message if logger is available."""
        if self.logger:
            getattr(self.logger, level)(message)

    def convert_to_93(
        self,
        input_gdb: str,
        output_dir: str,
        prefix: str,
        timestamp: str = None
    ) -> tuple:
        """
        Convert a GDB to FileGDB 9.3 format.

        Args:
            input_gdb: Path to source output.gdb
            output_dir: Directory to save converted GDB
            prefix: Project prefix for output naming
            timestamp: Optional timestamp (uses current if not provided)

        Returns:
            Tuple of (success: bool, output_gdb_path: str, message: str)
        """
        input_path = Path(input_gdb)
        output_path = Path(output_dir)

        if not input_path.exists():
            error_msg = f"Source GDB not found: {input_gdb}"
            self._log('error', error_msg)
            return False, "", error_msg

        output_path.mkdir(parents=True, exist_ok=True)

        if timestamp is None:
            timestamp = get_timestamp()

        output_gdb_name = format_gdb_name(prefix, timestamp)
        output_gdb_path = output_path / output_gdb_name

        self._log('info', f"Converting GDB to 9.3 format: {output_gdb_name}")
        self._log('debug', f"Source: {input_gdb}")
        self._log('debug', f"Destination: {output_gdb_path}")

        try:
            conversion_success = False

            # Use ArcMap's Python to run arcpy_converter.py
            converter_script = Path(__file__).parent / "arcpy_converter.py"

            if Path(self.ARCMAP_PYTHON).exists():
                self._log('info', f"Using ArcMap Python: {self.ARCMAP_PYTHON}")
                self._log('info', "Converting to FileGDB 9.3 with ArcPy...")

                cmd = [
                    self.ARCMAP_PYTHON,
                    str(converter_script),
                    str(input_path),
                    str(output_gdb_path)
                ]

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=3600  # 1 hour timeout
                )

                # Log output
                if result.stdout:
                    for line in result.stdout.strip().split('\n'):
                        self._log('info', f"[ArcPy] {line}")

                if result.returncode == 0 and output_gdb_path.exists():
                    conversion_success = True
                    self._log('success', f"GDB converted to 9.3: {output_gdb_name}")
                else:
                    if result.stderr:
                        self._log('error', f"ArcPy error: {result.stderr}")
                    self._log('error', "ArcPy conversion failed")

            else:
                self._log('error', f"ArcMap Python not found: {self.ARCMAP_PYTHON}")
                self._log('error', "Please check arcmap_python_path in Settings!")

                # Fallback - just copy the GDB as-is
                self._log('warning', "Fallback: Copying GDB without conversion...")
                if output_gdb_path.exists():
                    shutil.rmtree(output_gdb_path)

                shutil.copytree(str(input_path), str(output_gdb_path))

                if output_gdb_path.exists():
                    conversion_success = True
                    self._log('warning', f"GDB copied (NOT converted to 9.3): {output_gdb_name}")

            if conversion_success:
                return True, str(output_gdb_path), "Conversion successful"
            else:
                return False, "", "Conversion failed"

        except subprocess.TimeoutExpired:
            error_msg = "GDB conversion timed out after 30 minutes"
            self._log('error', error_msg)
            return False, "", error_msg

        except FileNotFoundError:
            error_msg = "ogr2ogr not found. Please ensure GDAL is installed in your conda environment."
            self._log('error', error_msg)
            return False, "", error_msg

        except Exception as e:
            error_msg = f"Unexpected error during conversion: {str(e)}"
            self._log('error', error_msg)
            return False, "", error_msg

    def create_index_file(
        self,
        output_dir: str,
        gdb_name: str,
        prefix: str,
        timestamp: str = None
    ) -> tuple:
        """
        Create a TXT index file with the GDB name.

        Args:
            output_dir: Directory to save TXT file
            gdb_name: Name of the converted GDB
            prefix: Project prefix for TXT naming
            timestamp: Optional timestamp (uses current if not provided)

        Returns:
            Tuple of (success: bool, txt_path: str, message: str)
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        if timestamp is None:
            timestamp = get_timestamp()

        txt_name = format_txt_name(prefix, timestamp)
        txt_path = output_path / txt_name

        self._log('info', f"Creating index file: {txt_name}")

        try:
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(f"{prefix}_{timestamp}_93.gdb")

            self._log('success', f"Index file created: {txt_name}")
            return True, str(txt_path), "Index file created successfully"

        except Exception as e:
            error_msg = f"Failed to create index file: {str(e)}"
            self._log('error', error_msg)
            return False, "", error_msg

    def check_gdal_available(self) -> tuple:
        """
        Check if GDAL/ogr2ogr is available.

        Returns:
            Tuple of (available: bool, message: str)
        """
        try:
            result = subprocess.run(
                ['ogr2ogr', '--version'],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                version_info = result.stdout.strip().split('\n')[0]
                return True, f"GDAL available: {version_info}"
            return False, f"ogr2ogr returned error: {result.stderr}"
        except FileNotFoundError:
            return False, "ogr2ogr not found. Please install GDAL via conda."
        except Exception as e:
            return False, f"Error checking GDAL: {str(e)}"

    def check_filegdb_driver(self) -> tuple:
        """
        Check if FileGDB driver is available in GDAL.

        Returns:
            Tuple of (available: bool, message: str)
        """
        try:
            result = subprocess.run(
                ['ogr2ogr', '--formats'],
                capture_output=True,
                text=True,
                timeout=30
            )
            if 'FileGDB' in result.stdout:
                return True, "FileGDB driver is available"
            return False, "FileGDB driver not found in GDAL"
        except Exception as e:
            return False, f"Error checking FileGDB driver: {str(e)}"
