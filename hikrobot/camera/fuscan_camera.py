"""FUSCAN Camera Controller

Adapted from sdk/grab_image_open_cv_fixed.py for Django integration.
Provides a synchronous controller for camera operations with SDK integration.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'sdk'))

import ctypes
import logging
from threading import Lock
from typing import List, Tuple, Optional

import numpy as np
import cv2

from MvCameraControl_class import MvCamera
from CameraParams_header import MV_CC_DEVICE_INFO_LIST, MV_CC_DEVICE_INFO, MV_FRAME_OUT_INFO_EX
from CameraParams_const import (
    MV_GIGE_DEVICE,
    MV_USB_DEVICE,
    MV_CAMERALINK_DEVICE,
)
from MvCameraControl_header import (
    PixelType_Gvsp_Mono8,
    PixelType_Gvsp_BayerRG8,
    PixelType_Gvsp_RGB8_Packed,
    PixelType_Gvsp_BGR8_Packed,
)

logger = logging.getLogger('FUSCAN_CAMERA')


def convert_pixel_format(numpy_array: np.ndarray, pixel_format: int, width: int, height: int) -> np.ndarray:
    """Convert raw buffer to OpenCV BGR image based on pixel format."""
    if pixel_format == PixelType_Gvsp_Mono8:
        img = numpy_array.reshape((height, width))
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif pixel_format == PixelType_Gvsp_BayerRG8:
        img = numpy_array.reshape((height, width))
        return cv2.cvtColor(img, cv2.COLOR_BAYER_RG2BGR)
    elif pixel_format == PixelType_Gvsp_RGB8_Packed:
        return cv2.cvtColor(numpy_array.reshape((height, width, 3)), cv2.COLOR_RGB2BGR)
    elif pixel_format == PixelType_Gvsp_BGR8_Packed:
        return numpy_array.reshape((height, width, 3))
    else:
        # Fallback: assume 3 channels
        return numpy_array.reshape((height, width, 3))


class FuscanCameraController:
    def __init__(self):
        self._lock = Lock()
        self.cam: Optional[MvCamera] = None
        self.device_info = None
        self.grabbing = False

    def list_devices(self) -> List[Tuple[int, MV_CC_DEVICE_INFO]]:
        """List available camera devices."""
        lst = MV_CC_DEVICE_INFO_LIST()
        tlayerType = (MV_GIGE_DEVICE | MV_USB_DEVICE | MV_CAMERALINK_DEVICE)
        ret = MvCamera.MV_CC_EnumDevices(tlayerType, lst)
        if ret != 0 or lst.nDeviceNum == 0:
            logger.debug('No devices enumerated')
            return []
        devices = []
        for i in range(lst.nDeviceNum):
            dev = ctypes.cast(lst.pDeviceInfo[i], ctypes.POINTER(MV_CC_DEVICE_INFO)).contents
            devices.append((i, dev))
        return devices

    def connect(self, device_index: int = 0) -> bool:
        """Connect to a camera device."""
        with self._lock:
            # Önce mevcut bağlantıyı temizle
            if self.cam:
                logger.info('Cleaning up existing camera connection...')
                try:
                    if self.grabbing:
                        self.cam.MV_CC_StopGrabbing()
                    self.cam.MV_CC_CloseDevice()
                    self.cam.MV_CC_DestroyHandle()
                except Exception as e:
                    logger.warning(f'Cleanup warning: {e}')
                finally:
                    self.cam = None
                    self.device_info = None
                    self.grabbing = False
            
            device_list = MV_CC_DEVICE_INFO_LIST()
            tlayerType = (MV_GIGE_DEVICE | MV_USB_DEVICE | MV_CAMERALINK_DEVICE)
            ret = MvCamera.MV_CC_EnumDevices(tlayerType, device_list)
            if ret != 0 or device_list.nDeviceNum == 0:
                logger.error(f'No camera devices found. EnumDevices returned: {ret}')
                return False
            if device_index >= device_list.nDeviceNum:
                logger.error(f'Device index {device_index} out of range (max: {device_list.nDeviceNum-1})')
                return False

            st = ctypes.cast(device_list.pDeviceInfo[device_index], ctypes.POINTER(MV_CC_DEVICE_INFO)).contents
            cam = MvCamera()
            
            # Handle oluştur
            r = cam.MV_CC_CreateHandle(st)
            self._last_connect_create_handle_ret = r
            if r != 0:
                logger.error(f'MV_CC_CreateHandle failed: {r}')
                return False
            
            # Cihazı aç
            r = cam.MV_CC_OpenDevice()
            self._last_connect_open_device_ret = r
            if r != 0:
                logger.error(f'MV_CC_OpenDevice failed: {r}')
                
                # Hata koduna göre açıklama
                if r == 2147484163:  # MV_E_ACCESS_DENIED
                    logger.error('ACCESS DENIED: Kamera başka uygulama tarafından kullanılıyor veya izin sorunu')
                elif r == 2147484164:  # MV_E_HANDLE
                    logger.error('HANDLE ERROR: Geçersiz handle')
                elif r == 2147484165:  # MV_E_SUPPORT
                    logger.error('NOT SUPPORTED: Bu özellik desteklenmiyor')
                else:
                    logger.error(f'UNKNOWN ERROR: Bilinmeyen hata kodu: {r}')
                
                try:
                    cam.MV_CC_DestroyHandle()
                except Exception:
                    pass
                return False
            
            self.cam = cam
            self.device_info = st
            
            # Kamera parametrelerini optimize et - Trigger OFF
            try:
                # 1. Trigger mode'u OFF yap (continuous capture)
                logger.info('Setting trigger mode OFF (continuous mode)...')
                ret = cam.MV_CC_SetEnumValue("TriggerMode", 0)  # OFF
                if ret == 0:
                    logger.info('Trigger mode disabled (OFF)')
                    
                    # Trigger mode'un gerçekten OFF olduğunu doğrula
                    value = ctypes.c_uint()
                    ret_check = cam.MV_CC_GetEnumValue("TriggerMode", value)
                    if ret_check == 0:
                        logger.info(f'Trigger mode verification: {value.value} (0=OFF)')
                    else:
                        logger.warning(f'Could not verify trigger mode: 0x{ret_check:X}')
                else:
                    logger.warning(f'Failed to disable trigger mode: 0x{ret:X}')
                
                # 2. Acquisition mode'u continuous yap
                ret = cam.MV_CC_SetEnumValue("AcquisitionMode", 2)  # Continuous
                if ret == 0:
                    logger.info('Acquisition mode set to continuous')
                else:
                    logger.warning(f'Failed to set acquisition mode: 0x{ret:X}')
                
                # 3. Optimal parametreler (continuous mode için)
                logger.info('Setting optimal parameters for continuous mode...')
                
                # Frame rate - orta seviye
                ret = cam.MV_CC_SetFloatValue("AcquisitionFrameRate", 5.0)  # 5 FPS
                if ret == 0:
                    logger.info('Frame rate set to 5 FPS')
                else:
                    logger.warning(f'Failed to set frame rate: 0x{ret:X}')
                
                # Exposure - kısa tut
                ret = cam.MV_CC_SetFloatValue("ExposureTime", 50000.0)  # 50ms
                if ret == 0:
                    logger.info('Exposure time set to 50ms')
                elif ret != 0x80000106:  # Sadece 0x80000106 dışındaki hataları göster
                    logger.warning(f'Failed to set exposure time: 0x{ret:X}')
                
            except Exception as e:
                logger.warning(f'Could not optimize camera parameters: {e}')
            
            logger.info('Camera connected successfully')
            return True

    def start_grabbing(self) -> bool:
        """Start grabbing frames."""
        with self._lock:
            if not self.cam:
                logger.error('start_grabbing: no camera connected')
                return False
            
            # Kamera durumunu kontrol et
            try:
                # Önce grabbing durumunu kontrol et
                if self.grabbing:
                    logger.info('Camera is already grabbing, stopping first...')
                    self.cam.MV_CC_StopGrabbing()
                    self.grabbing = False
                
                # Acquisition başlat (kameranın frame üretmesi için)
                ret = self.cam.MV_CC_SetCommandValue("AcquisitionStart")
                if ret == 0:
                    logger.info('Acquisition started successfully')
                elif ret != 0x80000106:  # Sadece 0x80000106 dışındaki hataları göster
                    logger.warning(f'AcquisitionStart failed: 0x{ret:X}')
                
                # Start grabbing
                r = self.cam.MV_CC_StartGrabbing()
                self._last_start_grabbing_ret = r
                
                if r != 0:
                    # Detaylı hata mesajları
                    if r == 0x80000001:
                        logger.error(f'MV_CC_StartGrabbing failed: INVALID_HANDLE (0x{r:X}) - Geçersiz handle')
                    elif r == 0x80000002:
                        logger.error(f'MV_CC_StartGrabbing failed: INVALID_PARAMETER (0x{r:X}) - Geçersiz parametre')
                    elif r == 0x80000003:
                        logger.error(f'MV_CC_StartGrabbing failed: ACCESS_DENIED (0x{r:X}) - Erişim reddedildi')
                    elif r == 0x80000004:
                        logger.error(f'MV_CC_StartGrabbing failed: HARDWARE_NOT_READY (0x{r:X}) - Donanım hazır değil')
                    elif r == 0x80000005:
                        logger.error(f'MV_CC_StartGrabbing failed: ALREADY_STARTED (0x{r:X}) - Zaten başlatılmış')
                    else:
                        logger.error(f'MV_CC_StartGrabbing failed: Unknown error (0x{r:X})')
                    return False
                
                self.grabbing = True
                logger.info('Started grabbing frames successfully')
                return True
                
            except Exception as e:
                logger.error(f'Exception in start_grabbing: {e}')
                return False

    def stop_grabbing(self) -> None:
        """Stop grabbing frames."""
        with self._lock:
            if not self.cam:
                return
            try:
                self.cam.MV_CC_StopGrabbing()
                logger.info('Stopped grabbing frames')
                
                # Acquisition'ı da durdur
                ret = self.cam.MV_CC_SetCommandValue("AcquisitionStop")
                if ret == 0:
                    logger.info('Acquisition stopped successfully')
                else:
                    logger.warning(f'AcquisitionStop failed: 0x{ret:X}')
                    
            except Exception:
                logger.exception('StopGrabbing error')
            self.grabbing = False

    def get_frame_with_trigger(self, timeout_ms: int = 2000) -> Optional[np.ndarray]:
        """Get frame using software trigger (MVS Viewer style)."""
        with self._lock:
            if not self.cam or not self.grabbing:
                logger.debug('get_frame_with_trigger: camera not ready or not grabbing')
                return None
            
            try:
                # Check if we're in continuous mode - if so, skip trigger
                trigger_mode = ctypes.c_uint()
                ret = self.cam.MV_CC_GetEnumValue("TriggerMode", trigger_mode)
                if ret == 0 and trigger_mode.value == 0:  # OFF = continuous mode
                    logger.debug('Camera in continuous mode, skipping software trigger')
                    return None
                
                # Software trigger gönder
                ret = self.cam.MV_CC_SetCommandValue("TriggerSoftware")
                if ret != 0:
                    logger.debug(f'Software trigger failed: 0x{ret:X} (this is normal in continuous mode)')
                    return None
                
                logger.debug('Software trigger sent')
                
                # Frame al
                buf_len = 10 * 1024 * 1024  # 10 MB
                data_buf = (ctypes.c_ubyte * buf_len)()
                st = MV_FRAME_OUT_INFO_EX()
                
                ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, timeout_ms)
                
                if ret == 0:
                    if st.nFrameLen <= 0:
                        logger.warning('Trigger frame: Frame length is zero')
                        return None
                    
                    logger.info(f'Trigger frame: len={st.nFrameLen}, w={st.nWidth}, h={st.nHeight}, format=0x{st.enPixelType:X}')
                    arr = np.frombuffer(data_buf, dtype=np.uint8, count=st.nFrameLen)
                    img = convert_pixel_format(arr, st.enPixelType, st.nWidth, st.nHeight)
                    return img
                else:
                    logger.debug(f'Trigger frame failed: 0x{ret:X}')
                    return None
                    
            except Exception as e:
                logger.error(f'Trigger frame exception: {e}')
                return None

    def get_frame_mvs_style(self, timeout_ms: int = 1000) -> Optional[np.ndarray]:
        """Get frame using MVS Viewer style - simple and direct."""
        with self._lock:
            if not self.cam or not self.grabbing:
                logger.debug('get_frame_mvs_style: camera not ready or not grabbing')
                return None
            
            # MVS Viewer tarzı basit frame alma
            try:
                # Küçük buffer ile başla (MVS Viewer optimize eder)
                buf_len = 10 * 1024 * 1024  # 10 MB
                data_buf = (ctypes.c_ubyte * buf_len)()
                st = MV_FRAME_OUT_INFO_EX()
                
                logger.debug(f'MVS style frame request, timeout: {timeout_ms}ms')
                ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, timeout_ms)
                
                if ret == 0:
                    if st.nFrameLen <= 0:
                        logger.warning('MVS style: Frame length is zero')
                        return None
                    
                    logger.debug(f'MVS style frame: len={st.nFrameLen}, w={st.nWidth}, h={st.nHeight}, format=0x{st.enPixelType:X}')
                    arr = np.frombuffer(data_buf, dtype=np.uint8, count=st.nFrameLen)
                    img = convert_pixel_format(arr, st.enPixelType, st.nWidth, st.nHeight)
                    return img
                else:
                    logger.debug(f'MVS style frame failed: 0x{ret:X}')
                    return None
                    
            except Exception as e:
                logger.error(f'MVS style frame exception: {e}')
                return None

    def get_frame(self, timeout_ms: int = 5000) -> Optional[np.ndarray]:
        """Get a single frame."""
        with self._lock:
            if not self.cam or not self.grabbing:
                logger.debug('get_frame: camera not ready or not grabbing')
                return None
            
            # Use a large buffer (32MB) to accommodate high-resolution raw frames.
            buf_len = 32 * 1024 * 1024  # 32 MB
            data_buf = (ctypes.c_ubyte * buf_len)()
            st = MV_FRAME_OUT_INFO_EX()
            
            # İlk deneme - normal timeout ile
            ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, timeout_ms)
            self._last_get_frame_ret = ret
            
            if ret != 0:
                # Detaylı hata mesajları
                if ret == 0x80000007:
                    logger.warning(f'GetOneFrameTimeout: TIMEOUT (0x{ret:X}) - Frame alma zaman aşımı, tekrar deneniyor...')
                elif ret == 0x80000001:
                    logger.error(f'GetOneFrameTimeout: INVALID_HANDLE (0x{ret:X}) - Geçersiz handle')
                    return None
                elif ret == 0x80000003:
                    logger.error(f'GetOneFrameTimeout: ACCESS_DENIED (0x{ret:X}) - Erişim reddedildi')
                    return None
                elif ret == 0x80000004:
                    logger.error(f'GetOneFrameTimeout: HARDWARE_NOT_READY (0x{ret:X}) - Donanım hazır değil')
                    return None
                elif ret == 0x80000008:
                    logger.warning(f'GetOneFrameTimeout: NO_DATA (0x{ret:X}) - Veri yok, tekrar deneniyor...')
                else:
                    logger.warning(f'GetOneFrameTimeout returned 0x{ret:X}, tekrar deneniyor...')
                
                # Sadece timeout veya no data durumunda retry yap
                if ret in [0x80000007, 0x80000008]:  # TIMEOUT veya NO_DATA
                    logger.info('İkinci deneme yapılıyor...')
                    ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, timeout_ms * 2)
                    self._last_get_frame_ret = ret
                    if ret != 0:
                        logger.error(f'GetOneFrameTimeout ikinci deneme başarısız: 0x{ret:X}')
                        return None
                else:
                    return None
            
            try:
                if st.nFrameLen <= 0:
                    logger.warning('Frame length is zero or negative')
                    return None
                    
                logger.info(f'Frame alındı: len={st.nFrameLen}, w={st.nWidth}, h={st.nHeight}, pixel_format=0x{st.enPixelType:X}')
                arr = np.frombuffer(data_buf, dtype=np.uint8, count=st.nFrameLen)
                img = convert_pixel_format(arr, st.enPixelType, st.nWidth, st.nHeight)
                logger.debug(f'Captured frame: {img.shape}, pixel format: 0x{st.enPixelType:X}')
                return img
            except Exception as e:
                logger.exception(f'Failed to convert frame: {e}')
                return None

    def disconnect(self) -> None:
        """Disconnect from the camera."""
        with self._lock:
            if not self.cam:
                return
            try:
                try:
                    self.cam.MV_CC_StopGrabbing()
                except Exception:
                    pass
                try:
                    self.cam.MV_CC_CloseDevice()
                except Exception:
                    pass
                try:
                    self.cam.MV_CC_DestroyHandle()
                except Exception:
                    pass
                logger.info('Camera disconnected')
            finally:
                self.cam = None
                self.device_info = None
                self.grabbing = False

    def get_camera_parameters(self) -> dict:
        """Get current camera parameters for debugging."""
        if not self.cam:
            return {}
        
        params = {}
        try:
            # Temel parametreleri al
            param_names = [
                "TriggerMode", "AcquisitionMode", "PixelFormat", 
                "Width", "Height", "AcquisitionFrameRate", 
                "ExposureTime", "Gain", "TriggerSource"
            ]
            
            for param in param_names:
                try:
                    # Enum value al
                    value = ctypes.c_uint()
                    ret = self.cam.MV_CC_GetEnumValue(param, value)
                    if ret == 0:
                        params[param] = f"0x{value.value:X} ({value.value})"
                    else:
                        # Float value dene
                        float_value = ctypes.c_float()
                        ret = self.cam.MV_CC_GetFloatValue(param, float_value)
                        if ret == 0:
                            params[param] = float(float_value.value)
                        else:
                            params[param] = f"Error: 0x{ret:X}"
                except Exception as e:
                    params[param] = f"Exception: {e}"
            
            logger.info(f"Current camera parameters: {params}")
            return params
            
        except Exception as e:
            logger.error(f"Failed to get camera parameters: {e}")
            return {}

    def test_frame_acquisition(self) -> bool:
        """Test frame acquisition with various methods."""
        if not self.cam or not self.grabbing:
            logger.error('Camera not ready for frame test')
            return False
        
        logger.info('Testing frame acquisition methods...')
        
        # Method 0: MVS Viewer benzeri - önce parametreleri kontrol et
        try:
            logger.info('Current camera parameters:')
            params = self.get_camera_parameters()
            for key, value in params.items():
                logger.info(f'  {key}: {value}')
        except Exception as e:
            logger.error(f'Parameter check failed: {e}')
        
        # Method 1: MVS Viewer tarzı - minimal ayarlarla
        try:
            logger.info('Trying MVS Viewer style...')
            
            # Basit ayarlar - MVS Viewer gibi
            self.cam.MV_CC_SetEnumValue("TriggerMode", 0)  # OFF
            self.cam.MV_CC_SetEnumValue("AcquisitionMode", 2)  # Continuous
            
            # Frame al
            buf_len = 32 * 1024 * 1024
            data_buf = (ctypes.c_ubyte * buf_len)()
            st = MV_FRAME_OUT_INFO_EX()
            
            # Çok kısa timeout ile dene (MVS Viewer hızlı frame alır)
            ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, 500)  # 500ms
            if ret == 0:
                logger.info(f'MVS Style SUCCESS: Frame received, len={st.nFrameLen}, w={st.nWidth}, h={st.nHeight}')
                return True
            else:
                logger.warning(f'MVS Style FAILED: 0x{ret:X}')
        except Exception as e:
            logger.error(f'MVS Style EXCEPTION: {e}')

        # Method 1: Normal GetOneFrame
        try:
            buf_len = 32 * 1024 * 1024
            data_buf = (ctypes.c_ubyte * buf_len)()
            st = MV_FRAME_OUT_INFO_EX()
            
            ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, 10000)  # 10s timeout
            if ret == 0:
                logger.info(f'Method 1 SUCCESS: Frame received, len={st.nFrameLen}, w={st.nWidth}, h={st.nHeight}')
                return True
            else:
                logger.warning(f'Method 1 FAILED: 0x{ret:X}')
        except Exception as e:
            logger.error(f'Method 1 EXCEPTION: {e}')
        
        # Method 2: Software trigger
        try:
            logger.info('Trying software trigger method...')
            # Enable trigger mode
            ret = self.cam.MV_CC_SetEnumValue("TriggerMode", 1)  # ON
            if ret == 0:
                ret = self.cam.MV_CC_SetEnumValue("TriggerSource", 7)  # Software
                if ret == 0:
                    # Send software trigger
                    ret = self.cam.MV_CC_SetCommandValue("TriggerSoftware")
                    if ret == 0:
                        logger.info('Software trigger sent')
                        # Try to get frame
                        ret = self.cam.MV_CC_GetOneFrameTimeout(data_buf, buf_len, st, 5000)
                        if ret == 0:
                            logger.info(f'Method 2 SUCCESS: Software trigger frame received')
                            # Disable trigger mode again
                            self.cam.MV_CC_SetEnumValue("TriggerMode", 0)
                            return True
                        else:
                            logger.warning(f'Method 2: No frame after trigger: 0x{ret:X}')
                    
                # Disable trigger mode
                self.cam.MV_CC_SetEnumValue("TriggerMode", 0)
                
        except Exception as e:
            logger.error(f'Method 2 EXCEPTION: {e}')
            
        return False

    def get_device_info(self):
        """Get camera device information."""
        if not self.cam:
            return {
                'ModelName': 'Kamera Bağlı Değil',
                'SerialNumber': 'N/A',
                'DeviceVersion': 'N/A',
                'ManufacturerName': 'N/A'
            }

        try:
            info = {}

            # SDK üzerinden doğrudan string değerleri al
            # Model adı
            model_param = ctypes.c_char_p(b' ' * 256)
            ret = self.cam.MV_CC_GetStringValue("DeviceModelName", model_param)
            if ret == 0:
                model_name = model_param.value.decode('utf-8').strip('\x00').strip()
                info['ModelName'] = model_name if model_name else 'HikRobot Kamera'
            else:
                info['ModelName'] = 'HikRobot Kamera'

            # Seri numarası
            serial_param = ctypes.c_char_p(b' ' * 256)
            ret = self.cam.MV_CC_GetStringValue("DeviceSerialNumber", serial_param)
            if ret == 0:
                serial = serial_param.value.decode('utf-8').strip('\x00').strip()
                info['SerialNumber'] = serial if serial else 'Bilinmiyor'
            else:
                info['SerialNumber'] = 'Bilinmiyor'

            # Üretici adı
            manufacturer_param = ctypes.c_char_p(b' ' * 256)
            ret = self.cam.MV_CC_GetStringValue("DeviceManufacturerName", manufacturer_param)
            if ret == 0:
                manufacturer = manufacturer_param.value.decode('utf-8').strip('\x00').strip()
                info['ManufacturerName'] = manufacturer if manufacturer else 'HikRobot'
            else:
                info['ManufacturerName'] = 'HikRobot'

            # Cihaz versiyonu
            version_param = ctypes.c_char_p(b' ' * 256)
            ret = self.cam.MV_CC_GetStringValue("DeviceVersion", version_param)
            if ret == 0:
                version = version_param.value.decode('utf-8').strip('\x00').strip()
                info['DeviceVersion'] = version if version else 'Bilinmiyor'
            else:
                info['DeviceVersion'] = 'Bilinmiyor'

            # Eğer hala temel bilgiler alınamamışsa struct'tan dene
            if info.get('ModelName') == 'HikRobot Kamera' and self.device_info:
                if hasattr(self.device_info, 'SpecialInfo'):
                    if hasattr(self.device_info.SpecialInfo, 'stGigEInfo'):
                        gige_info = self.device_info.SpecialInfo.stGigEInfo
                        if hasattr(gige_info, 'chModelName'):
                            model_name = ctypes.string_at(gige_info.chModelName).decode('utf-8').strip('\x00')
                            if model_name:
                                info['ModelName'] = model_name

            return info

        except Exception as e:
            logger.error(f"Device info alma hatası: {e}")
            return {
                'ModelName': 'Bilgi Alınamadı',
                'SerialNumber': 'Hata',
                'DeviceVersion': 'Hata',
                'ManufacturerName': 'Hata'
            }

    def get_resolution(self) -> tuple:
        """Get camera resolution (width, height)."""
        if not self.cam:
            return (640, 480)  # Varsayılan
        
        try:
            # Width parametresi al
            width_param = ctypes.c_uint32()
            ret = self.cam.MV_CC_GetIntValue("Width", width_param)
            width = width_param.value if ret == 0 else 640
            
            # Height parametresi al
            height_param = ctypes.c_uint32()
            ret = self.cam.MV_CC_GetIntValue("Height", height_param)
            height = height_param.value if ret == 0 else 480
            
            return (width, height)
            
        except Exception as e:
            logger.error(f"Resolution alma hatası: {e}")
            return (640, 480)


# Global controller instance
controller = FuscanCameraController()


def get_camera_instance():
    """Return the global camera controller instance."""
    return controller

def reset_camera_instance():
    """Reset the global camera instance (force disconnect)."""
    global controller
    try:
        if controller.cam:
            controller.disconnect()
        controller = FuscanCameraController()
        logger.info('Camera instance reset successfully')
        return True
    except Exception as e:
        logger.error(f'Camera instance reset failed: {e}')
        return False


# Compatibility methods for existing code
@property
def is_connected(self):
    """Check if camera is connected."""
    return self.cam is not None

FuscanCameraController.is_connected = is_connected


def capture_frame(self):
    """Capture a frame (compatibility method)."""
    return self.get_frame()

FuscanCameraController.capture_frame = capture_frame


# Alias for backward compatibility
FuscanCamera = FuscanCameraController


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    c = FuscanCameraController()
    devices = c.list_devices()
    print(f'Found {len(devices)} device(s)')

    if devices:
        print('Connecting to device 0...')
        ok = c.connect(0)
        print(f'Connect result: {ok}')

        if ok:
            print('Starting grabbing...')
            started = c.start_grabbing()
            print(f'Start grabbing result: {started}')

            if started:
                print('Getting frame...')
                frame = c.get_frame(2000)
                if frame is not None:
                    print(f'Frame captured: {frame.shape}')
                    # Save frame for testing
                    cv2.imwrite('test_frame.jpg', frame)
                    print('Frame saved as test_frame.jpg')
                else:
                    print('No frame captured')

            c.disconnect()
            print('Disconnected')
    else:
        print('No camera devices found')
