@echo off
REM FME Workflow Manager - First Time Setup
REM Run this script once to create the conda environment

echo ========================================
echo   FME Workflow Manager - SETUP
echo ========================================
echo.

REM Change to the script directory
cd /d "%~dp0"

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
    echo.
    echo Please install Miniconda from:
    echo   https://docs.conda.io/en/latest/miniconda.html
    echo.
    echo Download: Miniconda3 Windows 64-bit
    echo During installation, check "Add to PATH" option.
    echo.
    pause
    exit /b 1
)

echo [OK] Found Conda at: %CONDA_PATH%
echo.

REM Initialize conda
call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%"

echo Creating conda environment 'fme_workflow'...
echo This may take a few minutes...
echo.

REM Create the environment
call conda env create -f environment.yml

IF %ERRORLEVEL% NEQ 0 (
    echo.
    echo WARNING: Environment may already exist or there was an error.
    echo Trying to update existing environment...
    call conda env update -f environment.yml --prune
)

echo.
echo ========================================
echo   Setup Complete!
echo ========================================
echo.
echo You can now run the manager with:
echo   run_manager.bat
echo.
echo Or for scheduled tasks use:
echo   run_scheduled.bat
echo.

pause
