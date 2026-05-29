# Wallpaper Panel

Modern animated wallpaper browser for Windows built with PyQt6.

## Features

- Animated wallpaper carousel
- System tray integration
- Instant wallpaper application
- Keyboard navigation
- Thumbnail caching
- PyInstaller support

## Screenshots

(Add screenshots)

## Installation

pip install -r requirements.txt

python main.py

## Build

pyinstaller --noconfirm --onefile --windowed --icon=gallery10.ico --add-data "gallery10.ico;." --name WallpaperPanel main.py

## Roadmap

- Video wallpapers
- Dynamic themes