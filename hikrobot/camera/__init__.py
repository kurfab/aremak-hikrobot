"""
FUSCANV6 Kamera Modülü Başlatıcısı
"""

from .fuscan_camera import (
    FuscanCameraController,
    FuscanCamera,  # Alias for backward compatibility
    get_camera_instance,
)

__version__ = "1.0.0"
__author__ = "FUSCANV6 Team"

# Default kamera instance'ı
default_camera = get_camera_instance()

__all__ = [
    'FuscanCameraController',
    'FuscanCamera',  # Alias for backward compatibility
    'get_camera_instance',
    'default_camera'
]
