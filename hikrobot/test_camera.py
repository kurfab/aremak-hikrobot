#!/usr/bin/env python
# -*- coding: utf-8 -*-

import sys
import os
sys.path.append(os.path.dirname(__file__))

from camera.fuscan_camera import get_camera_instance
from sdk.MvCameraControl_class import MvCamera
from sdk.CameraParams_header import MV_CC_DEVICE_INFO_LIST
from sdk.CameraParams_const import MV_GIGE_DEVICE, MV_USB_DEVICE, MV_CAMERALINK_DEVICE

def test_sdk():
    print("Testing SDK DLL loading...")
    try:
        # Test basic SDK functionality
        device_list = MV_CC_DEVICE_INFO_LIST()
        tlayerType = (MV_GIGE_DEVICE | MV_USB_DEVICE | MV_CAMERALINK_DEVICE)
        ret = MvCamera.MV_CC_EnumDevices(tlayerType, device_list)
        print(f"MV_CC_EnumDevices returned: {ret}")
        print(f"Number of devices found: {device_list.nDeviceNum}")

        if ret != 0:
            print("SDK enumeration failed!")
            return False

        if device_list.nDeviceNum == 0:
            print("No camera devices detected!")
            return False

        print("SDK is working and devices found!")
        return True

    except Exception as e:
        print(f"SDK test failed with error: {e}")
        return False

def test_camera():
    print("Testing camera connection...")
    camera = get_camera_instance()

    print("Listing devices...")
    devices = camera.list_devices()
    print(f"Found {len(devices)} camera devices")

    if len(devices) == 0:
        print("No camera devices found!")
        print("Possible reasons:")
        print("1. Camera not connected or powered on")
        print("2. USB drivers not installed")
        print("3. Camera SDK DLL not loaded properly")
        print("4. Camera already in use by another application")
        return False

    for i, (idx, dev) in enumerate(devices):
        print(f"Device {i}: Index {idx}")

    print("Attempting to connect to first device...")
    if camera.connect(0):
        print("Camera connected successfully!")
        return True
    else:
        print("Failed to connect to camera")
        return False

if __name__ == "__main__":
    if test_sdk():
        test_camera()
    else:
        print("SDK test failed - check DLL installation")
