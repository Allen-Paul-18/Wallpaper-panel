# ui/gallery.py

import json
import sys
from pathlib import Path

from PyQt6.QtCore import (
    Qt,
    QPropertyAnimation,
    QEasingCurve,
    QPoint,
    QParallelAnimationGroup
)
from PyQt6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QMessageBox,
    QFrame,
    QAbstractScrollArea,
)
from ui.wallpaper_card import WallpaperCard
from core.scanner import WallpaperScanner


# ── Layout constants ───────────────────────────────────────────────────────────
CARD_WIDTH   = 260
CARD_SPACING = 20
IMAGE_WIDTH  = 240
IMAGE_HEIGHT = 135

# How many full copies of the wallpaper list to tile into the strip.
# 40 copies means the user can press an arrow key ~(40/2 * n) times before
# hitting an edge — effectively infinite for any real session.
TILE_COPIES = 8

if getattr(sys, "frozen", False):

    BASE_DIR = Path(sys.executable).parent

else:

    BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_FILE = BASE_DIR / "config.json"

# Create default config if missing
if not CONFIG_FILE.exists():
    default_config = {
        "wallpaper_folder": str(BASE_DIR / "wallpapers")
    }

    with open(CONFIG_FILE, "w") as f:
        json.dump(default_config, f, indent=4)

# Read config
with open(CONFIG_FILE, "r") as f:
    config = json.load(f)

WALLPAPER_FOLDER = Path(config["wallpaper_folder"])

# Ensure folder exists
WALLPAPER_FOLDER.mkdir(parents=True, exist_ok=True)

# One card stride in pixels (width + gap)
CARD_STRIDE = CARD_WIDTH + CARD_SPACING


# ── Scroll area ────────────────────────────────────────────────────────────────

class SmoothScrollArea(QScrollArea):
    """Passes wheel events through as horizontal scrolls; never steals key focus."""

    def wheelEvent(self, event):

        parent = self.parent()

        while parent and not hasattr(parent, "_set_virtual_index"):
            parent = parent.parent()

        if not parent:
            return

        if event.angleDelta().y() < 0:

            new = min(
                parent.virtual_index + 1,
                len(parent.cards) - 1
            )

            parent._set_virtual_index(new)

        else:

            new = max(
                parent.virtual_index - 1,
                0
            )

            parent._set_virtual_index(new)

        event.accept()

    def keyPressEvent(self, event):
        event.ignore()          # always bubble up to WallpaperGallery

# ── Main gallery window ────────────────────────────────────────────────────────

class WallpaperGallery(QWidget):
    """
    Infinite-looping wallpaper carousel dock.

    Architecture
    ────────────
    self.wallpapers          – the original N wallpaper dicts from the scanner
    self.cards               – TILE_COPIES * N WallpaperCard widgets in a flat strip
    self.virtual_index       – current position inside the tiled strip (0 … N*TILE_COPIES-1)

    The strip is centred at virtual_index == N * (TILE_COPIES // 2) on startup, so
    the user can navigate ~(TILE_COPIES / 2 * N) steps in either direction before
    the strip would run out — effectively unlimited for any real session.

    The *real* wallpaper for any virtual position is:
        wallpapers[virtual_index % N]

    Pixel maths
    ───────────
    Container left margin = 10 px (layout margin)
    Card i starts at:   10 + i * CARD_STRIDE
    Card i centre at:   10 + i * CARD_STRIDE + CARD_WIDTH // 2
    """

    def play_startup_animation(self):

        end_pos = self.resting_pos

        start_pos = QPoint(
            end_pos.x(),
            end_pos.y() + 80
        )

        self.move(start_pos)

        # Start transparent
        self.setWindowOpacity(0)

        # POSITION ANIMATION
        self.pos_anim = QPropertyAnimation(
            self,
            b"pos"
        )

        self.pos_anim.setDuration(420)

        self.pos_anim.setStartValue(
            start_pos
        )

        self.pos_anim.setEndValue(
            end_pos
        )

        self.pos_anim.setEasingCurve(
            QEasingCurve.Type.OutBack
        )

        # FADE ANIMATION
        self.fade_anim = QPropertyAnimation(
            self,
            b"windowOpacity"
        )

        self.fade_anim.setDuration(220)

        self.fade_anim.setStartValue(0)

        self.fade_anim.setEndValue(1)

        self.fade_anim.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # PLAY TOGETHER
        self.anim_group = QParallelAnimationGroup()

        self.anim_group.addAnimation(
            self.pos_anim
        )

        self.anim_group.addAnimation(
            self.fade_anim
        )

        self.anim_group.start()

    def play_exit_animation(self):

        current_pos = self.resting_pos

        end_pos = QPoint(
            current_pos.x(),
            current_pos.y() + 60
        )

        # POSITION ANIMATION
        self.exit_pos_anim = QPropertyAnimation(
            self,
            b"pos"
        )

        self.exit_pos_anim.setDuration(180)

        self.exit_pos_anim.setStartValue(
            current_pos
        )

        self.exit_pos_anim.setEndValue(
            end_pos
        )

        self.exit_pos_anim.setEasingCurve(
            QEasingCurve.Type.InBack
        )

        # FADE OUT
        self.exit_fade_anim = QPropertyAnimation(
            self,
            b"windowOpacity"
        )

        self.exit_fade_anim.setDuration(160)

        self.exit_fade_anim.setStartValue(1)

        self.exit_fade_anim.setEndValue(0)

        self.exit_fade_anim.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # GROUP
        self.exit_group = QParallelAnimationGroup()

        self.exit_group.addAnimation(
            self.exit_pos_anim
        )

        self.exit_group.addAnimation(
            self.exit_fade_anim
        )

        # CLOSE AFTER FINISH
        self.exit_group.finished.connect(
            self.hide
        )

        self.exit_group.start()

    def __init__(self):
        super().__init__()
        self.wallpapers: list[dict] = []
        self.cards:      list[WallpaperCard] = []
        self.virtual_index: int = 0

        self._build_window()
        self.resting_pos = self.pos()
        self._load_wallpapers(WALLPAPER_FOLDER)

    # ── Window construction ───────────────────────────────────────────────────

    def _build_window(self):
        self.setWindowTitle("Wallpaper Dock")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            # | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        screen = QApplication.primaryScreen().geometry()
        panel_h = 300
        self.setGeometry(40, screen.height() - panel_h - 40,
                         screen.width() - 80, panel_h)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # Dark acrylic panel ───────────────────────────────────────────────────
        self.panel = QFrame()
        self.panel.setObjectName("panel")
        self.panel.setStyleSheet("""
            QFrame#panel {
                background-color: rgba(10, 10, 12, 215);
                border-radius: 16px;
                border: 1px solid rgba(255,255,255,0.07);
            }
            QWidget {
                color: white;
                font-family: "Segoe UI", sans-serif;
            }
            QScrollArea  { border: none; background: transparent; }
            QScrollBar:horizontal { height: 0px; background: transparent; }
            QScrollBar:vertical   { width:  0px; background: transparent; }
        """)

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(25, 25, 25, 25)

        # Scroll area ──────────────────────────────────────────────────────────
        self.scroll_area = SmoothScrollArea()
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setSizeAdjustPolicy(
            QAbstractScrollArea.SizeAdjustPolicy.AdjustIgnored
        )

        # Card container ───────────────────────────────────────────────────────
        self.container = QWidget()
        self.container.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.container.setMinimumHeight(240)

        self.card_layout = QHBoxLayout(self.container)
        self.card_layout.setSpacing(CARD_SPACING)
        self.card_layout.setContentsMargins(10, 0, 10, 0)
        self.card_layout.setSizeConstraint(QHBoxLayout.SizeConstraint.SetMinimumSize)

        self.scroll_area.setWidget(self.container)
        panel_layout.addWidget(self.scroll_area)
        outer.addWidget(self.panel)

        # Smooth-scroll animation ──────────────────────────────────────────────
        self._anim = QPropertyAnimation(
            self.scroll_area.horizontalScrollBar(), b"value"
        )
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.setDuration(200)

    # ── Wallpaper loading ─────────────────────────────────────────────────────

    def _clear_cards(self):
        self.cards.clear()
        while self.card_layout.count():
            item = self.card_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _load_wallpapers(self, folder: str):
        self.setUpdatesEnabled(False)
        try:
            self.wallpapers = WallpaperScanner(folder).scan()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))
            return

        if not self.wallpapers:
            return

        self._clear_cards()

        n = len(self.wallpapers)
        tiled = self.wallpapers * TILE_COPIES      # repeated list, no deep copy needed

        for virtual_i, wp in enumerate(tiled):
            real_i = virtual_i % n
            card = WallpaperCard(wp, real_index=real_i, on_click=self._on_card_clicked)
            self.cards.append(card)
            self.card_layout.addWidget(card)

        # Container width:  all cards + margins on each side
        total_w = len(tiled) * CARD_STRIDE + 20   # 10px margin × 2
        self.container.setFixedWidth(total_w)

        # Start in the middle of the tiled strip
        self.virtual_index = (TILE_COPIES // 2) * n
        self.cards[self.virtual_index].set_active(True)
        # Actual scroll positioning deferred to showEvent (scrollbar max = 0 until paint)

        self.setUpdatesEnabled(True)

    # ── Selection & centering ─────────────────────────────────────────────────

    def _card_center_x(self, virtual_index: int) -> int:
        """Pixel x of the centre of the card at *virtual_index* in the container."""
        left_margin = 10
        return left_margin + virtual_index * CARD_STRIDE + CARD_WIDTH // 2

    def _scroll_to(self, virtual_index: int, animate: bool = True):
        """Scroll so the card at *virtual_index* is centred in the viewport."""
        vp_w    = self.scroll_area.viewport().width()
        target  = self._card_center_x(virtual_index) - vp_w // 2
        sb      = self.scroll_area.horizontalScrollBar()
        target  = max(0, min(target, sb.maximum()))

        if animate:
            self._anim.stop()
            self._anim.setStartValue(sb.value())
            self._anim.setEndValue(target)
            self._anim.start()
        else:
            sb.setValue(target)

    def _set_virtual_index(self, new_index: int, animate: bool = True):
        """
        Move selection to *new_index* in the tiled strip.
        Deactivates the old card, activates the new one, then centres the view.
        """
        if not self.cards:
            return

        # Deactivate old
        self.cards[self.virtual_index].set_active(False)

        self.virtual_index = new_index

        # Activate new
        self.cards[self.virtual_index].set_active(True)

        self._scroll_to(self.virtual_index, animate=animate)

    # ── Click handler ─────────────────────────────────────────────────────────

    def _on_card_clicked(self, card: WallpaperCard):
        """
        When a card is clicked: find its virtual position by scanning nearby
        cards (fast — we only need to check a viewport-width window), select it,
        apply the wallpaper, and reclaim focus.
        """
        # Search near current virtual_index first for O(1) common case,
        # fall back to full scan only if the card is far away (mouse wheel scroll).
        try:
            # Try a ±(visible cards + buffer) window first
            vp_cards = self.scroll_area.viewport().width() // CARD_STRIDE + 4
            lo = max(0, self.virtual_index - vp_cards)
            hi = min(len(self.cards), self.virtual_index + vp_cards)
            idx = self.cards.index(card, lo, hi)
        except ValueError:
            try:
                idx = self.cards.index(card)
            except ValueError:
                return

        self._set_virtual_index(idx, animate=True)
        card.apply_wallpaper()
        self.setFocus()

    # ── Input handling ────────────────────────────────────────────────────────

    def showEvent(self, event):
        super().showEvent(event)
        self.setFocus()
        self.activateWindow()
        self.raise_()
        # Scrollbar maximum is valid now — position without animation
        self._scroll_to(self.virtual_index, animate=False)

        self.play_startup_animation()

    def closeEvent(self, event):

        event.ignore()

        self.hide()

    def show_panel(self):

        if self.isVisible():
            return

        self.show()

        self.raise_()

        self.activateWindow()

        self.setFocus()

        self.play_startup_animation()

    def keyPressEvent(self, event):
        if not self.cards:
            event.accept()
            return

        key = event.key()
        n   = len(self.wallpapers)

        if key == Qt.Key.Key_Right or key == Qt.Key.Key_Up:
            # Clamp at the last card in the tiled strip — still ~20×N steps away
            new = min(self.virtual_index + 1, len(self.cards) - 1)
            self._set_virtual_index(new)

        elif key == Qt.Key.Key_Left or key == Qt.Key.Key_Down:
            new = max(self.virtual_index - 1, 0)
            self._set_virtual_index(new)

        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.cards[self.virtual_index].apply_wallpaper()
            self.play_exit_animation()

        elif key == Qt.Key.Key_Escape:
            self.play_exit_animation()

        event.accept()