@echo off
REM FME Workflow Manager - Scheduled Task Runner
REM Use this script with Windows Task Scheduler for automated runs

REM Change to the script directory
cd /d "%~dp0"

REM Set timestamp for logging
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set datetime=%%I
set TIMESTAMP=%datetime:~0,8%_%datetime:~8,6%

REM Log file for this run
set LOGFILE=logs\scheduled_run_%TIMESTAMP%.log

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
    echo [%DATE% %TIME%] ERROR: Conda installation not found >> "%LOGFILE%"
    exit /b 1
)

REM Initialize and activate conda
call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%" >> "%LOGFILE%" 2>&1
call conda activate fme_workflow >> "%LOGFILE%" 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo [%DATE% %TIME%] ERROR: Failed to activate conda environment >> "%LOGFILE%"
    exit /b 1
)

echo [%DATE% %TIME%] Starting scheduled run >> "%LOGFILE%"

REM Run all enabled projects with silent mode
python fme_manager.py --run-all --silent >> "%LOGFILE%" 2>&1

IF %ERRORLEVEL% EQU 0 (
    echo [%DATE% %TIME%] Scheduled run completed successfully >> "%LOGFILE%"
) ELSE (
    echo [%DATE% %TIME%] Scheduled run completed with errors >> "%LOGFILE%"
)

exit /b %ERRORLEVEL%
