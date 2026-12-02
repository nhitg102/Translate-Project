import sys

from pathlib import Path
from PySide6.QtGui import QFontDatabase

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QFrame,
    QToolButton,
    QStackedWidget,
    QMainWindow,
    QVBoxLayout,
    QButtonGroup
)

from ..shared.ui_loader import load_ui, bind_sidebar_icons
from ..translation.translation_panel import TranslationPanel
from ..translation.translation_controller import TranslationUIController
from ..history.history_panel import HistoryPanel
from ..favorites.favorites_panel import FavoritesPanel
from ..history.history_ui_controller import HistoryUIController
from ..workers.task_manager import TaskManager
from src.ui.shared.ocr_model_manager import OCRModelManager

from .panel_layout import PanelLayout
from ..settings.settings_panel import (
    SettingsPanel,
    DEFAULT_LANGUAGE_ENABLED,
    HOTKEY_ENABLED
)
from ..settings.settings_store import SettingsStore
from .sidebar_controller import SidebarController
from .sidebar_navigation_controller import SidebarNavigationController
from .layout_controller import LayoutController

from src.ui.image.image_translation_controller import ImageTranslationController
from src.ui.document.document_translation_controller import DocumentTranslationController
from src.ui.screen.global_hotkey import GlobalScreenHotkey
from src.ui.screen.screen_translation_controller import ScreenTranslationController

class MainWindow:
    def __init__(self):
        # 1. Nạp giao diện chính
        window = load_ui("main_window.ui")

        if not isinstance(window, QMainWindow):
            raise RuntimeError(
                "main_window.ui phải có kiểu QMainWindow"
            )

        self.window = window

        # 2. Tìm các widget trong MainWindow
        central_widget = self.window.findChild(
            QWidget, "centralwidget"
        )
        content_host = self.window.findChild(
            QFrame, "contentHost"
        )
        history_button = self.window.findChild(
            QToolButton, "historyButton"
        )
        favorites_button = self.window.findChild(
            QToolButton, "favoritesButton"
        )
        mode_frame = self.window.findChild(
            QFrame, "modeFrame"
        )
        mode_controls = self.window.findChild(
            QWidget, "modeControls"
        )
        bottom_nav_frame = self.window.findChild(
            QFrame, "bottomNavFrame"
        )
        footer_controls = self.window.findChild(
            QWidget, "footerControls"
        )
        settings_button = self.window.findChild(
            QToolButton, "settingsButton"
        )

        # 3. Kiểm tra widget
        if (
            content_host is None
            or history_button is None
            or mode_frame is None
            or mode_controls is None
            or bottom_nav_frame is None
            or footer_controls is None
            or central_widget is None
            or favorites_button is None
            or settings_button is None
        ):
            raise RuntimeError("Thiếu widget trong main_window.ui")

        # 4. Lưu các widget
        self.content_host = content_host
        self.history_button = history_button
        self.favorites_button = favorites_button
        self.mode_frame = mode_frame
        self.mode_controls = mode_controls
        self.bottom_nav_frame = bottom_nav_frame
        self.footer_controls = footer_controls
        self.central_widget = central_widget
        self.settings_button = settings_button

        # 5. Khởi tạo các panel
        self.translation = TranslationPanel(self.content_host)

        # Khởi tạo Settings
        self.settings_store = SettingsStore()

        self.global_screen_hotkey = GlobalScreenHotkey(
            parent=self.window
        )

        self.settings = SettingsPanel(
            parent=self.central_widget,
            anchor=self.settings_button,
            store=self.settings_store,
            hotkey=self.global_screen_hotkey
        )

        # Áp dụng ngôn ngữ mặc định khi khởi động
        if DEFAULT_LANGUAGE_ENABLED:
            self.translation.language_controller.set_default_source(
                self.settings_store.get_default_language()
            )

        # Tạo vùng chứa Sidebar dùng chung
        self.sidebar_host = QStackedWidget(self.central_widget)

        # Khởi tạo HistoryPanel bên trong Sidebar Host
        self.history = HistoryPanel(self.sidebar_host)

        # Đăng ký History là trang đầu tiên
        self.sidebar_host.addWidget(self.history.widget)
        self.sidebar_host.setCurrentWidget(self.history.widget)

        # Khởi tạo và đăng ký FavoritesPanel
        self.favorites = FavoritesPanel(self.sidebar_host)
        self.sidebar_host.addWidget(self.favorites.widget)

        # Ban đầu Sidebar chưa mở
        self.sidebar_host.hide()

        # 6. Tìm widget bên trong các panel
        source_column = self.translation.widget.findChild(
            QWidget, "sourceColumn"
        )
        close_button = self.history.widget.findChild(
            QToolButton, "closeHistoryButton"
        )
        close_favorites_button = self.favorites.widget.findChild(
            QToolButton, "closeFavoritesButton"
        )

        # 7. Kiểm tra widget của các panel
        if (
            source_column is None
            or close_button is None
            or close_favorites_button is None
        ):
            raise RuntimeError("Thiếu widget bên trong panel")

        self.source_column = source_column
        self.close_history_button = close_button
        self.close_favorites_button = close_favorites_button

        # Khởi tạo bộ tính toán bố cục
        self.panel_layout = PanelLayout(
            self.content_host,
            self.translation.widget,
            self.source_column,
            self.mode_frame,
            self.mode_controls,
            self.bottom_nav_frame,
            self.footer_controls,
            self.central_widget
        )

        # 8. Thiết lập giao diện ban đầu

        # 9. Khởi tạo SidebarController
        self.sidebar_controller = SidebarController(
            translation_widget=self.translation.widget,
            sidebar_widget=self.sidebar_host,
            mode_controls=self.mode_controls,
            footer_controls=self.footer_controls,
            panel_layout=self.panel_layout,
            parent=self.window
        )

        # 10. Khởi tạo SidebarNavigationController
        self.sidebar_navigation = SidebarNavigationController(
            sidebar_host=self.sidebar_host,
            sidebar_controller=self.sidebar_controller,
            parent=self.window
        )

        # 11. Khởi tạo LayoutController
        self.layout_controller = LayoutController(
            translation_widget=self.translation.widget,
            sidebar_widget=self.sidebar_host,
            mode_controls=self.mode_controls,
            footer_controls=self.footer_controls,
            panel_layout=self.panel_layout,
            content_host=self.content_host,
            mode_frame=self.mode_frame,
            sidebar_controller=self.sidebar_controller,
            parent=self.window
        )

        # Cập nhật vị trí Settings khi thay đổi kích thước
        self.layout_controller.resize_watcher.resized.connect(
            lambda: QTimer.singleShot(
                0, self.settings.reposition
            )
        )

        # Khởi tạo bộ quản lý tác vụ nền
        self.task_manager = TaskManager(parent=self.window)

        # Tích hợp UI -> Worker -> TranslationManager (local).
        self.translation_controller = TranslationUIController(
            panel=self.translation,
            task_manager=self.task_manager,
            parent=self.window
        )

        # Ket noi HistoryRepository voi UI va luong dich thanh cong.
        self.history_controller = HistoryUIController(
            panel=self.history,
            translation_controller=self.translation_controller,
            task_manager=self.task_manager,
            parent=self.window,
            favorites_panel=self.favorites,
        )

        # 12. Kết nối sự kiện
        self.history_button.clicked.connect(self._show_history)
        self.favorites_button.clicked.connect(self._show_favorites)
        self.settings_button.clicked.connect(
            self.settings.toggle
        )

        self.close_history_button.clicked.connect(
            self.sidebar_controller.close
        )
        self.close_favorites_button.clicked.connect(
            self.sidebar_controller.close
        )

        self.sidebar_host.currentChanged.connect(
            self._sync_sidebar_search
        )

        # Một OCR manager dùng chung: hai model preload khi UI xuất hiện.
        self.ocr_models = OCRModelManager(parent=self.window)

        # Khởi tạo chức năng dịch hình ảnh
        self.image_controller = ImageTranslationController(
            panel=self.translation,
            task_manager=self.task_manager,
            translation_manager=self.translation_controller.manager,
            ocr_manager=self.ocr_models,
            parent=self.window
        )
        self.image_controller.translation_completed.connect(
            self.history_controller._save_translation
        )

        # Khởi tạo chức năng quản lý tài liệu
        self.document_controller = DocumentTranslationController(
            panel=self.translation,
            task_manager=self.task_manager,
            translation_manager=self.translation_controller.manager,
            parent=self.window
        )

        # Khởi tạo chuyển đổi các mode
        self._setup_translation_modes()

        # Đồng bộ icon với trạng thái Sidebar
        bind_sidebar_icons(
            history_button=self.history_button,
            favorites_button=self.favorites_button,
            sidebar_host=self.sidebar_host,
            sidebar_controller=self.sidebar_controller,
            history_panel=self.history.widget,
            favorites_panel=self.favorites.widget
        )

        # Khởi tạo chức năng dịch màn hình
        self.screen_controller = ScreenTranslationController(
            language_getter=self.translation.language_controller.get_languages,
            task_manager=self.task_manager,
            translation_manager=self.translation_controller.manager,
            ocr_manager=self.ocr_models,
            parent=self.window,
        )

        self.screen_controller.translation_completed.connect(
            self.history_controller._save_translation
        )

        # Chỉ truy cập dịch màn hình thông qua Hotkey
        self.global_screen_hotkey.triggered.connect(
            self._on_screen_hotkey
        )

        # Đọc và đăng ký Hotkey đã lưu
        shortcut = (
            self.settings_store.get_hotkey()
            if HOTKEY_ENABLED
            else None
        )

        if not self.global_screen_hotkey.start(shortcut):
            print("[HOTKEY]", self.global_screen_hotkey.error_message)

            self.window.statusBar().showMessage(
                self.global_screen_hotkey.error_message
                + " Hãy đổi Hotkey trong Cài đặt.",
                10000
            )

        app = QApplication.instance()

        if app is None:
            raise RuntimeError("QApplication chưa được khởi tạo")

        app.aboutToQuit.connect(self.global_screen_hotkey.stop)
        app.aboutToQuit.connect(self.screen_controller.close)
        app.aboutToQuit.connect(self.image_controller.close)
        app.aboutToQuit.connect(self.document_controller.close)
        app.aboutToQuit.connect(self.ocr_models.close)

    def _show_history(self) -> None:
        self.history_controller.reload_history()
        self.sidebar_navigation.toggle_panel(self.history.widget)

    def _show_favorites(self) -> None:
        self.history_controller.reload_favorites()
        self.sidebar_navigation.toggle_panel(self.favorites.widget)

    def _on_screen_hotkey(self) -> None:
        # Không kích hoạt Overlay khi đang mở Settings
        if self.settings.widget.isVisible():
            return

        self.screen_controller.start_selection()

    def _setup_translation_modes(self) -> None:
        # 1. Tìm các nút chuyển mode
        text_button = self.window.findChild(
            QToolButton, "textModeButton"
        )
        image_button = self.window.findChild(
            QToolButton, "imageModeButton"
        )
        document_button = self.window.findChild(
            QToolButton, "documentModeButton"
        )

        if (
            text_button is None
            or image_button is None
            or document_button is None
        ):
            raise RuntimeError("Thiếu nút chuyển mode")

        # 2. Tạo nhóm nút loại trừ lẫn nhau
        self.mode_group = QButtonGroup(self.window)
        self.mode_group.setExclusive(True)

        self.mode_group.addButton(text_button, 0)
        self.mode_group.addButton(image_button, 1)
        self.mode_group.addButton(document_button, 2)

        # 3. Kết nối chuyển mode
        self.mode_group.idClicked.connect(
            self.translation.set_mode
        )

        # 4. Mode mặc định
        text_button.setChecked(True)
        self.translation.set_mode(0)

    def _sync_sidebar_search(self, index: int) -> None:
        # 1. Xác định panel đang được hiển thị
        active_widget = self.sidebar_host.widget(index)

        if active_widget is self.history.widget:
            panel = self.history
            target_layout = self.history.list_page.layout()

        elif active_widget is self.favorites.widget:
            panel = self.favorites
            target_layout = self.favorites.widget.layout()

        else:
            return

        # 2. Kiểm tra layout
        search_input = self.history.search_input
        source_parent = search_input.parentWidget()

        if source_parent is None:
            raise RuntimeError("Thanh tìm kiếm thiếu widget cha")

        source_layout = source_parent.layout()

        if source_layout is None:
            raise RuntimeError("Thiếu layout chứa thanh tìm kiếm")

        if not isinstance(target_layout, QVBoxLayout):
            raise RuntimeError("Layout đích cần QVBoxLayout")

        # 3. Ngắt kết nối tìm kiếm cũ
        self.history.list_controller.set_search_input(None)
        self.favorites.list_controller.set_search_input(None)

        # 4. Chuyển thanh tìm kiếm sang panel hiện tại
        source_layout.removeWidget(search_input)
        target_layout.insertWidget(1, search_input)

        # 5. Kết nối với danh sách hiện tại
        panel.list_controller.set_search_input(search_input)

    def show(self):
        self.window.resize(1200, 700)
        self.window.show()

        # Không chặn cửa sổ: nạp model trong QProcess sau khi UI xuất hiện.
        QTimer.singleShot(
            0,
            lambda: self.ocr_models.preload(
                self.translation.language_controller.get_languages()[0]
            ),
        )
        QTimer.singleShot(
            0,
            self.layout_controller.center_translation
        )

def main():
    app = QApplication(sys.argv)

    # Nạp Design System
    ui_dir = Path(__file__).resolve().parents[1]
    qss_path = ui_dir / "styles" / "main.qss"

    assets_dir = ui_dir / "assets"

    # Nạp font Inter đi kèm ứng dụng
    fonts_dir = assets_dir / "fonts"

    for filename in (
        "Inter-Regular.ttf",
        "Inter-Medium.ttf",
        "Inter-SemiBold.ttf",
        "Inter-Bold.ttf",
    ):
        if (fonts_dir / filename).is_file():
            QFontDatabase.addApplicationFont(str(fonts_dir / filename))

    font_family = (
        "Inter"
        if "Inter" in QFontDatabase.families()
        else "Segoe UI"
    )

    print(f"[UI] Font: {font_family}")

    stylesheet = qss_path.read_text(encoding="utf-8")
    stylesheet = stylesheet.replace("@FONT@", font_family)
    stylesheet = stylesheet.replace(
        "@ASSETS@", assets_dir.as_posix()
    )

    app.setStyleSheet(stylesheet)

    # 1. Không tự thoát khi cửa sổ cuối đóng
    app.setQuitOnLastWindowClosed(False)

    # 2. Khởi tạo MainWindow
    window = MainWindow()

    # 3. Yêu cầu đóng TaskManager khi hết cửa sổ
    app.lastWindowClosed.connect(
        window.task_manager.request_shutdown
    )

    # 4. Thoát khi mọi Worker đã hoàn tất
    window.task_manager.all_tasks_finished.connect(
        app.quit
    )

    # 5. Hiển thị giao diện
    window.show()

    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
