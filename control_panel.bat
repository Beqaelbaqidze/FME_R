@echo off
REM ============================================================================
REM FME Project Manager - Control Panel Launcher
REM ============================================================================

SETLOCAL EnableDelayedExpansion

SET SCRIPT_DIR=%~dp0
SET ENV_PATH=%SCRIPT_DIR%env

echo ============================================================================
echo FME PROJECT MANAGER
echo ============================================================================
echo.

REM Find conda
SET CONDA_BAT=

IF EXIST "%USERPROFILE%\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=%USERPROFILE%\miniconda3\condabin\conda.bat
    SET CONDA_PATH=%USERPROFILE%\miniconda3
)
IF EXIST "%USERPROFILE%\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=%USERPROFILE%\anaconda3\condabin\conda.bat
    SET CONDA_PATH=%USERPROFILE%\anaconda3
)
IF EXIST "C:\ProgramData\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=C:\ProgramData\miniconda3\condabin\conda.bat
    SET CONDA_PATH=C:\ProgramData\miniconda3
)
IF EXIST "C:\ProgramData\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=C:\ProgramData\anaconda3\condabin\conda.bat
    SET CONDA_PATH=C:\ProgramData\anaconda3
)
IF EXIST "%LOCALAPPDATA%\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=%LOCALAPPDATA%\miniconda3\condabin\conda.bat
    SET CONDA_PATH=%LOCALAPPDATA%\miniconda3
)
IF EXIST "%LOCALAPPDATA%\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=%LOCALAPPDATA%\anaconda3\condabin\conda.bat
    SET CONDA_PATH=%LOCALAPPDATA%\anaconda3
)

IF "%CONDA_BAT%"=="" (
    echo ERROR: Conda not found.
    echo Please install Miniconda from: https://docs.conda.io/en/latest/miniconda.html
    pause
    exit /b 1
)

REM Initialize conda
call "%CONDA_BAT%" activate base

REM Auto-setup environment if needed
IF NOT EXIST "%ENV_PATH%\python.exe" (
    echo Setting up environment for first time...
    echo.
    call conda create -p "%ENV_PATH%" python=3.9 -y
    call conda activate "%ENV_PATH%"
    call conda install -c conda-forge gdal -y
    call conda deactivate
    echo.
    echo Environment setup complete!
    echo.
)

REM Activate environment
call conda activate "%ENV_PATH%"

REM Run control panel
cd /d "%SCRIPT_DIR%"
python project_manager.py --base "%SCRIPT_DIR%"

call conda deactivate
exit /b 0
