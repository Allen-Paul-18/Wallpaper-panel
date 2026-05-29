# core/wallpaper.py

import ctypes
from pathlib import Path


class WallpaperManager:

    SPI_SETDESKWALLPAPER = 20

    SPIF_UPDATEINIFILE = 0x01
    SPIF_SENDCHANGE = 0x02

    SUPPORTED_FORMATS = {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".webp"
    }

    @staticmethod
    def set_wallpaper(image_path: str):

        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        if path.suffix.lower() not in WallpaperManager.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported image format: {path.suffix}"
            )

        result = ctypes.windll.user32.SystemParametersInfoW(
            WallpaperManager.SPI_SETDESKWALLPAPER,
            0,
            str(path.resolve()),
            WallpaperManager.SPIF_UPDATEINIFILE |
            WallpaperManager.SPIF_SENDCHANGE
        )

        if not result:
            raise ctypes.WinError()

        return True


if __name__ == "__main__":

    test_image = r"C:\Wallpapers\wallpaper.jpg"

    try:
        WallpaperManager.set_wallpaper(test_image)
        print("Wallpaper updated successfully!")

    except Exception as e:
        print(f"Error: {e}")