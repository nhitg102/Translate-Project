from pathlib import Path

from PySide6.QtCore import QFile, QIODevice, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QLabel, QScrollArea, QToolButton, QWidget

UI_DIR = Path(__file__).resolve().parent.parent / "forms"
ASSETS_DIR = UI_DIR.parent / "assets"
ICON_DIR = ASSETS_DIR / "icons"


def _render_svg(filename: str, trailing_px: int = 0, top_px: int = 0) -> QPixmap:
    """Render directly, independent of the QIcon SVG engine plugin."""
    path = ICON_DIR / filename
    renderer = QSvgRenderer(str(path))
    if not renderer.isValid():
        raise RuntimeError(f"Không thể nạp SVG: {path}")
    # Render at high resolution; Qt scales this down to the button iconSize.
    pixmap = QPixmap(96 + trailing_px, 96 + top_px)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        renderer.render(painter, QRectF(0, top_px, 96, 96))
    finally:
        painter.end()
    return pixmap


def _icon(normal, checked=None, hover=None, disabled=None, trailing_px=0, top_px=0):
    icon = QIcon()
    normal_pixmap = _render_svg(normal, trailing_px, top_px)
    checked_pixmap = _render_svg(checked, trailing_px, top_px) if checked else normal_pixmap
    hover_pixmap = _render_svg(hover, trailing_px, top_px) if hover else normal_pixmap
    for mode in (QIcon.Mode.Normal, QIcon.Mode.Active, QIcon.Mode.Selected):
        icon.addPixmap(hover_pixmap if mode == QIcon.Mode.Active else normal_pixmap,
                       mode, QIcon.State.Off)
        icon.addPixmap(checked_pixmap, mode, QIcon.State.On)
    if disabled:
        disabled_pixmap = _render_svg(disabled, trailing_px, top_px)
        for state in (QIcon.State.Off, QIcon.State.On):
            icon.addPixmap(disabled_pixmap, QIcon.Mode.Disabled, state)
    return icon


def _button(root, name, icon, size, text=None, beside=False):
    button = root.findChild(QToolButton, name)
    if button is None:
        return
    button.setIcon(icon)
    button.setIconSize(QSize(*size) if isinstance(size, tuple) else QSize(size, size))
    if beside:
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    else:
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        if text:
            button.setToolTip(text)
            button.setAccessibleName(text)
        button.setText("")


def _apply_assets(root):
    # Main window: logo, mode controls, and navigation buttons.
    if root.objectName() == "MainWindow":
        root.setWindowTitle("TNT Translate")
        logo = root.findChild(QLabel, "logoLabel")
        if logo is not None:
            pixmap = QPixmap(str(ASSETS_DIR / "logos" / "logo_black.png"))
            if not pixmap.isNull():
                logo.setPixmap(pixmap.scaled(64, 22, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation))
                logo.setAccessibleName("TNT Translate")
        _button(root, "settingsButton", _icon("settings.svg"), 26, "Cài đặt")
        for name, stem in (("textModeButton", "text"), ("imageModeButton", "image"),
                           ("documentModeButton", "document")):
            # Inactive and active mode icons both use the guide's blue.
            # 18px icon + 6px trailing space; 3px top space shifts
            # the visible icon down ~1.5 logical pixels without clipping.
            _button(root, name, _icon(f"{stem}_active.svg", trailing_px=32, top_px=16),
                    (24, 21), beside=True)
            button = root.findChild(QToolButton, name)
            if button is not None:
                button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                button.setCursor(Qt.CursorShape.PointingHandCursor)
        _button(root, "historyButton", _icon("history.svg"), 25, "Lịch sử")
        _button(root, "favoritesButton", _icon("star.svg"), 25, "Yêu thích")
        # Keep PanelLayout's positioning and existing height. Widen only if
        # the newly added icons require more room than the original 255 px.
        controls = root.findChild(QWidget, "modeControls")
        if controls is not None:
            controls.ensurePolished()
            for child in controls.findChildren(QToolButton):
                child.ensurePolished()
                child.setFixedHeight(38)
                child.setMinimumWidth(child.sizeHint().width())
            layout = controls.layout()
            if layout is not None:
                layout.invalidate()
                controls.resize(max(controls.width(), layout.sizeHint().width()), controls.height())

    # Identify only the outer sidebar scrollbars, not the nested card scrollbars.
    for scroll_name, bar_name in (("historyScrollArea", "historyListVerticalBar"),
                                  ("favoritesScrollArea", "favoritesListVerticalBar")):
        scroll = root.findChild(QScrollArea, scroll_name)
        if scroll is not None:
            scroll.verticalScrollBar().setObjectName(bar_name)

    # These forms are loaded independently, including each new history card.
    for name, text in (("closeHistoryButton", "Đóng lịch sử"),
                       ("closeFavoritesButton", "Đóng yêu thích"),
                       ("closeSettingsButton", "Đóng cài đặt")):
        _button(root, name, _icon("close.svg"),
                18 if name == "closeSettingsButton" else 24, text)
    if root.objectName() == "translationCard":
        _button(root, "favoriteButton", _icon("star.svg", checked="star_active.svg",
                                                disabled="star_disabled.svg"), 18, "Yêu thích")
        _button(root, "deleteButton", _icon("delete.svg", hover="delete_hover.svg"), 16, "Xóa bản dịch")
    if root.objectName() == "translationPanel":
        for name in ("sourceEnglishButton", "sourceVietnameseButton",
                     "targetEnglishButton", "targetVietnameseButton"):
            button = root.findChild(QToolButton, name)
            if button is not None:
                button.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
                button.setCursor(Qt.CursorShape.PointingHandCursor)


def bind_sidebar_icons(history_button, favorites_button, sidebar_host,
                       sidebar_controller, history_panel, favorites_panel):
    """Reflect actual sidebar navigation without making buttons checkable."""
    def sync(*_args):
        current = sidebar_host.currentWidget() if sidebar_controller.is_open else None
        for button, panel, normal, active in (
            (history_button, history_panel, "history.svg", "history_active.svg"),
            (favorites_button, favorites_panel, "star.svg", "star_nav_active.svg"),
        ):
            selected = current is panel
            button.setIcon(_icon(active if selected else normal))
            button.setProperty("sidebarActive", selected)
            style = button.style()
            style.unpolish(button)
            style.polish(button)
            button.update()

    sidebar_host.currentChanged.connect(sync)
    sidebar_controller.finished.connect(sync)
    sync()


def load_ui(filename, parent=None):
    file_path = UI_DIR / filename

    if not file_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy UI: {file_path}")

    ui_file = QFile(str(file_path))
    if not ui_file.open(QIODevice.OpenModeFlag.ReadOnly):
        raise RuntimeError(f"Không thể mở UI: {file_path}")

    loader = QUiLoader()
    try:
        widget = loader.load(ui_file, parent)
    finally:
        ui_file.close()

    if widget is None:
        raise RuntimeError(f"Không thể nạp UI: {loader.errorString()}")

    _apply_assets(widget)
    return widget
