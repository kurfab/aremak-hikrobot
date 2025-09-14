"""Setup script for FUSCAN Hikrobot Camera SDK Package"""

from setuptools import setup, find_packages
import os

# Read README
with open("hikrobot/README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read requirements
def read_requirements():
    with open("requirements.txt", "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]

# Package data for DLL files
def get_package_data():
    """Include SDK DLL and other necessary files"""
    package_data = {
        "hikrobot.sdk": [
            "*.dll",
            "*.so",
            "*.dylib",
            "*.pyd"
        ]
    }
    return package_data

setup(
    name="aremak-hikrobot",
    version="1.0.0",
    author="Kurfab-Emrah ERDOĞANLI",
    author_email="emrah@kurfab.com",
    description="AremakHikrobot - Bu modül Kurfab-Emrah ERDOĞANLI Tarafından Geliştirilmiştir. Hikrobot/Hikvision Camera SDK Integration for Industrial Applications",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/fuscan/hikrobot-camera",
    project_urls={
        "Bug Tracker": "https://github.com/fuscan/hikrobot-camera/issues",
        "Documentation": "https://fuscan-hikrobot-camera.readthedocs.io/",
        "Source Code": "https://github.com/fuscan/hikrobot-camera",
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Manufacturing",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Video :: Capture",
        "Topic :: Scientific/Engineering :: Image Processing",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="hikrobot hikvision camera sdk industrial vision opencv",
    packages=['hikrobot', 'hikrobot.camera', 'hikrobot.sdk'],
    include_package_data=True,
    package_data=get_package_data(),
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21.0",
        "opencv-python>=4.5.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov",
            "black",
            "flake8",
            "mypy",
        ],
        "docs": [
            "sphinx>=4.0",
            "sphinx-rtd-theme",
        ],
    },
    entry_points={
        "console_scripts": [
            "hikrobot-test=hikrobot.hikrobot_camera_test:main",
        ],
    },
)
