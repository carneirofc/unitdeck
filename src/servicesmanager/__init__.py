"""Services Manager: see, identify and control systemd services, system and user level.

A KDE-native Kirigami app (PySide6), built from carneirofc/claude-instructions'
qt-kde-desktop template.
"""

from importlib.metadata import PackageNotFoundError, version

# One reverse-DNS id everywhere: the .desktop file name, the icon name, the AppStream id,
# the D-Bus service name and the Wayland app id (QGuiApplication.desktopFileName).
APP_ID = "io.github.carneirofc.servicesmanager"
# The component name: QSettings directory and the notifyrc file name.
APP_NAME = "servicesmanager"
DISPLAY_NAME = "Services Manager"

try:
    __version__ = version("servicesmanager")
except PackageNotFoundError:  # running from a source tree without an install
    __version__ = "0.0.0"
