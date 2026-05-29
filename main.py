import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QSystemTrayIcon,
    QMenu,
    QMessageBox
)

from PyQt6.QtGui import (
    QAction,
    QIcon
)

from ui.gallery import WallpaperGallery


def resource_path(relative_path: str) -> str:
    """
    Get absolute path to resource.
    Works for both development and PyInstaller.
    """
    if getattr(sys, "frozen", False):
        return str(Path(sys._MEIPASS) / relative_path)

    return str(Path(__file__).parent / relative_path)


app = QApplication(sys.argv)

APP_ICON = QIcon(
    resource_path("gallery10.ico")
)

# Global app icon
app.setWindowIcon(APP_ICON)

# Keep app alive in background
app.setQuitOnLastWindowClosed(False)

window = WallpaperGallery()


# ── Toggle Window ─────────────────────────────

def toggle_window():

    if window.isVisible():

        window.play_exit_animation()

    else:

        window.show_panel()


# ── Help Dialog ──────────────────────────────

def show_help():

    QMessageBox.information(
        window,
        "Wallpaper Panel Help",
        """
Wallpaper Panel

Controls:
• Single-click tray icon → Show / Hide panel
• ESC → Hide panel
• ENTER → Apply wallpaper
• Scroll / Arrow Keys → Navigate wallpapers

Instructions:
• Run once to generate config.json
• Put wallpapers in your wallpaper folder
• Restart the app after adding wallpapers

Created by:
Allen

Version:
1.0
"""
    )


# ── System Tray ──────────────────────────────

tray = QSystemTrayIcon(
    APP_ICON,
    app
)

tray.setToolTip(
    "Wallpaper Panel"
)

menu = QMenu()

show_action = QAction("Show / Hide")
help_action = QAction("Help")
quit_action = QAction("Quit")

menu.addAction(show_action)
menu.addAction(help_action)
menu.addSeparator()
menu.addAction(quit_action)

tray.setContextMenu(menu)

show_action.triggered.connect(
    toggle_window
)

help_action.triggered.connect(
    show_help
)

quit_action.triggered.connect(
    app.quit
)

# Single click tray icon
tray.activated.connect(
    lambda reason:
    toggle_window()
    if reason == QSystemTrayIcon.ActivationReason.Trigger
    else None
)

tray.show()

# Start visible
window.show()

sys.exit(app.exec())