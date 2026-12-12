@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Awwal Waqt - Sinkron Data Offline

rem Lokasi data aplikasi (config & cache) dan folder exe
set "APP_DATA=%APPDATA%\Awwal Waqt"
set "EXE_DIR=%~dp0"
if "%EXE_DIR:~-1%"=="\" set "EXE_DIR=%EXE_DIR:~0,-1%"
set "OFFLINE_DIR=%EXE_DIR%\Data Offline"
set "EXE_NAME=Awwal Waqt.exe"

:menu
cls
echo ==============================================
echo    Awwal Waqt - Sinkron Data Offline
echo ==============================================
echo.
echo  [1] Salin dari %%APPDATA%%\Awwal Waqt
echo      ke folder exe: "%OFFLINE_DIR%"
echo.
echo  [2] Salin dari folder exe: "%OFFLINE_DIR%"
echo      ke %%APPDATA%%\Awwal Waqt
echo.
echo  [0] Keluar
echo.
choice /c 120 /n /m "Pilih menu (1/2/0): "
if errorlevel 3 goto :end
if errorlevel 2 goto :to_appdata
if errorlevel 1 goto :to_exe

:to_exe
echo.
if not exist "%APP_DATA%\" (
    echo Folder "%APP_DATA%" tidak ditemukan.
    echo Jalankan Awwal Waqt minimal sekali agar data offline terbentuk.
    pause
    goto :menu
)
call :copy_data "%APP_DATA%" "%OFFLINE_DIR%"
goto :done

:to_appdata
echo.
if not exist "%OFFLINE_DIR%\" (
    echo Folder "%OFFLINE_DIR%" tidak ditemukan.
    echo Salin dulu data dari %%APPDATA%%\Awwal Waqt dengan menu [1].
    pause
    goto :menu
)
tasklist /FI "IMAGENAME eq %EXE_NAME%" 2>nul | find /I "%EXE_NAME%" >nul
if not errorlevel 1 (
    echo Aplikasi Awwal Waqt sedang berjalan.
    echo Tutup aplikasi terlebih dahulu, lalu coba lagi.
    pause
    goto :menu
)
choice /c YN /n /m "Data di %APP_DATA% akan ditimpa. Lanjutkan? (Y/N): "
if errorlevel 2 goto :menu
echo.
call :copy_data "%OFFLINE_DIR%" "%APP_DATA%"
goto :done

:done
echo.
echo Selesai.
pause
goto :menu

:end
endlocal
exit /b 0

rem ---------------------------------------------------------------
rem Subrutin: menyalin file cache dan folder audio
rem   %~1 = folder sumber, %~2 = folder tujuan
rem ---------------------------------------------------------------
:copy_data
set "SRC=%~1"
set "DST=%~2"
if not exist "%DST%\" mkdir "%DST%"

for %%F in (cache_ahmad_sanusi.json cache_kalender.json track_sholat.json) do (
    if exist "%SRC%\%%F" (
        copy /Y "%SRC%\%%F" "%DST%\%%F" >nul
        if errorlevel 1 (echo GAGAL menyalin %%F) else (echo OK      %%F)
    ) else (
        echo LEWATI  %%F ^(tidak ada^)
    )
)

if exist "%SRC%\audio\" (
    xcopy "%SRC%\audio" "%DST%\audio\" /E /I /Y /Q >nul
    if errorlevel 1 (echo GAGAL menyalin folder audio) else (echo OK      audio\)
) else (
    echo LEWATI  audio\ ^(tidak ada^)
)
goto :eof