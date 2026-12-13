@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
title Royal AI - Derleme (PyInstaller)

cd /d "%~dp0"

echo ==========================================================
echo   ROYAL AI  -  UYGULAMA DERLEME
echo ==========================================================
echo.

REM ------------------------------------------------------------
REM  1) Python ortamini bul (.venv312 -> .venv -> sistem python)
REM ------------------------------------------------------------
set "PY="
if exist ".venv312\Scripts\python.exe" set "PY=.venv312\Scripts\python.exe"
if not defined PY if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY (
    where py >nul 2>nul && set "PY=py -3.12"
)
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo [HATA] Python bulunamadi. https://www.python.org/downloads/ adresinden
    echo        Python 3.12 kurun ve tekrar deneyin.
    pause
    exit /b 1
)
echo [1/5] Python: %PY%

REM ------------------------------------------------------------
REM  2) Gerekli paketler
REM ------------------------------------------------------------
echo [2/5] Gerekli paketler kontrol ediliyor...
%PY% -m pip install --upgrade pip >nul 2>&1
%PY% -m pip install --disable-pip-version-check -q PySide6==6.12.1 huggingface_hub hf_xet pygments nvidia-ml-py pyinstaller
if errorlevel 1 (
    echo [HATA] Paketler kurulamadi. Internet baglantisini kontrol edin.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM  3) llama.cpp ikilisi, site ve ikon kontrolu
REM ------------------------------------------------------------
echo [3/5] Gerekli dosyalar kontrol ediliyor...
if not exist "bin\llama\llama-server.exe" (
    echo [HATA] bin\llama\llama-server.exe bulunamadi!
    echo        llama.cpp Windows CUDA 12.4 surumunu bin\llama icine cikarin.
    pause
    exit /b 1
)
if not exist "site\chat.html" (
    echo [UYARI] site\chat.html bulunamadi - tarayici sohbeti paketlenmeyecek.
)

REM ikon yoksa uret
if not exist "assets\royal.ico" (
    if not exist "assets" mkdir "assets"
    echo        ikon uretiliyor...
    %PY% -c "import sys;sys.path.insert(0,'.');from PySide6.QtWidgets import QApplication;app=QApplication([]);from royal_ai.main_window import make_icon;make_icon().pixmap(256,256).toImage().save('assets/royal.ico','ICO')" 2>nul
)

REM ------------------------------------------------------------
REM  4) Temizlik
REM ------------------------------------------------------------
echo [4/5] Eski derleme temizleniyor...
if exist "build\BenimAI" rmdir /s /q "build\BenimAI"
if exist "dist\BenimAI" rmdir /s /q "dist\BenimAI"

REM ------------------------------------------------------------
REM  5) PyInstaller --onedir
REM ------------------------------------------------------------
echo [5/5] PyInstaller ile derleniyor (birkac dakika surer)...
echo.

%PY% -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --windowed ^
    --name BenimAI ^
    --icon "assets\royal.ico" ^
    --add-data "assets;assets" ^
    --add-data "site;site" ^
    --add-binary "bin\llama\*.dll;bin\llama" ^
    --add-binary "bin\llama\*.exe;bin\llama" ^
    --hidden-import "hf_xet" ^
    --hidden-import "huggingface_hub" ^
    --hidden-import "PySide6.QtNetwork" ^
    --collect-all "pygments" ^
    --collect-all "llama_cpp" ^
    --exclude-module "tkinter" ^
    --exclude-module "matplotlib" ^
    --exclude-module "pandas" ^
    --exclude-module "scipy" ^
    --exclude-module "torch" ^
    --exclude-module "PySide6.QtWebEngineCore" ^
    --exclude-module "PySide6.QtWebEngineWidgets" ^
    --exclude-module "PySide6.Qt3DCore" ^
    --exclude-module "PySide6.QtMultimedia" ^
    --exclude-module "PySide6.QtPdf" ^
    --exclude-module "PySide6.QtQml" ^
    --exclude-module "PySide6.QtQuick" ^
    main.py

if errorlevel 1 (
    echo.
    echo [HATA] Derleme basarisiz oldu. Yukaridaki hata satirlarina bakin.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM  llama.cpp DLL'lerini _internal icine de kopyala (yedek konum)
REM ------------------------------------------------------------
if exist "dist\BenimAI\_internal" (
    if not exist "dist\BenimAI\_internal\bin\llama" mkdir "dist\BenimAI\_internal\bin\llama"
    xcopy /e /i /y /q "bin\llama\*" "dist\BenimAI\_internal\bin\llama\" >nul
)

REM model klasoru (kullanici modeli buraya koyabilir)
if not exist "dist\BenimAI\models" mkdir "dist\BenimAI\models"

echo.
echo ==========================================================
echo   DERLEME TAMAM
echo   Klasor : dist\BenimAI\BenimAI.exe
echo   Sonraki : installer.iss dosyasini Inno Setup ile derleyin
echo ==========================================================
echo.
pause
endlocal
