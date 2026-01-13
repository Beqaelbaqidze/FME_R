@echo off
REM ============================================================================
REM FME Runner - Windows 11 Batch Launcher (Auto Setup)
REM ============================================================================

SETLOCAL EnableDelayedExpansion

REM ----------------------------------------------------------------------------
REM CONFIGURATION - EDIT THESE PATHS
REM ----------------------------------------------------------------------------

SET SCRIPT_DIR=%~dp0
SET ENV_PATH=%SCRIPT_DIR%env

REM FME Settings
SET FME_EXE_PATH=C:\Program Files\FME\fme.exe
SET FME_WORKSPACE_PATH=C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\FME_PROJ\MERIA.fmw

REM Input/Output paths
SET FME_OUTPUT_GDB=C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA_GDBS\output.gdb
SET DESTINATION_FOLDER=C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\test

REM Retention (days)
SET RETENTION_DAYS=2

REM Logging
SET LOG_FILE=C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_log.txt
SET ERROR_FILE=C:\Users\ISARJVELADZE\OneDrive\Desktop\Runner\MERIA\LOGS\fme_runner_errors.txt

REM ----------------------------------------------------------------------------
REM FIND AND INITIALIZE CONDA
REM ----------------------------------------------------------------------------

echo ============================================================================
echo FME RUNNER WORKFLOW
echo Started: %DATE% %TIME%
echo ============================================================================
echo.

REM Try to find conda in common locations
SET CONDA_BAT=

REM Check user's Miniconda3
IF EXIST "%USERPROFILE%\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=%USERPROFILE%\miniconda3\condabin\conda.bat
    SET CONDA_PATH=%USERPROFILE%\miniconda3
)

REM Check user's Anaconda3
IF EXIST "%USERPROFILE%\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=%USERPROFILE%\anaconda3\condabin\conda.bat
    SET CONDA_PATH=%USERPROFILE%\anaconda3
)

REM Check ProgramData Miniconda3
IF EXIST "C:\ProgramData\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=C:\ProgramData\miniconda3\condabin\conda.bat
    SET CONDA_PATH=C:\ProgramData\miniconda3
)

REM Check ProgramData Anaconda3
IF EXIST "C:\ProgramData\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=C:\ProgramData\anaconda3\condabin\conda.bat
    SET CONDA_PATH=C:\ProgramData\anaconda3
)

REM Check Program Files
IF EXIST "C:\Program Files\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=C:\Program Files\miniconda3\condabin\conda.bat
    SET CONDA_PATH=C:\Program Files\miniconda3
)

REM Check AppData Local
IF EXIST "%LOCALAPPDATA%\miniconda3\condabin\conda.bat" (
    SET CONDA_BAT=%LOCALAPPDATA%\miniconda3\condabin\conda.bat
    SET CONDA_PATH=%LOCALAPPDATA%\miniconda3
)

IF EXIST "%LOCALAPPDATA%\anaconda3\condabin\conda.bat" (
    SET CONDA_BAT=%LOCALAPPDATA%\anaconda3\condabin\conda.bat
    SET CONDA_PATH=%LOCALAPPDATA%\anaconda3
)

REM If not found, show error
IF "%CONDA_BAT%"=="" (
    echo ERROR: Conda installation not found.
    echo.
    echo Searched in:
    echo   - %USERPROFILE%\miniconda3
    echo   - %USERPROFILE%\anaconda3
    echo   - C:\ProgramData\miniconda3
    echo   - C:\ProgramData\anaconda3
    echo   - %LOCALAPPDATA%\miniconda3
    echo   - %LOCALAPPDATA%\anaconda3
    echo.
    echo Please install Miniconda from:
    echo https://docs.conda.io/en/latest/miniconda.html
    echo.
    pause
    exit /b 1
)

echo Found Conda at: %CONDA_PATH%
echo.

REM Initialize conda for this session
call "%CONDA_BAT%" activate base
IF ERRORLEVEL 1 (
    echo ERROR: Failed to initialize conda.
    pause
    exit /b 1
)

REM ----------------------------------------------------------------------------
REM AUTO SETUP - Creates environment if not exists
REM ----------------------------------------------------------------------------

IF NOT EXIST "%ENV_PATH%\python.exe" (
    echo ============================================================================
    echo FIRST RUN - Setting up environment automatically...
    echo ============================================================================
    echo.
    echo This will take a few minutes. Please wait...
    echo.

    REM Create conda environment with Python 3.9
    echo [1/2] Creating Python 3.9 environment...
    call conda create -p "%ENV_PATH%" python=3.9 -y
    IF ERRORLEVEL 1 (
        echo ERROR: Failed to create conda environment.
        pause
        exit /b 1
    )

    REM Install GDAL
    echo.
    echo [2/2] Installing GDAL...
    call conda activate "%ENV_PATH%"
    call conda install -c conda-forge gdal -y
    IF ERRORLEVEL 1 (
        echo ERROR: Failed to install GDAL.
        call conda deactivate
        pause
        exit /b 1
    )
    call conda deactivate

    echo.
    echo ============================================================================
    echo Environment setup complete!
    echo ============================================================================
    echo.
)

REM ----------------------------------------------------------------------------
REM RUN WORKFLOW
REM ----------------------------------------------------------------------------

echo Activating environment...
call conda activate "%ENV_PATH%"
IF ERRORLEVEL 1 (
    echo ERROR: Failed to activate environment.
    pause
    exit /b 1
)

echo Environment: %ENV_PATH%
echo.

REM Show versions
python --version
ogr2ogr --version 2>nul || echo ogr2ogr: checking...
echo.

REM Navigate to script directory
cd /d "%SCRIPT_DIR%"

REM Run the Python script
echo Running FME Workflow...
echo ============================================================================
echo.

python fme_runner.py

REM Capture exit code
SET EXIT_CODE=%ERRORLEVEL%

echo.
echo ============================================================================
IF %EXIT_CODE%==0 (
    echo STATUS: SUCCESS
) ELSE (
    echo STATUS: FAILED - Check error log
)
echo Finished: %DATE% %TIME%
echo.
echo Log file:   %LOG_FILE%
echo Error file: %ERROR_FILE%
echo ============================================================================

call conda deactivate

exit /b %EXIT_CODE%
