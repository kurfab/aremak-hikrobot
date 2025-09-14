#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
FUSCAN Hikrobot Kamera Test Modülü
Hikrobot/Hikvision kamera entegrasyonu için test ve doğrulama aracı

Kullanım:
python hikrobot_camera_test.py

Özellikler:
- SDK DLL kontrolü
- Kamera cihaz listesi
- Kamera bağlantı testi
- Temel kamera fonksiyonları
- Hata teşhisi ve raporlama
"""

import sys
import os
import time
from datetime import datetime

# Yerel modül yolunu ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)
sys.path.append(os.path.join(current_dir, 'camera'))
sys.path.append(os.path.join(current_dir, 'sdk'))

def print_header():
    """FUSCAN header with ASCII art"""
    print()
    print("+" + "-" * 58 + "+")
    print("|" + " " * 58 + "|")
    print("|" + " " * 20 + "FUSCAN" + " " * 20 + "|")
    print("|" + " " * 58 + "|")
    print("|" + " " * 15 + "Hikrobot Kamera Test Modülü" + " " * 15 + "|")
    print("|" + " " * 58 + "|")
    print("|" + " " * 10 + "" + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " * 10 + "|")
    print("|" + " " * 58 + "|")
    print("+" + "-" * 58 + "+")
    print()
    print("Profesyonel Kamera Test ve Doğrulama Sistemi")
    print("Hikrobot/Hikvision SDK Entegrasyonu")
    print()

def check_dependencies():
    """Gerekli bağımlılıkları kontrol et"""
    print("Gerekli dosyaları kontrol ediyorum...")

    required_files = [
        'camera/fuscan_camera.py',
        'sdk/MvCameraControl_class.py',
        'sdk/CameraParams_header.py',
        'sdk/CameraParams_const.py'
    ]

    missing_files = []
    for file_path in required_files:
        full_path = os.path.join(current_dir, file_path)
        if not os.path.exists(full_path):
            missing_files.append(file_path)

    if missing_files:
        print("Eksik dosyalar:")
        for file in missing_files:
            print(f"   - {file}")
        print("\nCözüm: Gerekli dosyaları kopyalayın")
        return False

    print("Tüm gerekli dosyalar mevcut")
    return True

def test_sdk_dll():
    """SDK DLL'lerini test et"""
    print("\nSDK DLL Testi")
    print("-" * 30)

    try:
        from sdk.MvCameraControl_class import MvCamera
        from sdk.CameraParams_header import MV_CC_DEVICE_INFO_LIST
        from sdk.CameraParams_const import MV_GIGE_DEVICE, MV_USB_DEVICE, MV_CAMERALINK_DEVICE

        print("SDK modülleri başarıyla yüklendi")

        # Kamera cihazlarını listele
        device_list = MV_CC_DEVICE_INFO_LIST()
        tlayerType = (MV_GIGE_DEVICE | MV_USB_DEVICE | MV_CAMERALINK_DEVICE)

        ret = MvCamera.MV_CC_EnumDevices(tlayerType, device_list)

        if ret == 0:
            print(f"Cihaz taraması başarılı: {device_list.nDeviceNum} cihaz bulundu")
            return device_list.nDeviceNum
        else:
            print(f"Cihaz taraması başarısız: Hata kodu {ret}")
            return 0

    except ImportError as e:
        print(f"SDK modülü yüklenemedi: {e}")
        print("Cözüm: SDK dosyalarının doğru yerde olduğundan emin olun")
        return -1
    except Exception as e:
        print(f"SDK testi başarısız: {e}")
        return -1

def test_camera_connection():
    """Kamera bağlantısını test et"""
    print("\nKamera Bağlantı Testi")
    print("-" * 30)

    try:
        from camera.fuscan_camera import get_camera_instance

        camera = get_camera_instance()
        print("Kamera instance oluşturuldu")

        # Cihazları listele
        devices = camera.list_devices()
        print(f"Bulunan cihaz sayısı: {len(devices)}")

        if len(devices) == 0:
            print("Hiç kamera cihazı bulunamadı!")
            print("\nOlası çözümler:")
            print("1. Kameranın bağlı ve açık olduğundan emin olun")
            print("2. USB sürücülerinin yüklü olduğunu kontrol edin")
            print("3. Kamera SDK DLL'lerinin doğru yerde olduğunu kontrol edin")
            print("4. Kameranın başka bir uygulama tarafından kullanılmadığını kontrol edin")
            return False

        # Cihaz detaylarını göster
        for i, (idx, dev) in enumerate(devices):
            print(f"   Cihaz {i+1}: Index {idx}")

        # İlk cihaza bağlanmayı dene
        print("\nİlk cihaza bağlanmaya çalışıyorum...")
        if camera.connect(0):
            print("Kamera bağlantısı başarılı!")

            # Temel bilgileri al
            try:
                info = camera.get_device_info()
                print(f"   Cihaz Bilgileri: {info}")
            except:
                print("   Cihaz bilgileri alınamadı")

            # Kamerayı kapat
            camera.disconnect()
            print("Kamera bağlantısı kapatıldı")
            return True
        else:
            print("Kamera bağlantısı başarısız!")
            return False

    except ImportError as e:
        print(f"Kamera modülü yüklenemedi: {e}")
        print("Cözüm: camera/fuscan_camera.py dosyasının mevcut olduğundan emin olun")
        return False
    except Exception as e:
        print(f"Kamera testi başarısız: {e}")
        return False

def run_diagnostics():
    """Sistem teşhisi"""
    print("\nSistem Teşhisi")
    print("-" * 30)

    # Python versiyonu
    print(f"Python Versiyonu: {sys.version}")

    # Çalışma dizini
    print(f"Çalışma Dizini: {current_dir}")

    # Sistem bilgisi
    import platform
    print(f"İşletim Sistemi: {platform.system()} {platform.release()}")

    # CPU bilgisi
    try:
        import psutil
        print(f"CPU: {psutil.cpu_count()} çekirdek")
        print(f"RAM: {psutil.virtual_memory().total / (1024**3):.1f} GB")
    except ImportError:
        print("Sistem bilgilerini almak için psutil yükleyin")

def main():
    """Ana test fonksiyonu"""
    print_header()

    # Bağımlılıkları kontrol et
    if not check_dependencies():
        print("\nTest başlatılamadı - eksik dosyalar var")
        return

    # SDK test
    device_count = test_sdk_dll()

    # Kamera test (sadece cihaz varsa)
    if device_count > 0:
        camera_ok = test_camera_connection()
    else:
        camera_ok = False
        print("\nKamera testi atlandı - hiç cihaz bulunamadı")

    # Teşhis
    run_diagnostics()

    # Sonuç
    print("\n" + "=" * 60)
    print("TEST SONUÇLARI")
    print("=" * 60)

    if device_count > 0 and camera_ok:
        print("TÜM TESTLER BAŞARILI!")
        print("FUSCAN Hikrobot kamera sistemi hazır!")
    elif device_count > 0:
        print("KISMİ BAŞARI - SDK çalışıyor ama kamera bağlantısı başarısız")
    else:
        print("TEST BAŞARISIZ - Sistem hazır değil")

    print("\nDestek için: FUSCAN Teknik Destek")
    print("=" * 60)

if __name__ == "__main__":
    main()
