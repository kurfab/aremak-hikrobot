@echo off
chcp 65001 >nul

echo.
echo +----------------------------------------------------------+
echo ^|                                                          ^|
echo ^|                    🚀 FUSCAN 🚀                     ^|
echo ^|                                                          ^|
echo ^|             Hikrobot Kamera Test Modülü             ^|
echo ^|                                                          ^|
echo ^|            📅 %DATE% %TIME%            ^|
echo ^|                                                          ^|
echo +----------------------------------------------------------+
echo.
echo 🔧 Profesyonel Kamera Test ve Doğrulama Sistemi
echo 📊 Hikrobot/Hikvision SDK Entegrasyonu
echo.

cd /d %~dp0

REM Python kontrol
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python bulunamadı! Python 3.8+ gerekli.
    echo 💡 Kurulum: https://python.org
    pause
    exit /b 1
)

echo ✅ Python bulundu

REM Gerekli kütüphaneleri kontrol et
echo 📦 Gerekli kütüphaneleri kontrol ediyorum...
python -c "import numpy, cv2" >nul 2>&1
if errorlevel 1 (
    echo ⚠️  Gerekli kütüphaneler eksik. Yükleniyor...
    pip install numpy opencv-python
    if errorlevel 1 (
        echo ❌ Kütüphane yükleme hatası!
        pause
        exit /b 1
    )
)

echo ✅ Kütüphaneler hazır

REM Test başlat
echo 🚀 Hikrobot kamera testi başlatılıyor...
echo.

python hikrobot_camera_test.py

if errorlevel 1 (
    echo.
    echo ❌ Test sırasında hata oluştu!
    echo 💡 Yukarıdaki hata mesajlarını kontrol edin
) else (
    echo.
    echo ✅ Test tamamlandı!
)

echo.
echo 📞 Destek için: FUSCAN Teknik Destek
echo ========================================
pause
