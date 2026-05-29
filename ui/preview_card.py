# ui/preview_card.py

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
    QFrame
)

from core.wallpaper import WallpaperManager


THUMBNAIL_WIDTH = 240
THUMBNAIL_HEIGHT = 135


class PreviewCard(QFrame):

    def __init__(self, wallpaper_data):
        super().__init__()

        self.wallpaper_data = wallpaper_data

        self.setup_ui()

    def setup_ui(self):

        self.setObjectName("previewCard")

        self.setStyleSheet("""
            QFrame#previewCard {
                background-color: #1e1e1e;
                border-radius: 12px;
                border: 1px solid #333;
            }

            QLabel {
                color: white;
                font-size: 12px;
            }

            QPushButton {
                background-color: #3b82f6;
                color: white;
                border: none;
                padding: 8px;
                border-radius: 8px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #2563eb;
            }
        """)

        self.setFixedWidth(260)

        layout = QVBoxLayout()

        layout.setContentsMargins(10, 10, 10, 10)

        # Wallpaper Preview
        self.preview_label = QLabel()

        self.preview_label.setFixedSize(
            THUMBNAIL_WIDTH,
            THUMBNAIL_HEIGHT
        )

        self.preview_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        pixmap = QPixmap(
            self.wallpaper_data["path"]
        )

        scaled = pixmap.scaled(
            THUMBNAIL_WIDTH,
            THUMBNAIL_HEIGHT,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation
        )

        self.preview_label.setPixmap(scaled)

        # Wallpaper Name
        self.name_label = QLabel(
            self.wallpaper_data["filename"]
        )

        self.name_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.name_label.setWordWrap(True)

        # Resolution
        resolution = self.get_resolution_text()

        self.resolution_label = QLabel(
            resolution
        )

        self.resolution_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        # Set Wallpaper Button
        self.set_button = QPushButton(
            "Set Wallpaper"
        )

        self.set_button.clicked.connect(
            self.apply_wallpaper
        )

        # Add Widgets
        layout.addWidget(self.preview_label)
        layout.addWidget(self.name_label)
        layout.addWidget(self.resolution_label)
        layout.addWidget(self.set_button)

        self.setLayout(layout)

    def get_resolution_text(self):

        pixmap = QPixmap(
            self.wallpaper_data["path"]
        )

        return f"{pixmap.width()} x {pixmap.height()}"

    def apply_wallpaper(self):

        try:

            WallpaperManager.set_wallpaper(
                self.wallpaper_data["path"]
            )

            QMessageBox.information(
                self,
                "Wallpaper Updated",
                "Wallpaper applied successfully!"
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Error",
                str(e)
            )