@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Creating virtual environment...
  py -3 -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --name CarpetMapResizer --onedir --collect-all cv2 --collect-all PIL main.py
if errorlevel 1 (
  echo Build failed. Review the error messages above.
  pause
  exit /b 1
)
echo Build complete: dist\CarpetMapResizer\CarpetMapResizer.exe
pause
