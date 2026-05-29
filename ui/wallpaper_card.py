from pathlib import Path

from PyQt6.QtCore import (
    Qt
)
from PyQt6.QtGui import (
    QPixmap,
    QPainter,
    QPainterPath
)
from PyQt6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QMessageBox,
    QFrame
)

from PyQt6.QtGui import QPixmapCache
from core.wallpaper import WallpaperManager

CARD_WIDTH   = 260
CARD_SPACING = 20
IMAGE_WIDTH  = 240
IMAGE_HEIGHT = 135

# How many full copies of the wallpaper list to tile into the strip.
# 40 copies means the user can press an arrow key ~(40/2 * n) times before
# hitting an edge — effectively infinite for any real session.
TILE_COPIES = 8

class WallpaperCard(QFrame):
    """
    A single card in the carousel strip.

    `wallpaper_data`  – dict with at least "path" and "filename" keys.
    `real_index`      – index into the *original* (non-tiled) wallpaper list,
                        stored so the gallery can find which card was clicked.
    `on_click`        – callable(card) fired when the thumbnail is pressed.
    """

    # Cache scaled pixmaps across all card instances (path → QPixmap).
    # Avoids re-reading + re-scaling the same file for every tile copy.
    _pixmap_cache: dict[str, QPixmap] = {}

    DEFAULT_STYLE = """
        QFrame#card {
            background-color: rgba(20, 20, 20, 220);
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,0.08);
        }
        QLabel {
            color: white;
            font-size: 13px;
            font-weight: 600;
            background: transparent;
        }
    """

    ACTIVE_STYLE = """
        QFrame#card {
            background-color: rgba(35, 35, 45, 245);
            border-radius: 16px;
            border: 2.5px solid #3b82f6;
        }
        QLabel {
            color: #93c5fd;
            font-size: 13px;
            font-weight: 700;
            background: transparent;
        }
    """

    def __init__(self, wallpaper_data: dict, real_index: int, on_click=None):
        super().__init__()
        self.wallpaper_data = wallpaper_data
        self.real_index     = real_index
        self.on_click       = on_click
        self.active         = False

        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._build_ui()

    # ── Construction ──────────────────────────────────────────────────────────

    def _build_ui(self):
        self.setObjectName("card")
        self.setFixedSize(CARD_WIDTH, 220)
        self.setStyleSheet(self.DEFAULT_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # Thumbnail ────────────────────────────────────────────────────────────
        self.image_label = QLabel()
        self.image_label.setFixedSize(IMAGE_WIDTH, IMAGE_HEIGHT)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.image_label.setStyleSheet("""
            background: transparent;
            border: none;
        """)
        # self.image_label.setStyleSheet("border-radius: 12px;")
        self.image_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.image_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.image_label.mousePressEvent = self._handle_click

        pixmap = self._load_pixmap(self.wallpaper_data["path"])
        if pixmap:
            self.image_label.setPixmap(pixmap)
        else:
            self.image_label.setText("No Preview")

        # Filename ─────────────────────────────────────────────────────────────
        name = self.wallpaper_data.get("filename", "Unknown")
        if len(name) > 28:
            name = name[:25] + "…"
        self.name_label = QLabel(name)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        layout.addWidget(self.image_label, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.name_label)

    @classmethod
    def _load_pixmap(cls, path: str) -> QPixmap | None:
        """Return a cached, center-cropped QPixmap for *path*."""
        if path in cls._pixmap_cache:
            return cls._pixmap_cache[path]

        cached = QPixmapCache.find(path)

        if cached:
            return cached
        
        raw = QPixmap(path)
        if raw.isNull():
            return None

        scaled = raw.scaled(
            IMAGE_WIDTH, IMAGE_HEIGHT,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x_off = max(0, (scaled.width()  - IMAGE_WIDTH)  // 2)
        y_off = max(0, (scaled.height() - IMAGE_HEIGHT) // 2)
        cropped = scaled.copy(
            x_off,
            y_off,
            IMAGE_WIDTH,
            IMAGE_HEIGHT
        )

        # Create transparent rounded pixmap
        rounded = QPixmap(
            IMAGE_WIDTH,
            IMAGE_HEIGHT
        )

        rounded.fill(
            Qt.GlobalColor.transparent
        )

        painter = QPainter(rounded)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        path_obj = QPainterPath()

        path_obj.addRoundedRect(
            0,
            0,
            IMAGE_WIDTH,
            IMAGE_HEIGHT,
            8,
            8
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setClipPath(path_obj)

        painter.drawPixmap(
            0,
            0,
            cropped
        )

        painter.end()

        QPixmapCache.insert(path, rounded)

        cls._pixmap_cache[path] = rounded

        return rounded

    # ── Public API ────────────────────────────────────────────────────────────

    def set_active(self, active: bool):
        if self.active == active:
            return                  # skip redundant stylesheet churn
        self.active = active
        self.setStyleSheet(self.ACTIVE_STYLE if active else self.DEFAULT_STYLE)

    def apply_wallpaper(self):
        try:
            WallpaperManager.set_wallpaper(self.wallpaper_data["path"])
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    # ── Private ───────────────────────────────────────────────────────────────

    def _handle_click(self, _event):
        if self.on_click:
            self.on_click(self)
