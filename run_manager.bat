@echo off
REM FME Workflow Manager - Interactive Launcher
REM This script activates the conda environment and runs the manager

echo ========================================
echo   FME Workflow Manager Launcher
echo ========================================
echo.

REM Change to the script directory
cd /d "%~dp0"

REM Find and initialize conda
set CONDA_PATH=
if exist "%USERPROFILE%\anaconda3\Scripts\activate.bat" set CONDA_PATH=%USERPROFILE%\anaconda3
if exist "%USERPROFILE%\miniconda3\Scripts\activate.bat" set CONDA_PATH=%USERPROFILE%\miniconda3
if exist "%LOCALAPPDATA%\anaconda3\Scripts\activate.bat" set CONDA_PATH=%LOCALAPPDATA%\anaconda3
if exist "%LOCALAPPDATA%\miniconda3\Scripts\activate.bat" set CONDA_PATH=%LOCALAPPDATA%\miniconda3
if exist "C:\anaconda3\Scripts\activate.bat" set CONDA_PATH=C:\anaconda3
if exist "C:\miniconda3\Scripts\activate.bat" set CONDA_PATH=C:\miniconda3
if exist "C:\ProgramData\anaconda3\Scripts\activate.bat" set CONDA_PATH=C:\ProgramData\anaconda3
if exist "C:\ProgramData\miniconda3\Scripts\activate.bat" set CONDA_PATH=C:\ProgramData\miniconda3

if "%CONDA_PATH%"=="" (
    echo ERROR: Conda installation not found!
    echo Please install Anaconda or Miniconda from:
    echo   https://docs.conda.io/en/latest/miniconda.html
    echo.
    echo Or set CONDA_PATH manually in this script.
    pause
    exit /b 1
)

echo Found Conda at: %CONDA_PATH%
echo.

REM Initialize conda for this session
call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%"

REM Activate the fme_workflow environment
call conda activate fme_workflow

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo ERROR: Environment 'fme_workflow' not found!
    echo Creating environment now...
    echo.
    call conda env create -f environment.yml
    call conda activate fme_workflow
)

REM Run the manager with any passed arguments
python fme_manager.py %*

REM Keep window open if running interactively
IF "%1"=="" (
    pause
)
