from PySide6.QtWidgets import QWidget, QLabel, QScrollArea

from ..shared.ui_loader import load_ui
from ..shared.translation_card import TranslationCard
from ..shared.translation_list_controller import TranslationListController

class FavoritesPanel:
    def __init__(self, parent=None):
        # 1. Nạp giao diện Favorites
        self.widget = load_ui("favorites_panel.ui", parent)

        # 2. Tìm các widget của danh sách
        scroll_area = self.widget.findChild(
            QScrollArea, "favoritesScrollArea"
        )
        list_container = self.widget.findChild(
            QWidget, "favoritesListContainer"
        )
        empty_state = self.widget.findChild(
            QWidget, "emptyState"
        )
        empty_label = self.widget.findChild(
            QLabel, "emptyMessageLabel"
        )

        # 3. Kiểm tra widget
        if (
            scroll_area is None
            or list_container is None
            or empty_state is None
            or empty_label is None
        ):
            raise RuntimeError(
                "Thiếu widget trong favorites_panel.ui"
            )

        # 4. Khởi tạo controller danh sách
        self.list_controller = TranslationListController(
            search_input=None,
            scroll_area=scroll_area,
            list_container=list_container,
            empty_state=empty_state,
            empty_label=empty_label,
            parent=self.widget,
            show_delete=False
        )

    @property
    def cards(self):
        return self.list_controller.cards

    def add_card(
        self,
        direction: str,
        source_text: str,
        translated_text: str,
        date_text: str,
        is_favorite: bool = True
    ) -> TranslationCard:
        return self.list_controller.add_card(
            direction=direction,
            source_text=source_text,
            translated_text=translated_text,
            date_text=date_text,
            is_favorite=is_favorite
        )
