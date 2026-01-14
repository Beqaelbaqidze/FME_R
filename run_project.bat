@echo off
REM FME Workflow Manager - Run Specific Project
REM Usage: run_project.bat <project_name>

cd /d "%~dp0"

set PROJECT_NAME=%1

if "%PROJECT_NAME%"=="" (
    echo ERROR: Project name required
    exit /b 1
)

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
    echo ERROR: Conda not found >> logs\scheduler_errors.log
    exit /b 1
)

call "%CONDA_PATH%\Scripts\activate.bat" "%CONDA_PATH%"
call conda activate fme_workflow

python fme_manager.py --run-project %PROJECT_NAME% --silent

exit /b %ERRORLEVEL%
