#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FME Workflow Manager v1.0
A comprehensive tool for managing FME workspaces with GDB conversion and file management.
"""
import os
import sys
import json
import shutil
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.logger import WorkflowLogger
from core.fme_runner import FMERunner
from core.gdb_converter import GDBConverter
from core.file_manager import FileManager
from core.scheduler import TaskScheduler
from utils.helpers import get_timestamp, get_prefix_from_path, validate_path


class ProjectConfig:
    """Manages project configurations."""

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.data = self._load_config()

    def _load_config(self) -> dict:
        """Load configuration from JSON file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return self._default_config()
        return self._default_config()

    def _default_config(self) -> dict:
        """Return default configuration structure."""
        return {
            "projects": [],
            "global_settings": {
                "cleanup_days": 2,
                "fme_executable": "fme.exe",
                "log_level": "INFO"
            }
        }

    def save(self):
        """Save configuration to file."""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def get_projects(self) -> List[dict]:
        """Get all projects."""
        return self.data.get("projects", [])

    def get_project(self, name: str) -> Optional[dict]:
        """Get project by name."""
        for project in self.data.get("projects", []):
            if project.get("project_name") == name:
                return project
        return None

    def add_project(self, project: dict) -> bool:
        """Add a new project."""
        if self.get_project(project.get("project_name")):
            return False
        self.data["projects"].append(project)
        self.save()
        return True

    def update_project(self, name: str, updates: dict) -> bool:
        """Update an existing project."""
        for i, project in enumerate(self.data.get("projects", [])):
            if project.get("project_name") == name:
                self.data["projects"][i].update(updates)
                self.save()
                return True
        return False

    def delete_project(self, name: str) -> bool:
        """Delete a project."""
        projects = self.data.get("projects", [])
        for i, project in enumerate(projects):
            if project.get("project_name") == name:
                del self.data["projects"][i]
                self.save()
                return True
        return False

    def get_global_settings(self) -> dict:
        """Get global settings."""
        return self.data.get("global_settings", {})

    def update_global_settings(self, settings: dict):
        """Update global settings."""
        self.data["global_settings"].update(settings)
        self.save()


class FMEWorkflowManager:
    """Main workflow manager class."""

    def __init__(self, base_path: str = None, silent: bool = False):
        self.base_path = Path(base_path) if base_path else PROJECT_ROOT
        self.config = ProjectConfig(self.base_path / "config" / "projects.json")
        self.silent = silent

        # Initialize logger
        self.logger = WorkflowLogger(str(self.base_path))

        # Initialize core modules
        settings = self.config.get_global_settings()
        self.fme_runner = FMERunner(
            fme_executable=settings.get("fme_executable", "fme.exe"),
            logger=self.logger
        )
        self.gdb_converter = GDBConverter(
            logger=self.logger,
            arcmap_python=settings.get("arcmap_python_path", r"C:\Python27\ArcGIS10.1\python.exe")
        )
        self.file_manager = FileManager(logger=self.logger)
        self.scheduler = TaskScheduler(str(self.base_path), logger=self.logger)

    def run_project(self, project_name: str) -> bool:
        """
        Run a complete workflow for a project.

        Args:
            project_name: Name of the project to run

        Returns:
            Success status
        """
        project = self.config.get_project(project_name)
        if not project:
            self.logger.error(f"Project not found: {project_name}")
            return False

        if not project.get("enabled", True):
            self.logger.warning(f"Project is disabled: {project_name}")
            return False

        # Create project-specific logger
        prefix = project.get("prefix", project_name)
        project_logger = WorkflowLogger(str(self.base_path), prefix)

        # Update modules with project logger
        self.fme_runner.logger = project_logger
        self.gdb_converter.logger = project_logger
        self.file_manager.logger = project_logger

        project_logger.info(f"Starting workflow for project: {project_name}")
        timestamp = get_timestamp()

        # Step 1: Run FME Workspace
        project_logger.info("Step 1: Running FME Workspace")
        fme_success, fme_msg, _ = self.fme_runner.run_workspace(
            project.get("fme_workspace_path")
        )
        if not fme_success:
            project_logger.error(f"FME execution failed: {fme_msg}")
            return False

        # Step 2: Convert GDB to 9.3
        project_logger.info("Step 2: Converting GDB to FileGDB 9.3")
        input_gdb = Path(project.get("output_gdb_path")) / "output.gdb"
        conv_success, conv_path, conv_msg = self.gdb_converter.convert_to_93(
            str(input_gdb),
            project.get("converted_gdb_path"),
            prefix,
            timestamp
        )
        if not conv_success:
            project_logger.error(f"GDB conversion failed: {conv_msg}")
            return False

        # Step 3: Create index TXT file
        project_logger.info("Step 3: Creating index file")
        gdb_name = Path(conv_path).name
        txt_success, txt_path, txt_msg = self.gdb_converter.create_index_file(
            project.get("converted_gdb_path"),
            gdb_name,
            prefix,
            timestamp
        )
        if not txt_success:
            project_logger.warning(f"Index file creation failed: {txt_msg}")

        # Step 4: Copy to destination
        project_logger.info("Step 4: Copying to destination")
        copy_success, dest_path, copy_msg = self.file_manager.copy_gdb(
            conv_path,
            project.get("copy_destination_path")
        )
        if not copy_success:
            project_logger.error(f"Copy failed: {copy_msg}")
            return False

        # Also copy the TXT file
        if txt_path:
            self.file_manager.copy_file(txt_path, project.get("copy_destination_path"))

        # Step 5: Delete original output.gdb
        project_logger.info("Step 5: Deleting original output.gdb")
        self.file_manager.delete_gdb(str(input_gdb))

        # Step 6: Cleanup old data (only .gdb and .txt files older than X days)
        project_logger.info("Step 6: Cleaning up old data")
        cleanup_days = self.config.get_global_settings().get("cleanup_days", 2)

        # Cleanup in converted path (only *.gdb and *_93.txt)
        self.file_manager.cleanup_old_data(
            project.get("converted_gdb_path"),
            days=cleanup_days,
            patterns=['*_93.gdb', '*_93.txt']
        )

        # Cleanup in destination path (only *.gdb and *_93.txt)
        self.file_manager.cleanup_old_data(
            project.get("copy_destination_path"),
            days=cleanup_days,
            patterns=['*_93.gdb', '*_93.txt']
        )

        project_logger.success(f"Workflow completed successfully for project: {project_name}")
        return True

    def run_all_projects(self) -> dict:
        """
        Run workflow for all enabled projects.

        Returns:
            Dict with results for each project
        """
        results = {}
        projects = self.config.get_projects()

        if not projects:
            self.logger.warning("No projects configured")
            return results

        enabled_projects = [p for p in projects if p.get("enabled", True)]
        self.logger.info(f"Running {len(enabled_projects)} enabled projects")

        for project in enabled_projects:
            name = project.get("project_name")
            try:
                results[name] = self.run_project(name)
            except Exception as e:
                self.logger.error(f"Error running project {name}: {str(e)}")
                results[name] = False

        # Summary
        success_count = sum(1 for v in results.values() if v)
        self.logger.info(f"Completed: {success_count}/{len(results)} projects successful")

        return results

    def cleanup_all_projects(self) -> dict:
        """Run cleanup for all projects (only *_93.gdb and *_93.txt files)."""
        results = {}
        projects = self.config.get_projects()
        cleanup_days = self.config.get_global_settings().get("cleanup_days", 2)
        patterns = ['*_93.gdb', '*_93.txt']

        for project in projects:
            name = project.get("project_name")
            try:
                # Cleanup converted path (only *_93.gdb and *_93.txt)
                self.file_manager.cleanup_old_data(
                    project.get("converted_gdb_path"),
                    days=cleanup_days,
                    patterns=patterns
                )
                # Cleanup destination path (only *_93.gdb and *_93.txt)
                self.file_manager.cleanup_old_data(
                    project.get("copy_destination_path"),
                    days=cleanup_days,
                    patterns=patterns
                )
                results[name] = True
            except Exception as e:
                self.logger.error(f"Cleanup error for {name}: {str(e)}")
                results[name] = False

        return results


class CLIMenu:
    """Interactive command-line menu interface."""

    def __init__(self, manager: FMEWorkflowManager):
        self.manager = manager

    def clear_screen(self):
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """Print the menu header."""
        print("\n" + "=" * 50)
        print("       FME WORKFLOW MANAGER v1.0")
        print("=" * 50)

    def print_menu(self):
        """Print the main menu."""
        self.print_header()
        print("""
  1. List All Projects
  2. Add New Project
  3. Edit Project
  4. Delete Project
  5. Run Single Project
  6. Run All Enabled Projects
  7. View Project Logs
  8. View All Logs
  9. Manual Cleanup (Delete Old Data)
  10. System Status
  11. Settings
  12. Schedule Management
  0. Exit
""")
        print("-" * 50)

    def get_input(self, prompt: str, required: bool = True) -> str:
        """Get user input with optional validation."""
        while True:
            value = input(prompt).strip()
            if value or not required:
                return value
            print("  This field is required. Please try again.")

    def list_projects(self):
        """Display all configured projects."""
        self.clear_screen()
        print("\n" + "=" * 60)
        print("  CONFIGURED PROJECTS")
        print("=" * 60)

        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects configured yet.")
            print("  Use option 2 to add a new project.")
        else:
            for i, project in enumerate(projects, 1):
                status = "[ENABLED]" if project.get("enabled", True) else "[DISABLED]"
                schedule = project.get("schedule")
                sched_info = f"[SCHEDULED: {schedule.get('type')} @ {schedule.get('start_time')}]" if schedule else ""
                print(f"\n  {i}. {project.get('project_name')} {status} {sched_info}")
                print(f"     Prefix: {project.get('prefix')}")
                print(f"     FME Workspace: {project.get('fme_workspace_path')}")
                print(f"     Output GDB Path: {project.get('output_gdb_path')}")
                print(f"     Converted GDB Path: {project.get('converted_gdb_path')}")
                print(f"     Copy Destination: {project.get('copy_destination_path')}")

        print("\n" + "-" * 60)
        input("\nPress Enter to continue...")

    def add_project(self):
        """Add a new project interactively."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  ADD NEW PROJECT")
        print("=" * 50)

        # Get projects base path from settings
        settings = self.manager.config.get_global_settings()
        projects_base_path = settings.get("projects_base_path", "")

        if not projects_base_path:
            print("\n  ERROR: projects_base_path not configured!")
            print("  Please set it in config/projects.json")
            input("\nPress Enter to continue...")
            return

        print(f"\n  Projects Base Path: {projects_base_path}")
        print("\n  Enter project details:\n")

        # Get prefix (this will be the folder name)
        prefix = self.get_input("  Project Prefix (folder name): ")

        # Check if project already exists
        if self.manager.config.get_project(prefix):
            print(f"\n  Error: Project '{prefix}' already exists!")
            input("\nPress Enter to continue...")
            return

        # Get source FMW path
        source_fmw_path = self.get_input("  Source FMW File Path: ")

        # Validate FMW file exists
        if not Path(source_fmw_path).exists():
            print(f"\n  Error: FMW file not found: {source_fmw_path}")
            input("\nPress Enter to continue...")
            return

        if not source_fmw_path.lower().endswith('.fmw'):
            print("\n  Error: File must be a .fmw file!")
            input("\nPress Enter to continue...")
            return

        # Get copy destination path
        copy_destination_path = self.get_input("  Copy Destination Path: ")

        # Create project folder path
        project_folder = Path(projects_base_path) / prefix
        fmw_filename = Path(source_fmw_path).name
        dest_fmw_path = project_folder / fmw_filename

        print("\n" + "-" * 50)
        print("  Review:")
        print(f"    Prefix: {prefix}")
        print(f"    Project Folder: {project_folder}")
        print(f"    FMW Source: {source_fmw_path}")
        print(f"    FMW Destination: {dest_fmw_path}")
        print(f"    Output GDB Path: {project_folder}")
        print(f"    Converted 9.3 GDB Path: {project_folder}")
        print(f"    Copy Destination: {copy_destination_path}")

        confirm = input("\n  Create project and copy FMW? (y/n): ").strip().lower()
        if confirm == 'y':
            try:
                # Create project folder
                project_folder.mkdir(parents=True, exist_ok=True)
                print(f"\n  Created folder: {project_folder}")

                # Copy FMW file to project folder
                shutil.copy2(source_fmw_path, dest_fmw_path)
                print(f"  Copied FMW to: {dest_fmw_path}")

                # Create project config
                project = {
                    "project_name": prefix,
                    "prefix": prefix,
                    "fme_workspace_path": str(dest_fmw_path),
                    "output_gdb_path": str(project_folder),
                    "converted_gdb_path": str(project_folder),
                    "copy_destination_path": copy_destination_path,
                    "enabled": True,
                    "created_at": datetime.now().isoformat()
                }

                if self.manager.config.add_project(project):
                    print("\n  Project added successfully!")
                    self.manager.logger.info(f"New project added: {prefix}")

                    # Ask about scheduling
                    schedule = input("\n  Do you want to schedule this project? (y/n): ").strip().lower()
                    if schedule == 'y':
                        self._setup_project_schedule(prefix)
                else:
                    print("\n  Error: Failed to save project config.")

            except Exception as e:
                print(f"\n  Error creating project: {str(e)}")
        else:
            print("\n  Project not created.")

        input("\nPress Enter to continue...")

    def _setup_project_schedule(self, project_name: str):
        """Setup schedule for a project."""
        print("\n" + "-" * 50)
        print("  SCHEDULE SETUP")
        print("-" * 50)

        print("\n  Schedule Type:")
        print("    1. Daily - runs ONCE per day at set time")
        print("    2. Weekly - runs ONCE on selected days at set time")
        print("    3. Repeat - runs every X hours and Y minutes (during work hours)")

        schedule_choice = input("\n  Select (1-3): ").strip()

        schedule_info = {}
        task_name = f"{project_name}_Schedule"

        if schedule_choice == '1':
            # Daily - once per day
            print("\n  [DAILY] Runs ONE time per day")
            start_time = input("  Run at what time? (HH:MM, e.g. 09:00): ").strip() or "09:00"

            print(f"\n  Summary: Will run ONCE every day at {start_time}")

            success, message = self.manager.scheduler.create_scheduled_task(
                task_name=task_name,
                project_name=project_name,
                schedule_type='DAILY',
                start_time=start_time,
                interval=1
            )
            schedule_info = {"type": "DAILY", "start_time": start_time, "interval": 1}

        elif schedule_choice == '2':
            # Weekly
            print("\n  [WEEKLY] Runs ONE time on selected days")
            start_time = input("  Run at what time? (HH:MM, e.g. 09:00): ").strip() or "09:00"
            print("\n  Days of week (comma-separated):")
            print("    MON, TUE, WED, THU, FRI, SAT, SUN")
            days_of_week = input("  Enter days (e.g. MON,WED,FRI): ").strip().upper() or "MON,TUE,WED,THU,FRI"

            print(f"\n  Summary: Will run ONCE at {start_time} on: {days_of_week}")

            success, message = self.manager.scheduler.create_scheduled_task(
                task_name=task_name,
                project_name=project_name,
                schedule_type='WEEKLY',
                start_time=start_time,
                days_of_week=days_of_week
            )
            schedule_info = {"type": "WEEKLY", "start_time": start_time, "days_of_week": days_of_week}

        elif schedule_choice == '3':
            # Repeat every X hours and Y minutes during work hours
            print("\n  [REPEAT] Runs every X hours and Y minutes during work hours")
            print("\n  Set interval:")

            hours_input = input("    Hours (0-23, e.g. 1): ").strip()
            hours = int(hours_input) if hours_input.isdigit() else 0

            minutes_input = input("    Minutes (0-59, e.g. 30): ").strip()
            minutes = int(minutes_input) if minutes_input.isdigit() else 0

            # Calculate total minutes
            total_minutes = (hours * 60) + minutes

            if total_minutes <= 0:
                print("\n  Error: Interval must be greater than 0!")
                return

            print(f"\n  Set work hours (when task should run):")
            start_hour = input("    Start hour (0-23, e.g. 08): ").strip() or "08"
            end_hour = input("    End hour (0-23, e.g. 20): ").strip() or "20"

            # Format interval for display
            if hours > 0 and minutes > 0:
                interval_str = f"{hours} hour(s) and {minutes} minute(s)"
            elif hours > 0:
                interval_str = f"{hours} hour(s)"
            else:
                interval_str = f"{minutes} minute(s)"

            print(f"\n  Summary: Will run every {interval_str}")
            print(f"           From {start_hour}:00 to {end_hour}:00 daily")

            success, message = self.manager.scheduler.create_minute_schedule(
                task_name=task_name,
                project_name=project_name,
                interval_minutes=total_minutes,
                start_hour=int(start_hour),
                end_hour=int(end_hour)
            )
            schedule_info = {
                "type": "REPEAT",
                "interval_hours": hours,
                "interval_minutes": minutes,
                "total_minutes": total_minutes,
                "start_hour": start_hour,
                "end_hour": end_hour
            }
        else:
            print("  Invalid choice.")
            return

        print(f"\n  Creating scheduled task: {task_name}")

        if success:
            print(f"  {message}")
            schedule_info["task_name"] = task_name
            self.manager.config.update_project(project_name, {"schedule": schedule_info})
        else:
            print(f"  Error: {message}")

    def edit_project(self):
        """Edit an existing project."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  EDIT PROJECT")
        print("=" * 50)

        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects to edit.")
            input("\nPress Enter to continue...")
            return

        print("\nSelect project to edit:\n")
        for i, p in enumerate(projects, 1):
            status = "[ENABLED]" if p.get("enabled", True) else "[DISABLED]"
            print(f"  {i}. {p.get('project_name')} {status}")

        try:
            choice = int(input("\nEnter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(projects):
                project = projects[choice - 1]
                self._edit_project_fields(project)
        except ValueError:
            print("  Invalid selection.")
            input("\nPress Enter to continue...")

    def _edit_project_fields(self, project: dict):
        """Edit individual project fields."""
        print(f"\n  Editing: {project.get('project_name')}")
        print("  (Press Enter to keep current value)\n")

        fields = [
            ("fme_workspace_path", "FME Workspace Path"),
            ("prefix", "Prefix"),
            ("output_gdb_path", "Output GDB Directory"),
            ("converted_gdb_path", "Converted GDB Path"),
            ("copy_destination_path", "Copy Destination Path"),
        ]

        updates = {}
        for field, label in fields:
            current = project.get(field, "")
            new_value = input(f"  {label} [{current}]: ").strip()
            if new_value:
                updates[field] = new_value

        # Toggle enabled status
        current_status = "enabled" if project.get("enabled", True) else "disabled"
        toggle = input(f"  Toggle status? Currently {current_status} (y/n): ").strip().lower()
        if toggle == 'y':
            updates["enabled"] = not project.get("enabled", True)

        if updates:
            confirm = input("\n  Save changes? (y/n): ").strip().lower()
            if confirm == 'y':
                if self.manager.config.update_project(project.get("project_name"), updates):
                    print("\n  Project updated successfully!")
                else:
                    print("\n  Error: Failed to update project.")
        else:
            print("\n  No changes made.")

        input("\nPress Enter to continue...")

    def delete_project(self):
        """Delete a project."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  DELETE PROJECT")
        print("=" * 50)

        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects to delete.")
            input("\nPress Enter to continue...")
            return

        print("\nSelect project to delete:\n")
        for i, p in enumerate(projects, 1):
            print(f"  {i}. {p.get('project_name')}")

        try:
            choice = int(input("\nEnter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(projects):
                project = projects[choice - 1]
                name = project.get("project_name")

                confirm = input(f"\n  Are you sure you want to delete '{name}'? (yes/no): ").strip().lower()
                if confirm == 'yes':
                    if self.manager.config.delete_project(name):
                        print(f"\n  Project '{name}' deleted successfully!")
                        self.manager.logger.info(f"Project deleted: {name}")
                    else:
                        print("\n  Error: Failed to delete project.")
                else:
                    print("\n  Deletion cancelled.")
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def run_single_project(self):
        """Run a single project's workflow."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  RUN SINGLE PROJECT")
        print("=" * 50)

        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects configured.")
            input("\nPress Enter to continue...")
            return

        print("\nSelect project to run:\n")
        for i, p in enumerate(projects, 1):
            status = "[ENABLED]" if p.get("enabled", True) else "[DISABLED]"
            print(f"  {i}. {p.get('project_name')} {status}")

        try:
            choice = int(input("\nEnter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(projects):
                project = projects[choice - 1]
                name = project.get("project_name")

                print(f"\n  Starting workflow for '{name}'...")
                print("-" * 50)

                success = self.manager.run_project(name)

                print("-" * 50)
                if success:
                    print(f"\n  Workflow completed successfully for '{name}'!")
                else:
                    print(f"\n  Workflow failed for '{name}'. Check logs for details.")
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def run_all_projects(self):
        """Run all enabled projects."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  RUN ALL ENABLED PROJECTS")
        print("=" * 50)

        projects = [p for p in self.manager.config.get_projects() if p.get("enabled", True)]
        if not projects:
            print("\n  No enabled projects to run.")
            input("\nPress Enter to continue...")
            return

        print(f"\n  Found {len(projects)} enabled projects:")
        for p in projects:
            print(f"    - {p.get('project_name')}")

        confirm = input("\n  Start all workflows? (y/n): ").strip().lower()
        if confirm != 'y':
            print("\n  Cancelled.")
            input("\nPress Enter to continue...")
            return

        print("\n" + "-" * 50)
        results = self.manager.run_all_projects()
        print("-" * 50)

        print("\n  Results:")
        for name, success in results.items():
            status = "SUCCESS" if success else "FAILED"
            print(f"    {name}: {status}")

        input("\nPress Enter to continue...")

    def view_project_logs(self):
        """View logs for a specific project."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  VIEW PROJECT LOGS")
        print("=" * 50)

        logs_dir = self.manager.base_path / "logs"
        log_files = list(logs_dir.glob("*_workflow.log"))

        if not log_files:
            print("\n  No project log files found.")
            input("\nPress Enter to continue...")
            return

        print("\nSelect log file to view:\n")
        for i, log_file in enumerate(log_files, 1):
            print(f"  {i}. {log_file.name}")

        try:
            choice = int(input("\nEnter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(log_files):
                log_file = log_files[choice - 1]
                lines = WorkflowLogger.read_log_file(log_file, lines=100)

                print(f"\n  Last 100 lines of {log_file.name}:")
                print("-" * 50)
                for line in lines:
                    print(line.rstrip())
                print("-" * 50)
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def view_all_logs(self):
        """View the master log file."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  VIEW MASTER LOG")
        print("=" * 50)

        master_log = self.manager.base_path / "logs" / "fme_manager.log"

        if not master_log.exists():
            print("\n  Master log file not found.")
            input("\nPress Enter to continue...")
            return

        lines = WorkflowLogger.read_log_file(master_log, lines=100)

        print(f"\n  Last 100 lines of master log:")
        print("-" * 50)
        for line in lines:
            print(line.rstrip())
        print("-" * 50)

        input("\nPress Enter to continue...")

    def manual_cleanup(self):
        """Manually run cleanup on all projects."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  MANUAL CLEANUP")
        print("=" * 50)

        cleanup_days = self.manager.config.get_global_settings().get("cleanup_days", 2)
        print(f"\n  Current cleanup threshold: {cleanup_days} days")
        print("  Only deletes: *_93.gdb and *_93.txt files")

        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects configured.")
            input("\nPress Enter to continue...")
            return

        patterns = ['*_93.gdb', '*_93.txt']

        # Option to do dry run first
        dry_run = input("\n  Run dry-run first to see what would be deleted? (y/n): ").strip().lower()

        if dry_run == 'y':
            print("\n  [DRY RUN] Checking for old *_93.gdb and *_93.txt files...")
            print("-" * 50)
            for project in projects:
                name = project.get("project_name")
                print(f"\n  Project: {name}")

                self.manager.file_manager.cleanup_old_data(
                    project.get("converted_gdb_path"),
                    days=cleanup_days,
                    patterns=patterns,
                    dry_run=True
                )
                self.manager.file_manager.cleanup_old_data(
                    project.get("copy_destination_path"),
                    days=cleanup_days,
                    patterns=patterns,
                    dry_run=True
                )
            print("-" * 50)

        confirm = input("\n  Proceed with actual cleanup? (y/n): ").strip().lower()
        if confirm == 'y':
            print("\n  Running cleanup...")
            results = self.manager.cleanup_all_projects()

            print("\n  Cleanup Results:")
            for name, success in results.items():
                status = "SUCCESS" if success else "FAILED"
                print(f"    {name}: {status}")
        else:
            print("\n  Cleanup cancelled.")

        input("\nPress Enter to continue...")

    def system_status(self):
        """Display system status and check dependencies."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  SYSTEM STATUS")
        print("=" * 50)

        # Check FME
        print("\n  Checking FME...")
        fme_available, fme_msg = self.manager.fme_runner.check_fme_available()
        print(f"    FME: {'OK' if fme_available else 'NOT FOUND'}")
        print(f"    {fme_msg}")

        # Check GDAL
        print("\n  Checking GDAL...")
        gdal_available, gdal_msg = self.manager.gdb_converter.check_gdal_available()
        print(f"    GDAL: {'OK' if gdal_available else 'NOT FOUND'}")
        print(f"    {gdal_msg}")

        # Check FileGDB driver
        if gdal_available:
            fgdb_available, fgdb_msg = self.manager.gdb_converter.check_filegdb_driver()
            print(f"    FileGDB Driver: {'OK' if fgdb_available else 'NOT FOUND'}")
            print(f"    {fgdb_msg}")

        # Project count
        projects = self.manager.config.get_projects()
        enabled = len([p for p in projects if p.get("enabled", True)])
        print(f"\n  Projects: {len(projects)} total, {enabled} enabled")

        # Global settings
        settings = self.manager.config.get_global_settings()
        print(f"\n  Global Settings:")
        print(f"    Projects Base Path: {settings.get('projects_base_path', 'NOT SET')}")
        print(f"    Cleanup Days: {settings.get('cleanup_days', 2)}")
        print(f"    FME Executable: {settings.get('fme_executable', 'fme.exe')}")
        print(f"    Log Level: {settings.get('log_level', 'INFO')}")

        input("\nPress Enter to continue...")

    def settings_menu(self):
        """Edit global settings."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  SETTINGS")
        print("=" * 50)

        settings = self.manager.config.get_global_settings()

        print("\n  Current Settings:")
        print(f"    1. Projects Base Path: {settings.get('projects_base_path', 'NOT SET')}")
        print(f"    2. Cleanup Days: {settings.get('cleanup_days', 2)}")
        print(f"    3. FME Executable: {settings.get('fme_executable', 'fme.exe')}")
        print(f"    4. ArcMap Python Path: {settings.get('arcmap_python_path', 'NOT SET')}")

        print("\n  Enter number to edit (0 to go back):")

        try:
            choice = input("\n  Choice: ").strip()

            if choice == '1':
                current = settings.get('projects_base_path', '')
                print(f"\n  Current: {current}")
                new_value = input("  New Projects Base Path: ").strip()
                if new_value:
                    self.manager.config.update_global_settings({"projects_base_path": new_value})
                    print("\n  Updated successfully!")

            elif choice == '2':
                current = settings.get('cleanup_days', 2)
                print(f"\n  Current: {current}")
                new_value = input("  New Cleanup Days: ").strip()
                if new_value.isdigit():
                    self.manager.config.update_global_settings({"cleanup_days": int(new_value)})
                    print("\n  Updated successfully!")
                else:
                    print("\n  Invalid number.")

            elif choice == '3':
                current = settings.get('fme_executable', 'fme.exe')
                print(f"\n  Current: {current}")
                new_value = input("  New FME Executable: ").strip()
                if new_value:
                    self.manager.config.update_global_settings({"fme_executable": new_value})
                    print("\n  Updated successfully!")

            elif choice == '4':
                current = settings.get('arcmap_python_path', '')
                print(f"\n  Current: {current}")
                print("  (Usually: C:\\Python27\\ArcGIS10.1\\python.exe)")
                new_value = input("  New ArcMap Python Path: ").strip()
                if new_value:
                    self.manager.config.update_global_settings({"arcmap_python_path": new_value})
                    print("\n  Updated successfully!")
                    print("  NOTE: Restart the manager to apply changes.")

            elif choice == '0':
                return

        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def schedule_management(self):
        """Manage scheduled tasks."""
        self.clear_screen()
        print("\n" + "=" * 50)
        print("  SCHEDULE MANAGEMENT")
        print("=" * 50)

        print("""
  1. List All Scheduled Tasks
  2. Add Schedule to Project
  3. Delete Schedule
  4. Enable/Disable Schedule
  5. Run Task Now
  0. Back to Main Menu
""")

        choice = input("  Enter choice: ").strip()

        if choice == '1':
            self._list_scheduled_tasks()
        elif choice == '2':
            self._add_schedule_to_project()
        elif choice == '3':
            self._delete_schedule()
        elif choice == '4':
            self._toggle_schedule()
        elif choice == '5':
            self._run_task_now()

    def _list_scheduled_tasks(self):
        """List all scheduled tasks."""
        print("\n  Fetching scheduled tasks...")
        success, tasks = self.manager.scheduler.list_all_tasks()

        if success and isinstance(tasks, list):
            if tasks:
                print("\n  Scheduled Tasks:")
                print("-" * 50)
                for task in tasks:
                    print(f"    Task: {task.get('TaskName', 'N/A')}")
                    print(f"    Status: {task.get('Status', 'N/A')}")
                    print(f"    Next Run: {task.get('Next Run Time', 'N/A')}")
                    print(f"    Last Run: {task.get('Last Run Time', 'N/A')}")
                    print()
            else:
                print("\n  No scheduled tasks found.")
        else:
            print(f"\n  {tasks}")

        # Also show project schedules from config
        print("\n  Project Schedules (from config):")
        print("-" * 50)
        projects = self.manager.config.get_projects()
        for project in projects:
            schedule = project.get('schedule')
            if schedule:
                print(f"    Project: {project.get('project_name')}")
                print(f"    Type: {schedule.get('type')}")
                print(f"    Time: {schedule.get('start_time')}")
                print(f"    Interval: {schedule.get('interval')}")
                if schedule.get('days_of_week'):
                    print(f"    Days: {schedule.get('days_of_week')}")
                print()

        input("\nPress Enter to continue...")

    def _add_schedule_to_project(self):
        """Add schedule to existing project."""
        projects = self.manager.config.get_projects()
        if not projects:
            print("\n  No projects available.")
            input("\nPress Enter to continue...")
            return

        print("\n  Select project to schedule:\n")
        for i, p in enumerate(projects, 1):
            has_schedule = "[SCHEDULED]" if p.get('schedule') else ""
            print(f"    {i}. {p.get('project_name')} {has_schedule}")

        try:
            choice = int(input("\n  Enter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(projects):
                project = projects[choice - 1]
                self._setup_project_schedule(project.get('project_name'))
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def _delete_schedule(self):
        """Delete a scheduled task."""
        projects = self.manager.config.get_projects()
        scheduled = [p for p in projects if p.get('schedule')]

        if not scheduled:
            print("\n  No scheduled projects found.")
            input("\nPress Enter to continue...")
            return

        print("\n  Select schedule to delete:\n")
        for i, p in enumerate(scheduled, 1):
            print(f"    {i}. {p.get('project_name')}")

        try:
            choice = int(input("\n  Enter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(scheduled):
                project = scheduled[choice - 1]
                task_name = project.get('schedule', {}).get('task_name')

                if task_name:
                    confirm = input(f"\n  Delete schedule for '{project.get('project_name')}'? (y/n): ").strip().lower()
                    if confirm == 'y':
                        success, message = self.manager.scheduler.delete_scheduled_task(task_name)
                        print(f"\n  {message}")

                        # Remove schedule from config
                        self.manager.config.update_project(project.get('project_name'), {"schedule": None})
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def _toggle_schedule(self):
        """Enable or disable a scheduled task."""
        projects = self.manager.config.get_projects()
        scheduled = [p for p in projects if p.get('schedule')]

        if not scheduled:
            print("\n  No scheduled projects found.")
            input("\nPress Enter to continue...")
            return

        print("\n  Select schedule to enable/disable:\n")
        for i, p in enumerate(scheduled, 1):
            print(f"    {i}. {p.get('project_name')}")

        try:
            choice = int(input("\n  Enter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(scheduled):
                project = scheduled[choice - 1]
                task_name = project.get('schedule', {}).get('task_name')

                if task_name:
                    action = input("\n  (E)nable or (D)isable? ").strip().upper()
                    if action == 'E':
                        success, message = self.manager.scheduler.enable_task(task_name)
                    elif action == 'D':
                        success, message = self.manager.scheduler.disable_task(task_name)
                    else:
                        message = "Invalid action"
                    print(f"\n  {message}")
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def _run_task_now(self):
        """Run a scheduled task immediately."""
        projects = self.manager.config.get_projects()
        scheduled = [p for p in projects if p.get('schedule')]

        if not scheduled:
            print("\n  No scheduled projects found.")
            input("\nPress Enter to continue...")
            return

        print("\n  Select task to run now:\n")
        for i, p in enumerate(scheduled, 1):
            print(f"    {i}. {p.get('project_name')}")

        try:
            choice = int(input("\n  Enter number (0 to cancel): "))
            if choice == 0:
                return
            if 1 <= choice <= len(scheduled):
                project = scheduled[choice - 1]
                task_name = project.get('schedule', {}).get('task_name')

                if task_name:
                    print(f"\n  Running task: {task_name}")
                    success, message = self.manager.scheduler.run_task_now(task_name)
                    print(f"  {message}")
        except ValueError:
            print("  Invalid selection.")

        input("\nPress Enter to continue...")

    def run(self):
        """Run the interactive menu loop."""
        while True:
            self.clear_screen()
            self.print_menu()

            try:
                choice = input("  Enter your choice: ").strip()

                if choice == '1':
                    self.list_projects()
                elif choice == '2':
                    self.add_project()
                elif choice == '3':
                    self.edit_project()
                elif choice == '4':
                    self.delete_project()
                elif choice == '5':
                    self.run_single_project()
                elif choice == '6':
                    self.run_all_projects()
                elif choice == '7':
                    self.view_project_logs()
                elif choice == '8':
                    self.view_all_logs()
                elif choice == '9':
                    self.manual_cleanup()
                elif choice == '10':
                    self.system_status()
                elif choice == '11':
                    self.settings_menu()
                elif choice == '12':
                    self.schedule_management()
                elif choice == '0':
                    print("\n  Goodbye!")
                    break
                else:
                    print("\n  Invalid choice. Please try again.")
                    input("\nPress Enter to continue...")

            except KeyboardInterrupt:
                print("\n\n  Interrupted. Goodbye!")
                break


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="FME Workflow Manager - Manage FME workspaces with GDB conversion"
    )
    parser.add_argument(
        '--run-all',
        action='store_true',
        help='Run all enabled projects (for scheduled execution)'
    )
    parser.add_argument(
        '--run-project',
        type=str,
        help='Run a specific project by name'
    )
    parser.add_argument(
        '--cleanup-only',
        action='store_true',
        help='Only run cleanup, skip FME execution'
    )
    parser.add_argument(
        '--silent',
        action='store_true',
        help='Suppress console output (for scheduled tasks)'
    )
    parser.add_argument(
        '--base-path',
        type=str,
        default=str(PROJECT_ROOT),
        help='Base path for the manager (default: script directory)'
    )

    args = parser.parse_args()

    manager = FMEWorkflowManager(base_path=args.base_path, silent=args.silent)

    # Command-line mode
    if args.run_all:
        results = manager.run_all_projects()
        success_count = sum(1 for v in results.values() if v)
        sys.exit(0 if success_count == len(results) else 1)

    elif args.run_project:
        success = manager.run_project(args.run_project)
        sys.exit(0 if success else 1)

    elif args.cleanup_only:
        results = manager.cleanup_all_projects()
        success_count = sum(1 for v in results.values() if v)
        sys.exit(0 if success_count == len(results) else 1)

    # Interactive mode
    else:
        menu = CLIMenu(manager)
        menu.run()


if __name__ == "__main__":
    main()
