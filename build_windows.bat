@echo off
REM ==== Watermark Remover - Windows build ====
REM Results (inside this project folder):
REM   dist\WatermarkRemover\                      app folder (portable, runs as-is)
REM   dist\WatermarkRemover-Setup-<version>.exe   Korean/English installer
REM
REM Build environment (venv) and PyInstaller temp files are kept OUTSIDE the
REM project folder, in %USERPROFILE%\.watermark-remover-build, because:
REM  - OneDrive folders (e.g. Desktop) lock/sync files during the build
REM  - Microsoft Store Python fails to create a venv on some non-ASCII paths
REM  - Microsoft Store Python redirects writes under AppData (sandbox)
REM
REM The installer step needs Inno Setup 6 (winget install JRSoftware.InnoSetup).
REM Without it, only the app folder is built.
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "BUILD_ROOT=%USERPROFILE%\.watermark-remover-build"
set "VENV=%BUILD_ROOT%\venv"
set "PY=%VENV%\Scripts\python.exe"

REM Recreate the venv if it is missing or broken (no python or no pip)
if exist "%PY%" (
    "%PY%" -m pip --version >nul 2>&1 || rmdir /s /q "%VENV%"
)
if not exist "%PY%" (
    echo [1/5] Creating build environment: %VENV%
    python -m venv "%VENV%" || goto :error
)
"%PY%" -m pip --version >nul 2>&1 || (echo pip is missing in %VENV% & goto :error)

echo [2/5] Installing pypdf, sv-ttk, tkinterdnd2, PyInstaller
"%PY%" -m pip install --disable-pip-version-check -q -r requirements.txt pyinstaller || goto :error

echo [3/5] Running tests
"%PY%" tests\test_core.py || goto :error

echo [4/5] Building app folder
for /f "delims=" %%v in ('call "%PY%" packaging\make_version_file.py "%BUILD_ROOT%\version_info.txt"') do set "APP_VERSION=%%v"
if not defined APP_VERSION goto :error
if exist "dist\WatermarkRemover.exe" del /q "dist\WatermarkRemover.exe"

"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed ^
    --name WatermarkRemover ^
    --icon "%~dp0watermark_remover\assets\icon.ico" ^
    --version-file "%BUILD_ROOT%\version_info.txt" ^
    --add-data "%~dp0watermark_remover\assets;watermark_remover\assets" ^
    --distpath "%~dp0dist" ^
    --workpath "%BUILD_ROOT%\work" ^
    --specpath "%BUILD_ROOT%" ^
    --exclude-module PIL --exclude-module numpy --exclude-module cryptography ^
    --collect-data sv_ttk ^
    "%~dp0app.py" || goto :error

echo [5/5] Building installer
set "ISCC="
for %%d in ("%LOCALAPPDATA%\Programs\Inno Setup 6" "%ProgramFiles(x86)%\Inno Setup 6" "%ProgramFiles%\Inno Setup 6") do (
    if exist "%%~d\ISCC.exe" set "ISCC=%%~d\ISCC.exe"
)
if not defined ISCC (
    echo Inno Setup 6 not found - skipping installer.
    echo   Install it with:  winget install JRSoftware.InnoSetup
    goto :done
)
"%ISCC%" /Q "/DAppVersion=%APP_VERSION%" "/DDistDir=%~dp0dist\WatermarkRemover" "/DOutDir=%~dp0dist" ^
    "%~dp0packaging\windows\installer.iss" || goto :error
echo Installer: %~dp0dist\WatermarkRemover-Setup-%APP_VERSION%.exe

:done
echo.
echo Build OK (v%APP_VERSION%)
echo   App folder: %~dp0dist\WatermarkRemover\WatermarkRemover.exe
exit /b 0

:error
echo.
echo Build FAILED.
exit /b 1
