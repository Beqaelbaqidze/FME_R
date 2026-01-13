@echo off
REM ============================================================================
REM Push FME_RUNNER to GitHub
REM ============================================================================
REM Run this script from the FME_RUNNER folder on your Windows machine
REM ============================================================================

SET REPO_NAME=FME_RUN

echo ============================================================================
echo Push to GitHub: %REPO_NAME%
echo ============================================================================
echo.

REM Check if git is installed
where git >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Git not found. Please install Git for Windows.
    echo https://git-scm.com/download/win
    pause
    exit /b 1
)

REM Check if gh (GitHub CLI) is installed
where gh >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: GitHub CLI not found. Please install it.
    echo https://cli.github.com/
    pause
    exit /b 1
)

REM Check GitHub auth
gh auth status >nul 2>&1
IF ERRORLEVEL 1 (
    echo You need to login to GitHub first.
    echo.
    gh auth login
)

echo.
echo Creating repository: %REPO_NAME%
echo.

REM Create GitHub repository
gh repo create %REPO_NAME% --public --description "FME Project Manager - Automated GIS workflow with GDAL conversion"

REM Initialize git if not already
IF NOT EXIST ".git" (
    git init
)

REM Add all files
git add .

REM Commit
git commit -m "Initial commit - FME Project Manager

- Multi-project management system
- Automatic GDAL conversion (ArcGIS 9.3 compatible)
- Configurable archive paths (supports network shares)
- Auto conda environment setup

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"

REM Add remote and push
git branch -M main
git remote add origin https://github.com/%USERNAME%/%REPO_NAME%.git 2>nul
git remote set-url origin https://github.com/%USERNAME%/%REPO_NAME%.git
git push -u origin main

echo.
echo ============================================================================
echo Done! Repository created at:
echo https://github.com/%USERNAME%/%REPO_NAME%
echo ============================================================================
pause
