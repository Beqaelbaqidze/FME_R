"""Windows Task Scheduler integration module."""
import subprocess
import os
from pathlib import Path
from typing import Optional
from datetime import datetime, time

from .logger import WorkflowLogger


class TaskScheduler:
    """Handles Windows Task Scheduler operations."""

    def __init__(self, base_path: str, logger: WorkflowLogger = None):
        """
        Initialize Task Scheduler.

        Args:
            base_path: Base path where scripts are located
            logger: WorkflowLogger instance
        """
        self.base_path = Path(base_path)
        self.logger = logger

    def _log(self, level: str, message: str):
        """Log message if logger is available."""
        if self.logger:
            getattr(self.logger, level)(message)

    def create_scheduled_task(
        self,
        task_name: str,
        project_name: str,
        schedule_type: str,
        start_time: str,
        interval: int = 1,
        days_of_week: str = None,
        start_date: str = None,
        end_date: str = None
    ) -> tuple:
        """
        Create a Windows scheduled task for a project.

        Args:
            task_name: Name for the scheduled task
            project_name: Project to run
            schedule_type: DAILY, WEEKLY, HOURLY, MINUTE
            start_time: Start time in HH:MM format
            interval: Interval for the schedule (every X days/hours/etc.)
            days_of_week: For weekly: MON,TUE,WED,THU,FRI,SAT,SUN
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format (optional)

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Path to the batch script
        batch_script = self.base_path / "run_project.bat"

        # Create project-specific batch script
        self._create_project_batch(project_name)

        # Build schtasks command
        cmd = [
            'schtasks', '/Create',
            '/TN', f'FME_Workflow\\{task_name}',
            '/TR', f'"{batch_script}" {project_name}',
            '/SC', schedule_type,
            '/ST', start_time,
            '/F'  # Force create (overwrite if exists)
        ]

        # Add interval modifier
        if schedule_type in ['DAILY', 'HOURLY', 'MINUTE'] and interval > 1:
            cmd.extend(['/MO', str(interval)])

        # Add days of week for weekly schedule
        if schedule_type == 'WEEKLY' and days_of_week:
            cmd.extend(['/D', days_of_week])

        # Add start date
        if start_date:
            # Convert to MM/DD/YYYY format for schtasks
            try:
                dt = datetime.strptime(start_date, '%Y-%m-%d')
                cmd.extend(['/SD', dt.strftime('%m/%d/%Y')])
            except ValueError:
                pass

        # Add end date
        if end_date:
            try:
                dt = datetime.strptime(end_date, '%Y-%m-%d')
                cmd.extend(['/ED', dt.strftime('%m/%d/%Y')])
            except ValueError:
                pass

        self._log('info', f"Creating scheduled task: {task_name}")
        self._log('debug', f"Command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True
            )

            if result.returncode == 0:
                self._log('success', f"Scheduled task created: {task_name}")
                return True, f"Task '{task_name}' created successfully"
            else:
                error_msg = result.stderr or result.stdout
                self._log('error', f"Failed to create task: {error_msg}")
                return False, f"Failed to create task: {error_msg}"

        except Exception as e:
            error_msg = f"Error creating scheduled task: {str(e)}"
            self._log('error', error_msg)
            return False, error_msg

    def _create_project_batch(self, project_name: str):
        """Create a batch script for running a specific project."""
        batch_path = self.base_path / "run_project.bat"

        # Only create if doesn't exist
        if not batch_path.exists():
            content = '''@echo off
REM FME Workflow Manager - Run Specific Project
REM Usage: run_project.bat <project_name>

cd /d "%~dp0"

set PROJECT_NAME=%1

if "%PROJECT_NAME%"=="" (
    echo ERROR: Project name required
    exit /b 1
)

REM Find conda installation
set CONDA_PATH=
if exist "%USERPROFILE%\\anaconda3\\Scripts\\activate.bat" set CONDA_PATH=%USERPROFILE%\\anaconda3
if exist "%USERPROFILE%\\miniconda3\\Scripts\\activate.bat" set CONDA_PATH=%USERPROFILE%\\miniconda3
if exist "%LOCALAPPDATA%\\anaconda3\\Scripts\\activate.bat" set CONDA_PATH=%LOCALAPPDATA%\\anaconda3
if exist "%LOCALAPPDATA%\\miniconda3\\Scripts\\activate.bat" set CONDA_PATH=%LOCALAPPDATA%\\miniconda3
if exist "C:\\anaconda3\\Scripts\\activate.bat" set CONDA_PATH=C:\\anaconda3
if exist "C:\\miniconda3\\Scripts\\activate.bat" set CONDA_PATH=C:\\miniconda3
if exist "C:\\ProgramData\\anaconda3\\Scripts\\activate.bat" set CONDA_PATH=C:\\ProgramData\\anaconda3
if exist "C:\\ProgramData\\miniconda3\\Scripts\\activate.bat" set CONDA_PATH=C:\\ProgramData\\miniconda3

if "%CONDA_PATH%"=="" (
    echo ERROR: Conda not found >> logs\\scheduler_errors.log
    exit /b 1
)

call "%CONDA_PATH%\\Scripts\\activate.bat" "%CONDA_PATH%"
call conda activate fme_workflow

python fme_manager.py --run-project %PROJECT_NAME% --silent

exit /b %ERRORLEVEL%
'''
            with open(batch_path, 'w') as f:
                f.write(content)

    def create_minute_schedule(
        self,
        task_name: str,
        project_name: str,
        interval_minutes: int,
        start_hour: int,
        end_hour: int
    ) -> tuple:
        """
        Create a scheduled task that runs every X minutes during work hours.

        Args:
            task_name: Name for the scheduled task
            project_name: Project to run
            interval_minutes: Run every X minutes
            start_hour: Start hour (0-23)
            end_hour: End hour (0-23)

        Returns:
            Tuple of (success: bool, message: str)
        """
        # Create the batch script
        self._create_project_batch(project_name)

        batch_script = self.base_path / "run_project.bat"

        # Calculate duration in hours:minutes
        duration_hours = end_hour - start_hour
        if duration_hours <= 0:
            duration_hours = 24 + duration_hours  # Handle overnight

        # Format: HHHH:MM (e.g., 0012:00 for 12 hours)
        duration_str = f"{duration_hours:04d}:00"

        # Start time
        start_time = f"{start_hour:02d}:00"

        # Build schtasks command
        # /SC DAILY - run daily
        # /ST - start time
        # /DU - duration (how long to keep repeating)
        # /RI - repetition interval in minutes
        cmd = [
            'schtasks', '/Create',
            '/TN', f'FME_Workflow\\{task_name}',
            '/TR', f'"{batch_script}" {project_name}',
            '/SC', 'DAILY',
            '/ST', start_time,
            '/DU', duration_str,
            '/RI', str(interval_minutes),
            '/F'
        ]

        self._log('info', f"Creating scheduled task: {task_name}")
        self._log('info', f"  Every {interval_minutes} minutes from {start_hour}:00 to {end_hour}:00")
        self._log('debug', f"Command: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True
            )

            if result.returncode == 0:
                self._log('success', f"Scheduled task created: {task_name}")
                return True, f"Task '{task_name}' created - runs every {interval_minutes} min from {start_hour}:00 to {end_hour}:00"
            else:
                error_msg = result.stderr or result.stdout
                self._log('error', f"Failed to create task: {error_msg}")
                return False, f"Failed: {error_msg}"

        except Exception as e:
            error_msg = f"Error creating scheduled task: {str(e)}"
            self._log('error', error_msg)
            return False, error_msg

    def delete_scheduled_task(self, task_name: str) -> tuple:
        """
        Delete a scheduled task.

        Args:
            task_name: Name of the task to delete

        Returns:
            Tuple of (success: bool, message: str)
        """
        cmd = [
            'schtasks', '/Delete',
            '/TN', f'FME_Workflow\\{task_name}',
            '/F'
        ]

        self._log('info', f"Deleting scheduled task: {task_name}")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True
            )

            if result.returncode == 0:
                self._log('success', f"Scheduled task deleted: {task_name}")
                return True, f"Task '{task_name}' deleted successfully"
            else:
                error_msg = result.stderr or result.stdout
                self._log('error', f"Failed to delete task: {error_msg}")
                return False, f"Failed to delete task: {error_msg}"

        except Exception as e:
            error_msg = f"Error deleting scheduled task: {str(e)}"
            self._log('error', error_msg)
            return False, error_msg

    def get_task_status(self, task_name: str) -> tuple:
        """
        Get status of a scheduled task.

        Args:
            task_name: Name of the task

        Returns:
            Tuple of (exists: bool, info: dict or str)
        """
        cmd = [
            'schtasks', '/Query',
            '/TN', f'FME_Workflow\\{task_name}',
            '/FO', 'LIST',
            '/V'
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True
            )

            if result.returncode == 0:
                # Parse output
                info = {}
                for line in result.stdout.split('\n'):
                    if ':' in line:
                        key, _, value = line.partition(':')
                        info[key.strip()] = value.strip()
                return True, info
            else:
                return False, "Task not found"

        except Exception as e:
            return False, f"Error: {str(e)}"

    def list_all_tasks(self) -> tuple:
        """
        List all FME Workflow scheduled tasks.

        Returns:
            Tuple of (success: bool, tasks: list or str)
        """
        cmd = [
            'schtasks', '/Query',
            '/TN', 'FME_Workflow',
            '/FO', 'LIST'
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                shell=True
            )

            if result.returncode == 0:
                tasks = []
                current_task = {}
                for line in result.stdout.split('\n'):
                    if ':' in line:
                        key, _, value = line.partition(':')
                        key = key.strip()
                        value = value.strip()
                        if key == 'TaskName':
                            if current_task:
                                tasks.append(current_task)
                            current_task = {'TaskName': value}
                        elif key in ['Status', 'Next Run Time', 'Last Run Time']:
                            current_task[key] = value
                if current_task:
                    tasks.append(current_task)
                return True, tasks
            else:
                return False, "No FME_Workflow tasks found"

        except Exception as e:
            return False, f"Error: {str(e)}"

    def enable_task(self, task_name: str) -> tuple:
        """Enable a scheduled task."""
        cmd = ['schtasks', '/Change', '/TN', f'FME_Workflow\\{task_name}', '/ENABLE']
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                return True, "Task enabled"
            return False, result.stderr or result.stdout
        except Exception as e:
            return False, str(e)

    def disable_task(self, task_name: str) -> tuple:
        """Disable a scheduled task."""
        cmd = ['schtasks', '/Change', '/TN', f'FME_Workflow\\{task_name}', '/DISABLE']
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                return True, "Task disabled"
            return False, result.stderr or result.stdout
        except Exception as e:
            return False, str(e)

    def run_task_now(self, task_name: str) -> tuple:
        """Run a scheduled task immediately."""
        cmd = ['schtasks', '/Run', '/TN', f'FME_Workflow\\{task_name}']
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
            if result.returncode == 0:
                return True, "Task started"
            return False, result.stderr or result.stdout
        except Exception as e:
            return False, str(e)
