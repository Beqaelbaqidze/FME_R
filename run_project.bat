@echo off
REM ============================================================================
REM FME Runner - Quick Run Specific Project
REM ============================================================================
REM Usage: run_project.bat PROJECT_NAME
REM Example: run_project.bat MERIA
REM ============================================================================

SETLOCAL EnableDelayedExpansion

SET SCRIPT_DIR=%~dp0
SET ENV_PATH=%SCRIPT_DIR%env

REM Check if project name provided
IF "%~1"=="" (
    echo ============================================================================
    echo FME PROJECT RUNNER
    echo ============================================================================
    echo.
    echo Usage: run_project.bat PROJECT_NAME
    echo.
    echo Available projects:
    IF EXIST "%SCRIPT_DIR%PROJECTS" (
        for /D %%d in ("%SCRIPT_DIR%PROJECTS\*") do (
            IF EXIST "%%d\FME_PROJ\*.fmw" (
                echo   - %%~nxd
            )
        )
    ) ELSE (
        echo   No projects folder found.
        echo   Run control_panel.bat first to setup.
    )
    echo.
    pause
    exit /b 1
)

SET PROJECT_NAME=%~1

echo ============================================================================
echo Running Project: %PROJECT_NAME%
echo Started: %DATE% %TIME%
echo ============================================================================
echo.

REM Find conda
SET CONDA_BAT=
IF EXIST "%USERPROFILE%\miniconda3\condabin\conda.bat" SET CONDA_BAT=%USERPROFILE%\miniconda3\condabin\conda.bat
IF EXIST "%USERPROFILE%\anaconda3\condabin\conda.bat" SET CONDA_BAT=%USERPROFILE%\anaconda3\condabin\conda.bat
IF EXIST "C:\ProgramData\miniconda3\condabin\conda.bat" SET CONDA_BAT=C:\ProgramData\miniconda3\condabin\conda.bat
IF EXIST "C:\ProgramData\anaconda3\condabin\conda.bat" SET CONDA_BAT=C:\ProgramData\anaconda3\condabin\conda.bat
IF EXIST "%LOCALAPPDATA%\miniconda3\condabin\conda.bat" SET CONDA_BAT=%LOCALAPPDATA%\miniconda3\condabin\conda.bat
IF EXIST "%LOCALAPPDATA%\anaconda3\condabin\conda.bat" SET CONDA_BAT=%LOCALAPPDATA%\anaconda3\condabin\conda.bat

IF "%CONDA_BAT%"=="" (
    echo ERROR: Conda not found.
    pause
    exit /b 1
)

REM Initialize and activate
call "%CONDA_BAT%" activate base
call conda activate "%ENV_PATH%"

REM Run project
cd /d "%SCRIPT_DIR%"
python project_manager.py --base "%SCRIPT_DIR%" --run "%PROJECT_NAME%"

SET EXIT_CODE=%ERRORLEVEL%

call conda deactivate

echo.
echo ============================================================================
echo Finished: %DATE% %TIME%
echo ============================================================================

exit /b %EXIT_CODE%
