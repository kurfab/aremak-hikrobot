"""FUSCAN Hikrobot Camera SDK Package

AremakHikrobot - Bu modül Kurfab-Emrah ERDOĞANLI Tarafından Geliştirilmiştir
Hikrobot/Hikvision Camera SDK Integration for Industrial Applications.
"""

from .camera.fuscan_camera import FuscanCameraController
from .sdk.MvCameraControl_class import MvCamera

# Ana sınıf alias'ı
AremakHikrobot = FuscanCameraController

__version__ = "1.0.0"
__author__ = "Kurfab-Emrah ERDOĞANLI"
__email__ = "emrah@kurfab.com.tr"
__license__ = "MIT"

__all__ = [
    "AremakHikrobot",
    "FuscanCameraController",
    "MvCamera"
]
