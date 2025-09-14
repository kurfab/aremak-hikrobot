@echo off
chcp 65001 >nul

echo.
echo +----------------------------------------------------------+
echo ^|                                                          ^|
echo ^|                    🚀 FUSCAN 🚀                     ^|
echo ^|                                                          ^|
echo ^|              Hikrobot Kurulum Scripti              ^|
echo ^|                                                          ^|
echo ^|            📅 %DATE% %TIME%            ^|
echo ^|                                                          ^|
echo +----------------------------------------------------------+
echo.
echo 🔧 Otomatik Kurulum ve Dosya Kopyalama Sistemi
echo 📊 Hikrobot SDK Entegrasyonu
echo.

cd /d %~dp0

echo 🔍 Gerekli dosyaları kontrol ediyorum...
echo.

REM Ana proje yolunu belirle (bu scriptin bulunduğu yerin parent'ı)
set "MAIN_PROJECT=%~dp0.."

echo Ana proje yolu: %MAIN_PROJECT%
echo.

REM SDK klasörünü oluştur
if not exist "sdk" mkdir sdk
if not exist "camera" mkdir camera

echo 📁 Klasörler oluşturuldu
echo.

REM SDK dosyalarını kopyala
echo 📋 SDK dosyalarını kopyalıyorum...

if exist "%MAIN_PROJECT%\sdk\MvCameraControl.dll" (
    copy "%MAIN_PROJECT%\sdk\MvCameraControl.dll" sdk\ >nul
    echo ✅ MvCameraControl.dll kopyalandı
) else (
    echo ❌ MvCameraControl.dll bulunamadı: %MAIN_PROJECT%\sdk\MvCameraControl.dll
)

if exist "%MAIN_PROJECT%\sdk\MvCameraControl_class.py" (
    copy "%MAIN_PROJECT%\sdk\MvCameraControl_class.py" sdk\ >nul
    echo ✅ MvCameraControl_class.py kopyalandı
) else (
    echo ❌ MvCameraControl_class.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\CameraParams_const.py" (
    copy "%MAIN_PROJECT%\sdk\CameraParams_const.py" sdk\ >nul
    echo ✅ CameraParams_const.py kopyalandı
) else (
    echo ❌ CameraParams_const.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\CameraParams_header.py" (
    copy "%MAIN_PROJECT%\sdk\CameraParams_header.py" sdk\ >nul
    echo ✅ CameraParams_header.py kopyalandı
) else (
    echo ❌ CameraParams_header.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\MvCameraControl_header.py" (
    copy "%MAIN_PROJECT%\sdk\MvCameraControl_header.py" sdk\ >nul
    echo ✅ MvCameraControl_header.py kopyalandı
) else (
    echo ❌ MvCameraControl_header.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\MvErrorDefine_const.py" (
    copy "%MAIN_PROJECT%\sdk\MvErrorDefine_const.py" sdk\ >nul
    echo ✅ MvErrorDefine_const.py kopyalandı
) else (
    echo ❌ MvErrorDefine_const.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\PixelType_const.py" (
    copy "%MAIN_PROJECT%\sdk\PixelType_const.py" sdk\ >nul
    echo ✅ PixelType_const.py kopyalandı
) else (
    echo ❌ PixelType_const.py bulunamadı
)

if exist "%MAIN_PROJECT%\sdk\PixelType_header.py" (
    copy "%MAIN_PROJECT%\sdk\PixelType_header.py" sdk\ >nul
    echo ✅ PixelType_header.py kopyalandı
) else (
    echo ❌ PixelType_header.py bulunamadı
)

echo.
echo 📷 Kamera dosyalarını kopyalıyorum...

if exist "%MAIN_PROJECT%\camera\fuscan_camera.py" (
    copy "%MAIN_PROJECT%\camera\fuscan_camera.py" camera\ >nul
    echo ✅ fuscan_camera.py kopyalandı
) else (
    echo ❌ fuscan_camera.py bulunamadı: %MAIN_PROJECT%\camera\fuscan_camera.py
)

echo.
echo 🎉 Kurulum tamamlandı!
echo.
echo 📁 Oluşturulan yapı:
echo    hikrobot/
echo    ├── hikrobot_camera_test.py
echo    ├── run_hikrobot_test.bat
echo    ├── README.md
echo    ├── camera/
echo    │   └── fuscan_camera.py
echo    └── sdk/
echo        ├── MvCameraControl.dll
echo        ├── MvCameraControl_class.py
echo        └── [diğer SDK dosyaları...]
echo.
echo 🚀 Test için: run_hikrobot_test.bat çalıştırın
echo.
pause
