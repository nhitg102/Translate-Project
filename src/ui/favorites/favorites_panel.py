from PySide6.QtWidgets import QScrollArea

from ..shared.ui_loader import load_ui

class FavoritesPanel:
    def __init__(self, parent=None):
        # 1. Nạp giao diện Favorites
        self.widget = load_ui("favorites_panel.ui", parent)

        # 2. Tìm vùng chứa danh sách
        self.scroll_area = self.widget.findChild(
            QScrollArea, "favoritesScrollArea"
        )

        if self.scroll_area is None:
            raise RuntimeError(
                "Thiếu favoritesScrollArea trong favorites_panel.ui"
            )

        # 3. Hiển thị trạng thái trống ban đầu
        self.scroll_area.hide()
