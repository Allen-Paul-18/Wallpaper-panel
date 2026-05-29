# core/scanner.py

from pathlib import Path

SUPPORTED_FORMATS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp"
}


class WallpaperScanner:
    def __init__(self, folder_path: str):
        self.folder = Path(folder_path)

    def scan(self):
        """
        Scan the wallpaper folder and return image paths.
        """

        if not self.folder.exists():
            raise FileNotFoundError(
                f"Folder not found: {self.folder}"
            )

        wallpapers = []

        for file in self.folder.iterdir():

            if file.is_file():

                if file.suffix.lower() in SUPPORTED_FORMATS:

                    wallpapers.append({
                        "name": file.stem,
                        "filename": file.name,
                        "path": str(file.resolve()),
                        "extension": file.suffix.lower(),
                        "size_mb": round(
                            file.stat().st_size / (1024 * 1024),
                            2
                        )
                    })

        wallpapers.sort(
            key=lambda x: x["filename"].lower()
        )

        return wallpapers


if __name__ == "__main__":

    scanner = WallpaperScanner("wallpapers")

    results = scanner.scan()

    print(f"\nFound {len(results)} wallpapers:\n")

    for wallpaper in results:
        print(wallpaper)