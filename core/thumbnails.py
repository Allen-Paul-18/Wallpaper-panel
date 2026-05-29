# core/thumbnails.py

from pathlib import Path

from PIL import Image


THUMBNAIL_SIZE = (320, 180)


class ThumbnailManager:

    def __init__(
        self,
        cache_dir: str = "cache"
    ):

        self.cache_dir = Path(cache_dir)

        self.cache_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_thumbnail_path(
        self,
        image_path: str
    ) -> Path:

        image = Path(image_path)

        thumbnail_name = (
            f"{image.stem}_thumb.jpg"
        )

        return self.cache_dir / thumbnail_name

    def thumbnail_exists(
        self,
        image_path: str
    ) -> bool:

        return self.get_thumbnail_path(
            image_path
        ).exists()

    def generate_thumbnail(
        self,
        image_path: str
    ) -> str:

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        thumbnail_path = self.get_thumbnail_path(
            image_path
        )

        # Return cached thumbnail if it exists
        if thumbnail_path.exists():
            return str(thumbnail_path)

        with Image.open(image_path) as img:

            img = img.convert("RGB")

            img.thumbnail(
                THUMBNAIL_SIZE,
                Image.Resampling.LANCZOS
            )

            img.save(
                thumbnail_path,
                "JPEG",
                quality=90
            )

        return str(thumbnail_path)

    def generate_bulk(
        self,
        image_paths: list
    ) -> list:

        thumbnails = []

        for path in image_paths:

            try:

                thumb = self.generate_thumbnail(
                    path
                )

                thumbnails.append(thumb)

            except Exception as e:

                print(
                    f"Failed to generate thumbnail "
                    f"for {path}: {e}"
                )

        return thumbnails

    def clear_cache(self):

        for file in self.cache_dir.iterdir():

            if file.is_file():

                file.unlink()

    def cache_size_mb(self) -> float:

        total_size = 0

        for file in self.cache_dir.iterdir():

            if file.is_file():

                total_size += file.stat().st_size

        return round(
            total_size / (1024 * 1024),
            2
        )


if __name__ == "__main__":

    manager = ThumbnailManager()

    image = r"C:\Wallpapers\sample.jpg"

    try:

        thumbnail = manager.generate_thumbnail(
            image
        )

        print("Thumbnail created:")
        print(thumbnail)

        print(
            f"\nCache Size: "
            f"{manager.cache_size_mb()} MB"
        )

    except Exception as e:

        print(f"Error: {e}")