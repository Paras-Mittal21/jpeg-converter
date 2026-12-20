@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul || (echo Python launcher not found. Install Python 3.12 x64 first.& pause & exit /b 1)
py -3.12 -m pip install --upgrade pip
if errorlevel 1 goto fail
py -3.12 -m pip install -r requirements.txt
if errorlevel 1 goto fail
py -3.12 -m PyInstaller --noconfirm --clean --onefile --windowed --name ImageToJPG --collect-all rawpy --collect-all pillow_heif --collect-all pillow_avif image_to_jpg.py
if errorlevel 1 goto fail
where iscc >nul 2>nul || (echo Inno Setup compiler is not installed. Install Inno Setup 6, then rerun this file.& pause & exit /b 1)
iscc installer\ImageToJPG.iss
if errorlevel 1 goto fail
echo.
echo Installer created in the dist folder.
pause
exit /b 0
:fail
echo Build failed. Review the error above.
pause
exit /b 1
