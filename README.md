# FME Project Manager - Windows 11

Multi-project management system for FME workflows with automatic GDAL conversion.

## Quick Start

### Control Panel (Interactive)
```cmd
control_panel.bat
```

### Run Specific Project
```cmd
run_project.bat MERIA
```

## Project Structure

Each project follows this structure:
```
PROJECT_NAME/
├── FME_PROJ/          # Your .fmw workspace files
├── OUTPUT/            # FME output.gdb goes here
├── ARCHIVE/           # Converted 9.3 GDBs archived here
├── LOGS/              # Log and error files
└── config.json        # Project configuration
```

## Control Panel Features

1. **List Projects** - View all configured projects
2. **Create Project** - Create new project with standard structure
3. **Setup Existing** - Configure existing folder as project (must have FME_PROJ with .fmw)
4. **Configure** - Change project settings (active workspace, retention, etc.)
5. **Run Project** - Execute workflow for selected project

## How It Works

1. **FME Execution** → Runs your .fmw workspace
2. **Output** → FME creates `output.gdb` in OUTPUT folder
3. **Conversion** → Creates `Output_93_YYYYMMDD_HHMMSS.gdb` in OUTPUT folder
4. **Archive** → Moves converted GDB to ARCHIVE folder
5. **Cleanup** → Removes files older than retention days from ARCHIVE

## Creating a New Project

### Option 1: From Control Panel
1. Run `control_panel.bat`
2. Select "Create new project"
3. Enter project name
4. Optionally specify path to existing .fmw file

### Option 2: Setup Existing Folder
1. Create folder with `FME_PROJ` subfolder
2. Add your `.fmw` file to `FME_PROJ`
3. Run `control_panel.bat`
4. Select "Setup existing folder"
5. Enter the folder path

## Files

| File | Purpose |
|------|---------|
| `control_panel.bat` | Interactive project manager |
| `run_project.bat` | Quick run specific project |
| `project_manager.py` | Project management logic |
| `fme_runner.py` | Workflow execution engine |

## Requirements

- Windows 11
- Miniconda/Anaconda
- FME Desktop
