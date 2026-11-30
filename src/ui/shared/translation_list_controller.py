from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QScrollArea,
    QVBoxLayout
)

from .translation_card import TranslationCard

class TranslationListController(QObject):
    open_requested = Signal(object)
    favorite_changed = Signal(object, bool)
    delete_requested = Signal(object)

    def __init__(
        self,
        search_input: QLineEdit | None,
        scroll_area: QScrollArea,
        list_container: QWidget,
        empty_state: QWidget,
        empty_label: QLabel,
        parent=None,
        show_delete: bool = True
    ):
        super().__init__(parent)

        # 1. Lưu các widget cần quản lý
        self.search_input = None
        self.query = ""
        self.scroll_area = scroll_area
        self.list_container = list_container
        self.empty_state = empty_state
        self.empty_label = empty_label
        self.show_delete = show_delete
        self.empty_message = empty_label.text()

        # 2. Kiểm tra layout danh sách
        list_layout = self.list_container.layout()

        if not isinstance(list_layout, QVBoxLayout):
            raise RuntimeError(
                "List container cần QVBoxLayout"
            )

        self.list_layout = list_layout

        # 3. Khởi tạo danh sách
        self.cards: list[TranslationCard] = []
        self.scroll_area.setWidgetResizable(True)

        # 4. Kết nối thanh tìm kiếm và cập nhật trạng thái
        self.set_search_input(search_input)

    def set_search_input(self, search_input: QLineEdit | None) -> None:
        # Ngắt kết nối với thanh tìm kiếm cũ
        if self.search_input is not None:
            self.search_input.textChanged.disconnect(
                self.filter_cards
            )

        self.search_input = search_input

        # Khôi phục từ khóa khi panel được kích hoạt
        if self.search_input is not None:
            self.search_input.setText(self.query)
            self.search_input.textChanged.connect(
                self.filter_cards
            )

        self.filter_cards(self.query)

    def add_card(
        self,
        direction: str,
        source_text: str,
        translated_text: str,
        date_text: str,
        is_favorite: bool = False
    ) -> TranslationCard:
        # 1. Tạo History Card
        card = TranslationCard(
            direction=direction,
            source_text=source_text,
            translated_text=translated_text,
            date_text=date_text,
            is_favorite=is_favorite,
            parent=self.list_container
        )

        card.delete_button.setVisible(self.show_delete)

        # 2. Lưu card
        # Them moi o dau danh sach: ban dich moi nhat hien truoc.
        self.cards.insert(0, card)

        # 3. Hien thi moi nhat o tren cung.
        self.list_layout.insertWidget(0, card.widget)

        # 4. Kết nối yêu cầu xóa
        # Controller luu tru quyet dinh xoa, UI chi xoa sau khi SQLite OK.
        card.delete_requested.connect(
            lambda c=card: self.delete_requested.emit(c)
        )

        # 5. Chuyển tiếp yêu cầu mở Details
        card.open_requested.connect(
            lambda c=card: self.open_requested.emit(c)
        )

        # 6. Chuyển tiếp thay đổi Favorites
        card.favorite_changed.connect(
            lambda checked, c=card:
                self.favorite_changed.emit(c, checked)
        )

        # 7. Cập nhật danh sách
        self.filter_cards(self.query)

        return card

    def _remove_card(self, card: TranslationCard) -> None:
        if card not in self.cards:
            return

        # 1. Bỏ card khỏi danh sách
        self.cards.remove(card)

        # 2. Gỡ widget khỏi layout
        self.list_layout.removeWidget(card.widget)

        card.widget.hide()
        card.widget.deleteLater()
        card.deleteLater()

        # 3. Cập nhật trạng thái danh sách
        self.filter_cards(self.query)

    def filter_cards(self, query: str) -> None:
        self.query = query

        if self.search_input is not None:
            self.search_input.setVisible(bool(self.cards))

        query = query.strip().casefold()
        visible_count = 0

        # 1. Tìm kiếm trong các card
        for card in self.cards:
            content = " ".join([
                card.direction,
                card.source_text,
                card.translated_text,
                card.date_text
            ]).casefold()

            matched = query in content
            card.widget.setVisible(matched)

            if matched:
                visible_count += 1

        # 2. Danh sách hoàn toàn trống
        if not self.cards:
            self.scroll_area.hide()

            self.empty_label.setText(self.empty_message)

            self.empty_state.show()

        # 3. Không tìm thấy kết quả
        elif visible_count == 0:
            self.scroll_area.hide()

            self.empty_label.setText(
                "Không tìm thấy kết quả phù hợp"
            )

            self.empty_state.show()

        # 4. Có kết quả hiển thị
        else:
            self.scroll_area.show()
            self.empty_state.hide()
