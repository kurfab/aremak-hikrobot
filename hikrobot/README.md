# AremakHikrobot Camera SDK

Professional Hikrobot/Hikvision Camera SDK Integration for Python

A comprehensive Python package that provides seamless integration with Hikrobot/Hikvision industrial cameras. Designed for factory automation, quality control, and computer vision applications.

## Features

- Easy Camera Control: Simple API for camera discovery, connection, and image capture
- Windows Platform Support: Windows 10/11 compatibility (64-bit)
- Industrial Grade: Built for 24/7 factory floor operations
- Real-time Processing: Optimized for high-speed image acquisition
- Comprehensive SDK: Full access to Hikrobot SDK features
- Error Handling: Robust error detection and recovery
- Thread Safety: Concurrent camera operations support

## Installation

### From PyPI (Recommended)
```bash
pip install aremak-hikrobot
```

### From Source
```bash
git clone https://github.com/fuscan/hikrobot-camera.git
cd hikrobot-camera
pip install .
```

## Requirements

- Python 3.8 or higher
- Hikrobot MVS (Machine Vision Software) installed
- Camera connected via USB or Ethernet
- numpy
- opencv-python
- **Windows Operating System Only**

## Quick Start

```python
from hikrobot import AremakHikrobot

# Create camera controller
cam = AremakHikrobot()

# List available cameras
devices = cam.list_devices()
print(f"Found {len(devices)} camera(s)")

# Connect to first camera
if cam.connect(0):
    print("Camera connected successfully!")

    # Capture an image
    image = cam.capture_image()
    if image is not None:
        print(f"Captured image: {image.shape}")

    # Disconnect
    cam.disconnect()
```

## Detailed Usage Examples

### Basic Camera Operations

```python
from hikrobot import AremakHikrobot

# Initialize camera
cam = AremakHikrobot()

# List all available cameras
devices = cam.list_devices()
for i, device in enumerate(devices):
    print(f"Camera {i}: Available")

# Connect to specific camera
if cam.connect(0):  # Connect to first camera
    print("Connected to camera")

    # Get camera information
    info = cam.get_device_info()
    print("Camera Info:")
    for key, value in info.items():
        print(f"  {key}: {value}")

    # Capture image
    image = cam.capture_image()
    if image is not None:
        print(f"Image captured: {image.shape}")
        # Process image with OpenCV
        # cv2.imshow('Camera', image)
        # cv2.waitKey(0)

    # Disconnect
    cam.disconnect()
    print("Disconnected from camera")
else:
    print("Failed to connect to camera")
```

### Camera Configuration

```python
from hikrobot import AremakHikrobot

cam = AremakHikrobot()

if cam.connect(0):
    # Set camera parameters
    try:
        # Set exposure time (microseconds)
        cam.set_parameter("ExposureTime", 10000)

        # Set gain
        cam.set_parameter("Gain", 1.5)

        # Set image format
        cam.set_parameter("PixelFormat", "RGB8")

        print("Camera parameters set successfully")
    except Exception as e:
        print(f"Parameter setting failed: {e}")

    cam.disconnect()
```

### Continuous Image Capture

```python
from hikrobot import AremakHikrobot
import time

cam = AremakHikrobot()

if cam.connect(0):
    # Start continuous grabbing
    if cam.start_grabbing():
        print("Continuous capture started")

        # Capture 10 images
        for i in range(10):
            image = cam.capture_image()
            if image is not None:
                print(f"Frame {i+1}: {image.shape}")
            time.sleep(0.1)  # 100ms delay

        # Stop continuous capture
        cam.stop_grabbing()
        print("Continuous capture stopped")

    cam.disconnect()
```

### Error Handling

```python
from hikrobot import AremakHikrobot

cam = AremakHikrobot()

try:
    # Check for available cameras
    devices = cam.list_devices()
    if len(devices) == 0:
        print("No cameras found")
        print("Make sure:")
        print("- Camera is connected")
        print("- Camera is powered on")
        print("- MVS software is installed")
        exit(1)

    # Attempt connection
    if not cam.connect(0):
        print("Failed to connect to camera")
        exit(1)

    print("Camera connected successfully")

    # Your camera operations here
    image = cam.capture_image()
    if image is not None:
        print("Image captured successfully")
    else:
        print("Failed to capture image")

except Exception as e:
    print(f"Error: {e}")
finally:
    # Always disconnect
    try:
        cam.disconnect()
        print("Camera disconnected")
    except:
        pass
```

## Platform Support

- **Operating System**: Windows 10/11 only
- **Architecture**: x64 (64-bit)
- **Python Version**: 3.8, 3.9, 3.10, 3.11, 3.12

## Architecture

```
hikrobot/
├── camera/                 # Camera control classes
│   ├── fuscan_camera.py    # Main camera controller
│   └── __init__.py
├── sdk/                    # Hikrobot SDK wrapper
│   ├── MvCameraControl_class.py
│   ├── CameraParams_*.py
│   ├── MvCameraControl.dll
│   └── __init__.py
├── test/                   # Test utilities
├── hikrobot_camera_test.py # Test script
└── __init__.py
```

## Testing

Run the built-in test suite:

```bash
# Using the package
hikrobot-test

# Or directly
python -m hikrobot.hikrobot_camera_test
```

## API Reference

### FuscanCameraController

Main camera control class with the following methods:

- `list_devices()` - Discover available cameras
- `connect(index)` - Connect to a specific camera
- `disconnect()` - Disconnect from camera
- `capture_image()` - Capture a single image
- `start_grabbing()` - Start continuous image acquisition
- `stop_grabbing()` - Stop continuous acquisition
- `set_parameter(param, value)` - Set camera parameters
- `get_parameter(param)` - Get camera parameter values

### SDK Direct Access

```python
from hikrobot.sdk import MvCamera

# Direct SDK access for advanced features
camera = MvCamera()
```

## Configuration

### Camera Parameters

```python
# Set exposure time
camera.set_parameter("ExposureTime", 10000)

# Set gain
camera.set_parameter("Gain", 1.5)

# Set image format
camera.set_parameter("PixelFormat", "RGB8")
```

### Network Configuration (GigE Cameras)

For Ethernet-connected cameras, ensure proper network configuration:

1. Install MVS software
2. Configure IP settings in MVS
3. Ensure camera and PC are on the same subnet

## Troubleshooting

### Common Issues

**SDK DLL Not Found**
```
ImportError: DLL load failed
```
**Solution**: Install Hikrobot MVS software and ensure DLL files are in the package directory.

**No Cameras Found**
```
Found 0 camera(s)
```
**Solution**:
- Check camera connections
- Verify camera power
- Update USB drivers
- Check firewall settings

**Connection Failed**
```
Camera connection failed
```
**Solution**:
- Close other camera applications
- Check USB cable integrity
- Verify camera compatibility
- Check SDK version compatibility

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- Documentation: Read the Docs
- Issues: GitHub Issues
- Discussions: GitHub Discussions

## Acknowledgments

- Hikrobot for providing the SDK
- FUSCAN Team for industrial integration
- Open source community for computer vision libraries

---

AremakHikrobot - Kurfab-Emrah ERDOGANLI tarafindan gelistirilmistir
