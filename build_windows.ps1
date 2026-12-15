$ErrorActionPreference = "Stop"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean --windowed --name "Jersey Auto Tool" --paths src src\app.py
Write-Host "Build complete: dist\Jersey Auto Tool\Jersey Auto Tool.exe"
