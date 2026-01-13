#!/usr/bin/env python3
"""
FME Project Manager - Control Panel
====================================
Manage multiple FME projects with standardized structure.
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict


# =============================================================================
# CONFIGURATION
# =============================================================================

class ProjectConfig:
    """Project configuration handler."""

    CONFIG_FILE = "project_config.json"

    # Standard project structure
    STRUCTURE = {
        "FME_PROJ": "FME workspace (.fmw) files",
        "LOGS": "Log and error files",
        "OUTPUT": "FME output GDB location",
        "ARCHIVE": "Archived 9.3 GDB files"
    }

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.config_path = self.base_path / self.CONFIG_FILE
        self.config = self._load_config()

    def _load_config(self) -> dict:
        """Load or create default config."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)
        return self._default_config()

    def _default_config(self) -> dict:
        """Default configuration."""
        return {
            "projects_root": str(self.base_path / "PROJECTS"),
            "fme_exe_path": r"C:\Program Files\FME\fme.exe",
            "retention_days": 2,
            "active_project": None,
            "projects": {}
        }

    def save(self):
        """Save configuration."""
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=4)

    def get_projects_root(self) -> Path:
        return Path(self.config["projects_root"])

    def set_projects_root(self, path: str):
        self.config["projects_root"] = path
        self.save()


# =============================================================================
# PROJECT MANAGER
# =============================================================================

class ProjectManager:
    """Manages FME projects."""

    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.config = ProjectConfig(base_path)

    def list_projects(self) -> List[Dict]:
        """List all valid projects."""
        projects = []
        projects_root = self.config.get_projects_root()

        if not projects_root.exists():
            return projects

        for item in projects_root.iterdir():
            if item.is_dir():
                project_info = self._validate_project(item)
                if project_info:
                    projects.append(project_info)

        return projects

    def _validate_project(self, project_path: Path) -> Optional[Dict]:
        """Validate project structure and return info."""
        fme_proj_dir = project_path / "FME_PROJ"

        # Check if FME_PROJ exists
        if not fme_proj_dir.exists():
            return None

        # Find .fmw files
        fmw_files = list(fme_proj_dir.glob("*.fmw"))
        if not fmw_files:
            return None

        # Get project config if exists
        proj_config_file = project_path / "config.json"
        proj_config = {}
        if proj_config_file.exists():
            with open(proj_config_file, 'r') as f:
                proj_config = json.load(f)

        return {
            "name": project_path.name,
            "path": str(project_path),
            "fmw_files": [f.name for f in fmw_files],
            "active_fmw": proj_config.get("active_fmw", fmw_files[0].name if fmw_files else None),
            "has_logs": (project_path / "LOGS").exists(),
            "has_output": (project_path / "OUTPUT").exists(),
            "has_archive": (project_path / "ARCHIVE").exists(),
            "configured": proj_config_file.exists()
        }

    def create_project(self, project_name: str, fmw_source_path: Optional[str] = None) -> bool:
        """
        Create new project with standard structure.

        Args:
            project_name: Name of the project
            fmw_source_path: Optional path to existing .fmw file to copy

        Returns:
            True if created successfully
        """
        projects_root = self.config.get_projects_root()
        project_path = projects_root / project_name

        # Check if already exists
        if project_path.exists():
            print(f"ERROR: Project '{project_name}' already exists.")
            return False

        # Create structure
        try:
            project_path.mkdir(parents=True)

            for folder, description in ProjectConfig.STRUCTURE.items():
                (project_path / folder).mkdir()
                # Create README in each folder
                readme = project_path / folder / "README.txt"
                readme.write_text(f"{folder}\n{'=' * len(folder)}\n{description}\n")

            # Copy .fmw file if provided
            if fmw_source_path:
                fmw_source = Path(fmw_source_path)
                if fmw_source.exists() and fmw_source.suffix.lower() == '.fmw':
                    shutil.copy(fmw_source, project_path / "FME_PROJ" / fmw_source.name)
                    print(f"Copied workspace: {fmw_source.name}")
                else:
                    print(f"WARNING: FMW file not found or invalid: {fmw_source_path}")

            # Create default project config
            self._create_project_config(project_path)

            print(f"Project '{project_name}' created at: {project_path}")
            return True

        except Exception as e:
            print(f"ERROR creating project: {e}")
            # Cleanup on failure
            if project_path.exists():
                shutil.rmtree(project_path)
            return False

    def _create_project_config(self, project_path: Path):
        """Create default project configuration."""
        fmw_files = list((project_path / "FME_PROJ").glob("*.fmw"))

        config = {
            "project_name": project_path.name,
            "created": datetime.now().isoformat(),
            "active_fmw": fmw_files[0].name if fmw_files else None,
            "fme_exe_path": self.config.config["fme_exe_path"],
            "retention_days": self.config.config["retention_days"],
            "paths": {
                "fme_proj": str(project_path / "FME_PROJ"),
                "logs": str(project_path / "LOGS"),
                "output": str(project_path / "OUTPUT"),
                "archive": ""  # Empty = user must set custom path (e.g., server)
            }
        }

        config_file = project_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=4)

    def setup_existing_folder(self, folder_path: str) -> bool:
        """
        Setup project structure for existing folder.
        Only works if FME_PROJ with .fmw exists.

        Args:
            folder_path: Path to existing folder

        Returns:
            True if setup successful
        """
        project_path = Path(folder_path)

        if not project_path.exists():
            print(f"ERROR: Folder does not exist: {folder_path}")
            return False

        fme_proj_dir = project_path / "FME_PROJ"

        # Check for FME_PROJ with .fmw
        if not fme_proj_dir.exists():
            print(f"ERROR: FME_PROJ folder not found in: {folder_path}")
            print("Please create FME_PROJ folder and add your .fmw file first.")
            return False

        fmw_files = list(fme_proj_dir.glob("*.fmw"))
        if not fmw_files:
            print(f"ERROR: No .fmw files found in: {fme_proj_dir}")
            print("Please add your FME workspace (.fmw) file to FME_PROJ folder.")
            return False

        # Create missing folders
        for folder in ["LOGS", "OUTPUT", "ARCHIVE"]:
            folder_path_full = project_path / folder
            if not folder_path_full.exists():
                folder_path_full.mkdir()
                print(f"Created: {folder}/")

        # Create config
        self._create_project_config(project_path)
        print(f"Project configured: {project_path.name}")
        print(f"Found workspace(s): {', '.join(f.name for f in fmw_files)}")

        return True

    def get_project_config(self, project_name: str) -> Optional[Dict]:
        """Get project configuration."""
        projects_root = self.config.get_projects_root()
        config_file = projects_root / project_name / "config.json"

        if config_file.exists():
            with open(config_file, 'r') as f:
                return json.load(f)
        return None

    def update_project_config(self, project_name: str, updates: Dict):
        """Update project configuration."""
        projects_root = self.config.get_projects_root()
        config_file = projects_root / project_name / "config.json"

        if config_file.exists():
            with open(config_file, 'r') as f:
                config = json.load(f)
            config.update(updates)
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=4)
            return True
        return False


# =============================================================================
# CONTROL PANEL (CLI)
# =============================================================================

class ControlPanel:
    """Interactive control panel for project management."""

    def __init__(self, base_path: str):
        self.manager = ProjectManager(base_path)
        self.base_path = Path(base_path)

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        print("=" * 60)
        print("       FME PROJECT MANAGER - CONTROL PANEL")
        print("=" * 60)
        print()

    def print_menu(self):
        print("OPTIONS:")
        print("-" * 40)
        print("  1. List all projects")
        print("  2. Create new project")
        print("  3. Setup existing folder as project")
        print("  4. Configure project")
        print("  5. Run project")
        print("  6. Set projects root folder")
        print("  7. Set FME executable path")
        print("  0. Exit")
        print("-" * 40)

    def run(self):
        """Run the control panel."""
        while True:
            self.clear_screen()
            self.print_header()

            # Show current settings
            print(f"Projects Root: {self.manager.config.get_projects_root()}")
            print(f"FME Path: {self.manager.config.config['fme_exe_path']}")
            print()

            self.print_menu()

            choice = input("\nEnter choice: ").strip()

            if choice == "1":
                self.list_projects()
            elif choice == "2":
                self.create_project()
            elif choice == "3":
                self.setup_existing()
            elif choice == "4":
                self.configure_project()
            elif choice == "5":
                self.run_project()
            elif choice == "6":
                self.set_projects_root()
            elif choice == "7":
                self.set_fme_path()
            elif choice == "0":
                print("\nGoodbye!")
                break
            else:
                print("\nInvalid choice.")

            input("\nPress Enter to continue...")

    def list_projects(self):
        """List all projects."""
        self.clear_screen()
        print("=" * 60)
        print("ALL PROJECTS")
        print("=" * 60)

        projects = self.manager.list_projects()

        if not projects:
            print("\nNo projects found.")
            print(f"Projects root: {self.manager.config.get_projects_root()}")
            return

        for i, proj in enumerate(projects, 1):
            status = "OK" if proj["configured"] else "NOT CONFIGURED"
            print(f"\n{i}. {proj['name']} [{status}]")
            print(f"   Path: {proj['path']}")
            print(f"   Workspaces: {', '.join(proj['fmw_files'])}")
            print(f"   Active: {proj['active_fmw']}")

    def create_project(self):
        """Create new project."""
        self.clear_screen()
        print("=" * 60)
        print("CREATE NEW PROJECT")
        print("=" * 60)

        name = input("\nProject name: ").strip()
        if not name:
            print("ERROR: Project name required.")
            return

        fmw_path = input("Path to .fmw file (or press Enter to skip): ").strip()

        if fmw_path and not Path(fmw_path).exists():
            print(f"WARNING: File not found: {fmw_path}")
            confirm = input("Continue without .fmw file? (y/n): ").strip().lower()
            if confirm != 'y':
                return
            fmw_path = None

        self.manager.create_project(name, fmw_path if fmw_path else None)

    def setup_existing(self):
        """Setup existing folder as project."""
        self.clear_screen()
        print("=" * 60)
        print("SETUP EXISTING FOLDER")
        print("=" * 60)
        print()
        print("Requirements:")
        print("  - Folder must contain FME_PROJ subfolder")
        print("  - FME_PROJ must contain at least one .fmw file")
        print()

        folder_path = input("Enter folder path: ").strip()
        if folder_path:
            self.manager.setup_existing_folder(folder_path)

    def configure_project(self):
        """Configure a project."""
        self.clear_screen()
        print("=" * 60)
        print("CONFIGURE PROJECT")
        print("=" * 60)

        projects = self.manager.list_projects()
        if not projects:
            print("\nNo projects found.")
            return

        print("\nSelect project:")
        for i, proj in enumerate(projects, 1):
            print(f"  {i}. {proj['name']}")

        try:
            choice = int(input("\nEnter number: ")) - 1
            if 0 <= choice < len(projects):
                self._configure_project_menu(projects[choice])
        except ValueError:
            print("Invalid selection.")

    def _configure_project_menu(self, project: Dict):
        """Configure specific project."""
        config = self.manager.get_project_config(project["name"])
        if not config:
            print("ERROR: Project config not found.")
            return

        self.clear_screen()
        print("=" * 60)
        print(f"CONFIGURE: {project['name']}")
        print("=" * 60)

        paths = config.get("paths", {})
        archive_path = paths.get("archive", "NOT SET")
        if not archive_path:
            archive_path = "NOT SET (required!)"

        print("\nCurrent settings:")
        print(f"  1. Active FMW: {config.get('active_fmw', 'Not set')}")
        print(f"  2. FME Path: {config.get('fme_exe_path', 'Default')}")
        print(f"  3. Retention Days: {config.get('retention_days', 2)}")
        print(f"  4. Archive Path: {archive_path}")
        print(f"  5. Output Path: {paths.get('output', 'Default')}")
        print()
        print("Available workspaces:")
        for fmw in project["fmw_files"]:
            marker = " *" if fmw == config.get("active_fmw") else ""
            print(f"     - {fmw}{marker}")

        print("\n  0. Back")

        choice = input("\nSelect setting to change: ").strip()

        if choice == "1":
            print("\nAvailable workspaces:")
            for i, fmw in enumerate(project["fmw_files"], 1):
                print(f"  {i}. {fmw}")
            try:
                fmw_choice = int(input("Select: ")) - 1
                if 0 <= fmw_choice < len(project["fmw_files"]):
                    self.manager.update_project_config(
                        project["name"],
                        {"active_fmw": project["fmw_files"][fmw_choice]}
                    )
                    print("Updated!")
            except ValueError:
                pass

        elif choice == "2":
            new_path = input("Enter FME path: ").strip()
            if new_path:
                self.manager.update_project_config(
                    project["name"],
                    {"fme_exe_path": new_path}
                )
                print("Updated!")

        elif choice == "3":
            try:
                days = int(input("Enter retention days: "))
                self.manager.update_project_config(
                    project["name"],
                    {"retention_days": days}
                )
                print("Updated!")
            except ValueError:
                print("Invalid number.")

        elif choice == "4":
            print("\nArchive path can be:")
            print("  - Local folder: C:\\Archive\\ProjectName")
            print("  - Network share: \\\\SERVER\\Share\\Archive")
            print("  - Mapped drive: Z:\\Archive\\ProjectName")
            print()
            new_path = input("Enter archive path: ").strip()
            if new_path:
                # Update paths in config
                paths = config.get("paths", {})
                paths["archive"] = new_path
                self.manager.update_project_config(
                    project["name"],
                    {"paths": paths}
                )
                print("Updated!")

        elif choice == "5":
            print("\nOutput path is where FME creates output.gdb")
            print(f"Current: {paths.get('output', 'Not set')}")
            print()
            new_path = input("Enter output path: ").strip()
            if new_path:
                paths = config.get("paths", {})
                paths["output"] = new_path
                self.manager.update_project_config(
                    project["name"],
                    {"paths": paths}
                )
                print("Updated!")

    def run_project(self):
        """Run a project."""
        self.clear_screen()
        print("=" * 60)
        print("RUN PROJECT")
        print("=" * 60)

        projects = self.manager.list_projects()
        if not projects:
            print("\nNo projects found.")
            return

        print("\nSelect project to run:")
        for i, proj in enumerate(projects, 1):
            status = "READY" if proj["configured"] else "NOT CONFIGURED"
            print(f"  {i}. {proj['name']} [{status}]")

        try:
            choice = int(input("\nEnter number: ")) - 1
            if 0 <= choice < len(projects):
                project = projects[choice]
                if not project["configured"]:
                    print("ERROR: Project not configured. Please configure first.")
                    return

                # Run the project
                self._run_project(project)
        except ValueError:
            print("Invalid selection.")

    def _run_project(self, project: Dict):
        """Execute project workflow."""
        config = self.manager.get_project_config(project["name"])
        if not config:
            print("ERROR: Config not found.")
            return

        paths = config.get("paths", {})

        # Check archive path is set
        archive_path = paths.get("archive", "")
        if not archive_path:
            print("ERROR: Archive path not configured!")
            print("Please configure the project first and set the archive path.")
            print("(Option 4 in Configure menu)")
            return

        print(f"\nRunning project: {project['name']}")
        print(f"Workspace: {config['active_fmw']}")
        print(f"Archive to: {archive_path}")
        print("-" * 40)

        # Import and run fme_runner
        from fme_runner import Config, FMEWorkflow

        # Build config from project settings
        project_path = Path(project["path"])

        # Get paths from config or use defaults
        output_path = paths.get("output", str(project_path / "OUTPUT"))
        logs_path = paths.get("logs", str(project_path / "LOGS"))
        fme_proj_path = paths.get("fme_proj", str(project_path / "FME_PROJ"))

        runner_config = Config(
            fme_exe_path=config.get("fme_exe_path", r"C:\Program Files\FME\fme.exe"),
            fme_workspace_path=str(Path(fme_proj_path) / config["active_fmw"]),
            ogr2ogr_path="ogr2ogr",
            fme_output_gdb=str(Path(output_path) / "output.gdb"),
            destination_folder=archive_path,  # Custom archive path (can be server)
            retention_days=config.get("retention_days", 2),
            log_file=str(Path(logs_path) / "fme_runner_log.txt"),
            error_file=str(Path(logs_path) / "fme_runner_errors.txt")
        )

        # Run workflow
        workflow = FMEWorkflow(runner_config)
        success = workflow.run()

        if success:
            print("\nWorkflow completed successfully!")
            print(f"Output archived to: {archive_path}")
        else:
            print("\nWorkflow failed. Check error log.")

    def set_projects_root(self):
        """Set projects root folder."""
        print(f"\nCurrent: {self.manager.config.get_projects_root()}")
        new_path = input("Enter new projects root path: ").strip()

        if new_path:
            path = Path(new_path)
            if not path.exists():
                create = input("Path doesn't exist. Create? (y/n): ").strip().lower()
                if create == 'y':
                    path.mkdir(parents=True)

            self.manager.config.set_projects_root(new_path)
            print("Updated!")

    def set_fme_path(self):
        """Set FME executable path."""
        print(f"\nCurrent: {self.manager.config.config['fme_exe_path']}")
        new_path = input("Enter FME executable path: ").strip()

        if new_path:
            self.manager.config.config["fme_exe_path"] = new_path
            self.manager.config.save()
            print("Updated!")


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='FME Project Manager')
    parser.add_argument('--base', '-b', default='.', help='Base path for manager')
    parser.add_argument('--list', '-l', action='store_true', help='List projects')
    parser.add_argument('--create', '-c', help='Create new project')
    parser.add_argument('--setup', '-s', help='Setup existing folder')
    parser.add_argument('--run', '-r', help='Run project by name')

    args = parser.parse_args()

    manager = ProjectManager(args.base)

    if args.list:
        projects = manager.list_projects()
        for proj in projects:
            print(f"{proj['name']}: {proj['path']}")
    elif args.create:
        manager.create_project(args.create)
    elif args.setup:
        manager.setup_existing_folder(args.setup)
    elif args.run:
        # Quick run
        config = manager.get_project_config(args.run)
        if config:
            panel = ControlPanel(args.base)
            projects = manager.list_projects()
            for proj in projects:
                if proj["name"] == args.run:
                    panel._run_project(proj)
                    break
        else:
            print(f"Project not found: {args.run}")
    else:
        # Interactive mode
        panel = ControlPanel(args.base)
        panel.run()


if __name__ == "__main__":
    main()
