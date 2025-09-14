"""
Django views for Hikrobot camera integration
"""
import base64
from io import BytesIO
from django.http import JsonResponse, StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.conf import settings
import json
import logging
import os
import sys
from camera.fuscan_camera import get_camera_instance

logger = logging.getLogger(__name__)
camera = get_camera_instance()

# Vision Analyzer import
try:
    modeller_path = os.path.join(os.path.dirname(settings.BASE_DIR), 'modeller')
    sys.path.append(modeller_path)
    from vision_analyzer import get_vision_analyzer
    vision_analyzer = get_vision_analyzer()
    logger.info("Vision Analyzer yüklendi")
except ImportError as e:
    logger.warning(f"Vision Analyzer yüklenemedi: {e}")
    vision_analyzer = None
except Exception as e:
    logger.warning(f"Vision Analyzer başlatma hatası (CUDA?): {e}")
    vision_analyzer = None


def get_client_ip(request):
    """Safe client IP extraction. Honors X-Forwarded-For if present."""
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        # X-Forwarded-For may contain a comma-separated list; the left-most is the original client
        client_ip = xff.split(',')[0].strip()
    else:
        client_ip = request.META.get('REMOTE_ADDR') or 'unknown'
    return client_ip


def ip_allowed(client_ip):
    """If settings.CAMERA_IP_WHITELIST is set, check membership.
    Accepts list/tuple or comma-separated string. If not set, allow all.
    """
    whitelist = getattr(settings, 'CAMERA_IP_WHITELIST', None)
    if not whitelist:
        return True
    if isinstance(whitelist, (list, tuple, set)):
        allowed = set(whitelist)
    else:
        # allow comma-separated string in settings
        allowed = set([s.strip() for s in str(whitelist).split(',') if s.strip()])
    return client_ip in allowed

@login_required
@csrf_exempt
def camera_frame_base64(request):
    """Anlık frame'i base64 olarak döndür"""
    try:
        client_ip = get_client_ip(request)
        logger.info(f"camera_frame_base64 request from: {client_ip}")
        if not ip_allowed(client_ip):
            logger.warning(f"camera_frame_base64: access denied for {client_ip}")
            return JsonResponse({'success': False, 'error': 'IP not allowed'}, status=403)
        # Check if camera is connected
        if not camera.cam:
            # Try to connect if not connected
            devices = camera.list_devices()
            if devices:
                camera.connect(0)
                camera.start_grabbing()
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Kamera bulunamadı'
                })

        # Get frame
        frame = camera.get_frame(1000)

        # If frame is None, return error
        if frame is None:
            return JsonResponse({'success': False, 'error': 'Frame yakalanamadı'})

        # OpenCV ile JPEG'e çevir
        import cv2
        ret, buf = cv2.imencode('.jpg', frame)
        if not ret:
            return JsonResponse({'success': False, 'error': 'Frame encode hatası'})
        b64 = base64.b64encode(buf.tobytes()).decode('utf-8')
        return JsonResponse({'success': True, 'frame_base64': b64})
    except Exception as e:
        logger.error(f"Base64 frame hatası: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


@csrf_exempt
def camera_fuscan_frame(request):
    """Debug-only: return base64 frame without requiring login (use for local testing only)."""
    try:
        # Use same logic as camera_frame_base64 but skip login check
        client_ip = get_client_ip(request)
        logger.info(f"camera_fuscan_frame request from: {client_ip}")
        if not ip_allowed(client_ip):
            logger.warning(f"camera_fuscan_frame: access denied for {client_ip}")
            return JsonResponse({'success': False, 'error': 'IP not allowed'}, status=403)

        # TEST MODE: Return mock frame if camera not available
        if not hasattr(camera, 'is_connected') or not camera.is_connected:
            logger.info("TEST MODE: Returning mock frame since camera not connected")
            # Create a simple colored test image
            import cv2
            import numpy as np
            test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            test_frame[:] = (0, 255, 0)  # Green background
            cv2.putText(test_frame, "TEST FRAME", (200, 240), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
            cv2.putText(test_frame, f"Time: {__import__('datetime').datetime.now().strftime('%H:%M:%S')}", (150, 300), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

            ret, buf = cv2.imencode('.jpg', test_frame)
            if ret:
                b64 = base64.b64encode(buf.tobytes()).decode('utf-8')
                return JsonResponse({'success': True, 'frame_base64': b64, 'test_mode': True})

        logger.info(f"Camera cam attribute: {camera.cam}")
        logger.info(f"Camera is_connected: {camera.is_connected}")

        if not camera.is_connected:
            logger.info("Camera not connected, trying to connect...")
            devices = camera.list_devices()
            logger.info(f"Found {len(devices)} devices")
            if devices:
                camera.connect(0)
                camera.start_grabbing()
                logger.info("Camera connected and grabbing started")
            else:
                return JsonResponse({'success': False, 'error': 'Kamera bulunamadı'})

        frame = camera.get_frame(1000)
        logger.info(f"Frame captured: {frame is not None}")

        if frame is None:
            return JsonResponse({'success': False, 'error': 'Frame yakalanamadı'})

        import cv2
        ret, buf = cv2.imencode('.jpg', frame)
        if not ret:
            return JsonResponse({'success': False, 'error': 'Frame encode hatası'})
        b64 = base64.b64encode(buf.tobytes()).decode('utf-8')
        return JsonResponse({'success': True, 'frame_base64': b64})
    except Exception as e:
        logger.error(f"Debug base64 frame hatası: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


@csrf_exempt
def camera_fuscan_jpeg(request):
    """Debug-only: return a raw JPEG image (binary) for mobile-friendly <img> loads."""
    try:
        client_ip = get_client_ip(request)
        origin = request.META.get('HTTP_ORIGIN')
        ua = request.META.get('HTTP_USER_AGENT', '')
        logger.info(f"JPEG request from {client_ip} origin={origin} ua={ua}")

        if not ip_allowed(client_ip):
            logger.warning(f"camera_fuscan_jpeg: access denied for {client_ip}")
            return JsonResponse({'success': False, 'error': 'IP not allowed'}, status=403)

        if not camera.is_connected:
            devices = camera.list_devices()
            if devices:
                camera.connect(0)
                camera.start_grabbing()
            else:
                logger.warning('camera_fuscan_jpeg: no devices')
                return JsonResponse({'success': False, 'error': 'Kamera bulunamadı'})

        frame = camera.get_frame(1000)
        if frame is None:
            logger.warning('camera_fuscan_jpeg: frame is None - returning placeholder image for debugging')
            # Return a small generated JPEG placeholder so mobile/browser path can be tested
            try:
                from PIL import Image, ImageDraw, ImageFont
                img = Image.new('RGB', (640, 360), color=(50, 50, 50))
                draw = ImageDraw.Draw(img)
                text = f"NO FRAME\n{client_ip}"
                try:
                    font = ImageFont.load_default()
                except Exception:
                    font = None
                draw.multiline_text((10, 10), text, fill=(220, 220, 220), font=font)
                buf = BytesIO()
                img.save(buf, format='JPEG')
                data = buf.getvalue()
                resp = StreamingHttpResponse(data, content_type='image/jpeg')
                resp['Content-Length'] = str(len(data))
                resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                resp['Pragma'] = 'no-cache'
                resp['Expires'] = '0'
                # Let middleware handle Access-Control-Allow-Origin; still set for safety
                if origin:
                    resp['Access-Control-Allow-Origin'] = origin
                else:
                    resp['Access-Control-Allow-Origin'] = '*'
                logger.info(f"camera_fuscan_jpeg: served placeholder {len(data)} bytes to {client_ip}")
                return resp
            except Exception:
                # Fallback tiny GIF
                data = b'GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xFF\xFF\xFF!,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
                resp = StreamingHttpResponse(data, content_type='image/gif')
                resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
                resp['Pragma'] = 'no-cache'
                resp['Expires'] = '0'
                if origin:
                    resp['Access-Control-Allow-Origin'] = origin
                else:
                    resp['Access-Control-Allow-Origin'] = '*'
                logger.info(f"camera_fuscan_jpeg: served placeholder gif to {client_ip}")
                return resp

        import cv2
        ret, buf = cv2.imencode('.jpg', frame)
        if not ret:
            logger.error('camera_fuscan_jpeg: encode failed')
            return JsonResponse({'success': False, 'error': 'Frame encode hatası'})

        data = buf.tobytes()
        resp = StreamingHttpResponse(data, content_type='image/jpeg')
        resp['Content-Length'] = str(len(data))
        # Avoid caching during development and allow cross-origin for testing mobile
        resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        resp['Pragma'] = 'no-cache'
        resp['Expires'] = '0'
        resp['Access-Control-Allow-Origin'] = '*'

        logger.info(f"camera_fuscan_jpeg: served {len(data)} bytes to {client_ip}")
        return resp
    except Exception as e:
        logger.exception(f"Debug JPEG frame hatası: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


def camera_test_jpeg(request):
    """Return a small generated JPEG to test network/browser reachability (no camera required)."""
    try:
        client_ip = get_client_ip(request)
        logger.info(f"camera_test_jpeg request from {client_ip}")

        # Generate a simple image with PIL to avoid camera dependency
        try:
            from PIL import Image, ImageDraw, ImageFont
        except Exception:
            # Pillow might not be installed; return small 1x1 gif as fallback
            data = b'GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xFF\xFF\xFF!,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
            resp = StreamingHttpResponse(data, content_type='image/gif')
            resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            resp['Pragma'] = 'no-cache'
            resp['Expires'] = '0'
            return resp

        img = Image.new('RGB', (640, 360), color=(30, 30, 30))
        draw = ImageDraw.Draw(img)
        text = f"Test image\n{client_ip}\n{__import__('datetime').datetime.now().isoformat()}"
        try:
            font = ImageFont.load_default()
        except Exception:
            font = None
        draw.multiline_text((10, 10), text, fill=(220, 220, 220), font=font)

        buf = BytesIO()
        img.save(buf, format='JPEG')
        data = buf.getvalue()

        resp = StreamingHttpResponse(data, content_type='image/jpeg')
        resp['Content-Length'] = str(len(data))
        resp['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        resp['Pragma'] = 'no-cache'
        resp['Expires'] = '0'
        resp['Access-Control-Allow-Origin'] = '*'
        logger.info(f"camera_test_jpeg: served {len(data)} bytes to {client_ip}")
        return resp
    except Exception as e:
        logger.exception(f"camera_test_jpeg error: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


@csrf_exempt
def camera_diagnose(request):
    """Kısa diagnostic endpoint: cihazları listele, bağlanmayı dene, grabbing başlat ve sonuçları döndür."""
    client_ip = get_client_ip(request)
    logger.info(f"camera_diagnose request from {client_ip}")
    result = {
        'success': False,
        'client_ip': client_ip,
        'devices_found': 0,
        'device_list': [],
        'connected': False,
        'grabbing': False,
        'last_frame_captured': False,
        'errors': [],
        'sdk_return_codes': {}
    }
    try:
        # Listele
        try:
            devices = camera.list_devices()
            result['devices_found'] = len(devices)
            # device entries may be complex; include index and a brief repr
            for idx, dev in devices:
                try:
                    dev_repr = str(dev)[:200]
                except Exception:
                    dev_repr = f'device_{idx}'
                result['device_list'].append({'index': idx, 'repr': dev_repr})
        except Exception as e:
            logger.exception('Device enumeration failed')
            result['errors'].append(f'enumeration: {str(e)}')

        # Eğer cihaz yoksa erken dön
        if result['devices_found'] == 0:
            result['success'] = True
            return JsonResponse(result)

        # Deneme: bağlan
        try:
            ok = camera.connect(0)
            result['connected'] = bool(ok)
            # Try to get the return codes from the camera controller
            if hasattr(camera, '_last_connect_create_handle_ret'):
                result['sdk_return_codes']['create_handle'] = camera._last_connect_create_handle_ret
            if hasattr(camera, '_last_connect_open_device_ret'):
                result['sdk_return_codes']['open_device'] = camera._last_connect_open_device_ret
        except Exception as e:
            logger.exception('camera.connect hata')
            result['errors'].append(f'connect: {str(e)}')

        # Deneme: grabbing
        try:
            if result['connected']:
                started = camera.start_grabbing()
                result['grabbing'] = bool(started)
                if hasattr(camera, '_last_start_grabbing_ret'):
                    result['sdk_return_codes']['start_grabbing'] = camera._last_start_grabbing_ret
        except Exception as e:
            logger.exception('start_grabbing hata')
            result['errors'].append(f'start_grabbing: {str(e)}')

        # Deneme: frame al
        try:
            if result['grabbing']:
                frame = camera.get_frame(2000)
                result['last_frame_captured'] = frame is not None
                if hasattr(camera, '_last_get_frame_ret'):
                    result['sdk_return_codes']['get_frame'] = camera._last_get_frame_ret
        except Exception as e:
            logger.exception('get_frame hata')
            result['errors'].append(f'get_frame: {str(e)}')

        result['success'] = True
        return JsonResponse(result)
    except Exception as e:
        logger.exception('camera_diagnose genel hata')
        result['errors'].append(str(e))
        return JsonResponse(result, status=500)

@login_required
@csrf_exempt
def camera_status(request):
    """Kamera durumu JSON API"""
    try:
        status = camera.get_status()
        return JsonResponse({
            'success': True,
            'data': status
        })
    except Exception as e:
        logger.error(f"Kamera durum hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
@csrf_exempt
def camera_connect(request):
    """Kameraya bağlan"""
    try:
        if not camera.is_initialized:
            camera.initialize()
        
        if not camera.is_connected:
            camera.connect()
        
        return JsonResponse({
            'success': True,
            'message': 'Hikrobot kamera bağlandı',
            'camera_handle': camera.camera_handle
        })
    except Exception as e:
        logger.error(f"Kamera bağlantı hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
@csrf_exempt
def camera_start_stream(request):
    """Video akışını başlat"""
    try:
        if not camera.is_connected:
            return JsonResponse({
                'success': False,
                'error': 'Kamera bağlı değil'
            })
        
        def frame_callback(frame_data):
            # Frame callback - WebSocket'e gönderilecek
            pass
        
        camera.start_stream(frame_callback)
        
        return JsonResponse({
            'success': True,
            'message': 'Video akışı başlatıldı'
        })
    except Exception as e:
        logger.error(f"Stream başlatma hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
@csrf_exempt
def camera_capture(request):
    """Fotoğraf çek"""
    try:
        if not camera.is_connected:
            return JsonResponse({
                'success': False,
                'error': 'Kamera bağlı değil'
            })
        
        filename = camera.capture_image()
        
        if filename:
            return JsonResponse({
                'success': True,
                'message': 'Görüntü yakalandı',
                'filename': filename
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Görüntü yakalanamadı'
            })
            
    except Exception as e:
        logger.error(f"Capture hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
@csrf_exempt
def camera_settings(request):
    """Kamera ayarlarını güncelle"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            settings = data.get('settings', {})
            
            success = camera.set_parameters(**settings)
            
            if success:
                return JsonResponse({
                    'success': True,
                    'message': 'Ayarlar güncellendi'
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Ayarlar güncellenemedi'
                })
                
        except Exception as e:
            logger.error(f"Ayar güncelleme hatası: {e}")
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    # GET request - mevcut ayarları döndür
    try:
        return JsonResponse({
            'success': True,
            'settings': camera.camera_params
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
def camera_disconnect(request):
    """Kamera bağlantısını kes"""
    try:
        camera.disconnect()
        return JsonResponse({
            'success': True,
            'message': 'Kamera bağlantısı kesildi'
        })
    except Exception as e:
        logger.error(f"Disconnect hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
def camera_test(request):
    """Kamera sistem testi"""
    try:
        # Test sonuçları
        test_results = {
            'sdk_found': camera.sdk_path is not None,
            'initialization': False,
            'connection': False,
            'parameter_setting': False,
            'image_capture': False
        }
        
        # SDK test
        if camera.sdk_path:
            test_results['initialization'] = camera.initialize()
            
            if test_results['initialization']:
                test_results['connection'] = camera.connect()
                
                if test_results['connection']:
                    # Parametre test
                    test_results['parameter_setting'] = camera.set_parameters(
                        brightness=128,
                        exposure_time=15000
                    )
                    
                    # Capture test
                    filename = camera.capture_image("test_capture.jpg")
                    test_results['image_capture'] = filename is not None
        
        overall_success = all(test_results.values())
        
        return JsonResponse({
            'success': overall_success,
            'message': 'Test tamamlandı',
            'test_results': test_results,
            'camera_info': {
                'model': 'Hikrobot MV-CS060-10UM-PRO',
                'resolution': '3072x2048',
                'sensor': 'Sony IMX178',
                'interface': 'USB 3.0'
            }
        })
        
    except Exception as e:
        logger.error(f"Test hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@csrf_exempt
def camera_fuscan_stream(request):
    """MJPEG stream endpoint for real-time camera feed"""
    try:
        client_ip = get_client_ip(request)
        logger.info(f"camera_fuscan_stream request from: {client_ip}")

        if not ip_allowed(client_ip):
            logger.warning(f"camera_fuscan_stream: access denied for {client_ip}")
            return JsonResponse({'success': False, 'error': 'IP not allowed'}, status=403)

        # Kamera bağlantısı kontrolü
        if not camera.is_connected:
            devices = camera.list_devices()
            if devices:
                camera.connect(0)
                camera.start_grabbing()
                logger.info("Camera connected for MJPEG stream")
            else:
                logger.warning("No camera devices found, using test pattern")
                # Kamera yoksa test pattern kullan

        def generate_frames():
            """Generator function for MJPEG stream"""
            frame_count = 0
            import cv2
            import time
            import numpy as np

            while True:
                try:
                    # Frame al
                    frame = camera.get_frame(1000)
                    
                    # Kamera bağlı değilse test pattern oluştur
                    if frame is None:
                        logger.info("Using test pattern for MJPEG stream")
                        # 640x480 test görüntüsü oluştur
                        frame = np.zeros((480, 640, 3), dtype=np.uint8)
                        # Mavi arka plan
                        frame[:, :] = [50, 50, 100]
                        
                        # Timestamp ekle
                        from datetime import datetime
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        cv2.putText(frame, f"FUSCAN TEST - {timestamp}", (50, 50), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                        
                        # Hareket efekti için
                        frame_count += 1
                        center_x = 320 + int(50 * np.sin(frame_count * 0.1))
                        center_y = 240 + int(30 * np.cos(frame_count * 0.1))
                        cv2.circle(frame, (center_x, center_y), 20, (0, 255, 0), -1)
                        
                        cv2.putText(frame, "NO CAMERA", (center_x - 60, center_y + 5), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

                    # JPEG'e çevir
                    ret, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if not ret:
                        logger.error("Frame encode failed")
                        time.sleep(0.1)
                        continue

                    frame_data = buf.tobytes()

                    # MJPEG multipart response
                    yield (
                        b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n'
                        b'Content-Length: ' + str(len(frame_data)).encode() + b'\r\n\r\n'
                        + frame_data + b'\r\n'
                    )

                    # ~30 FPS için bekle (33ms)
                    time.sleep(0.033)

                except Exception as e:
                    logger.error(f"Stream frame error: {e}")
                    time.sleep(0.1)
                    continue

        # MJPEG response
        response = StreamingHttpResponse(
            generate_frames(),
            content_type='multipart/x-mixed-replace; boundary=frame'
        )

        # Cache headers
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        response['Access-Control-Allow-Origin'] = '*'

        logger.info("MJPEG stream started")
        return response

    except Exception as e:
        logger.exception(f"MJPEG stream error: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


@csrf_exempt
def camera_analyze_frame(request):
    """Kamera frame'ini Vision Transformer ile analiz et"""
    try:
        client_ip = get_client_ip(request)
        logger.info(f"camera_analyze_frame request from: {client_ip}")

        if not ip_allowed(client_ip):
            logger.warning(f"camera_analyze_frame: access denied for {client_ip}")
            return JsonResponse({'success': False, 'error': 'IP not allowed'}, status=403)

        # Vision Analyzer kontrolü
        if vision_analyzer is None:
            return JsonResponse({
                'success': False,
                'error': 'Vision Analyzer yüklenmemiş'
            })

        # Kamera bağlantısı kontrolü
        if not camera.is_connected:
            devices = camera.list_devices()
            if devices:
                camera.connect(0)
                camera.start_grabbing()
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Kamera bulunamadı'
                })

        # Frame al
        frame = camera.get_frame(1000)
        if frame is None:
            return JsonResponse({
                'success': False,
                'error': 'Frame yakalanamadı'
            })

        # Vision analysis
        analysis_result = vision_analyzer.analyze_image(frame)

        return JsonResponse({
            'success': True,
            'analysis': analysis_result,
            'timestamp': __import__('datetime').datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Frame analiz hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@login_required
@csrf_exempt
def camera_analyze_upload(request):
    """Yüklenen görüntüyü analiz et"""
    try:
        if request.method != 'POST':
            return JsonResponse({
                'success': False,
                'error': 'POST metodu gerekli'
            })

        if 'image' not in request.FILES:
            return JsonResponse({
                'success': False,
                'error': 'Görüntü dosyası gerekli'
            })

        # Vision Analyzer kontrolü
        if vision_analyzer is None:
            return JsonResponse({
                'success': False,
                'error': 'Vision Analyzer yüklenmemiş'
            })

        # Dosyayı oku
        image_file = request.FILES['image']
        image_data = image_file.read()

        # PIL Image'e çevir
        from PIL import Image
        import io
        image = Image.open(io.BytesIO(image_data))

        # Analiz et
        analysis_result = vision_analyzer.analyze_image(image)

        return JsonResponse({
            'success': True,
            'analysis': analysis_result,
            'filename': image_file.name,
            'timestamp': __import__('datetime').datetime.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Upload analiz hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
def model_status(request):
    """Model yükleme durumu JSON API"""
    try:
        model_info = {
            'vision_analyzer_loaded': vision_analyzer is not None,
            'device': None,
            'patch_model_loaded': False,
            'image_model_loaded': False,
            'patch_classes': [],
            'image_classes': []
        }

        if vision_analyzer:
            model_info['device'] = str(vision_analyzer.device)
            model_info['patch_model_loaded'] = vision_analyzer.patch_model is not None
            model_info['image_model_loaded'] = vision_analyzer.image_model is not None
            model_info['patch_classes'] = vision_analyzer.patch_classes
            model_info['image_classes'] = vision_analyzer.image_classes

        return JsonResponse({
            'success': True,
            'data': model_info
        })

    except Exception as e:
        logger.error(f"Model durum hatası: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
