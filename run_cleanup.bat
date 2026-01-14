@echo off
REM FME Workflow Manager - Cleanup Only Runner
REM Use this script to run cleanup without executing FME workspaces

REM Change to the script directory
cd /d "%~dp0"

echo ========================================
echo   FME Workflow Manager - Cleanup
echo ========================================
echo.

REM Find conda installation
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
    echo Please install Anaconda or Miniconda.
    pause
    exit /b 1
)

echo Found Conda at: %CONDA_PATH%
echo.

REM Initialize and activate conda
call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%"
call conda activate fme_workflow

IF %ERRORLEVEL% NEQ 0 (
    echo ERROR: Failed to activate conda environment 'fme_workflow'
    pause
    exit /b 1
)

REM Run cleanup only
python fme_manager.py --cleanup-only

pause
