@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "ICON_FILE=%~dp0icon.ico"
if exist "%ICON_FILE%" goto :haveicon
echo PERINGATAN: icon.ico tidak ditemukan di %~dp0
echo Exe akan dibuat dengan icon default. Letakkan icon.ico di folder ini lalu jalankan ulang.
echo.
:haveicon

echo [0/3] Menutup exe lama jika masih berjalan...
taskkill /F /IM "Awwal Waqt.exe" >nul 2>&1
if exist "%~dp0dist\Awwal Waqt.exe" del /F /Q "%~dp0dist\Awwal Waqt.exe" >nul 2>&1
if exist "%~dp0dist\Awwal Waqt.exe" (
    echo GAGAL: dist\Awwal Waqt.exe masih terkunci.
    echo Tutup aplikasi, lalu matikan preview di Explorer atau tunggu antivirus selesai memindai, lalu coba lagi.
    pause
    exit /b 1
)

echo [1/3] Menyiapkan library build...
python -m pip install --upgrade pip
if errorlevel 1 goto :error
python -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo [2/3] Membuat exe tanpa jendela CMD...
if exist "%ICON_FILE%" (
    echo Memakai icon: %ICON_FILE%
    python -m PyInstaller --noconfirm --clean --onefile --windowed --name "Awwal Waqt" --hidden-import PyQt6.QtMultimedia --icon "%ICON_FILE%" Awwal-Waqt.py
) else (
    python -m PyInstaller --noconfirm --clean --onefile --windowed --name "Awwal Waqt" --hidden-import PyQt6.QtMultimedia Awwal-Waqt.py
)
if errorlevel 1 goto :error

echo [3/3] Selesai.
echo File exe: %~dp0dist\Awwal Waqt.exe
echo Jika icon di Explorer masih lama, ganti nama file exe atau restart Windows Explorer.
pause
exit /b 0

:error
echo.
echo Gagal membuat exe. Periksa pesan error di atas.
pause
exit /b 1
